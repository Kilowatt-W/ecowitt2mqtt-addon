"""Define tests for the firmware lookup and the firmware update entity."""

# pylint: disable=protected-access
from __future__ import annotations

import asyncio
import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiohttp import ClientError, ClientResponseError
from aresponses import ResponsesMockServer

from ecowitt2mqtt.config import Configs
from ecowitt2mqtt.const import (
    CONF_FIRMWARE_LIST_URL,
    CONF_FIRMWARE_OTA_URL,
    CONF_FIRMWARE_UPDATE_CHECK,
    CONF_HASS_DISCOVERY,
    CONF_HASS_ENTITY_ID_PREFIX,
    DEFAULT_FIRMWARE_LIST_URL,
    DEFAULT_FIRMWARE_OTA_URL,
)
from ecowitt2mqtt.helpers import firmware as fw
from ecowitt2mqtt.helpers.firmware import Firmware, FirmwareError
from ecowitt2mqtt.helpers.publisher.mqtt.hass import (
    FIRMWARE_CHECK_INTERVAL,
    FIRMWARE_RETRY_INTERVAL,
    HomeAssistantDiscoveryPublisher,
)
from tests.common import TEST_CONFIG_JSON

FIRMWARE_LIST = """\ufeff[GW1000]
VER = GW1000V1.7.7
NOTES=1. Fixed 100% of bugs;

[EasyWeather]
VER = EasyWeatherV1.7.6
NOTES = New Firmware EasyWeatherV1.7.6;1. Added sensors.;
NOTES240524 = New Firmware EasyWeatherV1.6.7

[WS1900]
VER =
"""

URLS = (DEFAULT_FIRMWARE_LIST_URL, DEFAULT_FIRMWARE_OTA_URL)
LOOKUP = "ecowitt2mqtt.helpers.publisher.mqtt.hass.async_get_latest_firmware"
MONOTONIC = "ecowitt2mqtt.helpers.publisher.mqtt.hass.monotonic"
TOPIC = "homeassistant/update/abc123/firmware"


@pytest.mark.parametrize(
    "station_type,parsed",
    [
        ("EasyWeatherPro_V5.2.8", ("EasyWeatherPro", "5.2.8")),
        ("EasyWeatherV1.5.9", ("EasyWeather", "1.5.9")),
        ("GW2000A_V3.2.2", ("GW2000A", "3.2.2")),
        ("UNKNOWN_Vx.x.x", None),
        ("", None),
    ],
)
def test_parse_station_type(station_type: str, parsed: tuple[str, str] | None) -> None:
    """Test splitting station types."""
    assert fw.parse_station_type(station_type) == parsed


@pytest.mark.parametrize(
    "name,firmware",
    [
        (
            "EasyWeather",
            Firmware("1.7.6", "New Firmware EasyWeatherV1.7.6\n1. Added sensors."),
        ),
        ("EasyWeatherPro", None),
        ("WS1900", None),
        ("GW1000B", Firmware("1.7.7", "1. Fixed 100% of bugs")),
        ("GW2000A", None),
    ],
)
def test_firmware_list(name: str, firmware: Firmware | None) -> None:
    """Test that only the exact device is taken from the firmware list."""
    assert fw.get_firmware_from_list(FIRMWARE_LIST, name) == firmware


def test_firmware_list_invalid() -> None:
    """Test that an unexpected firmware list raises."""
    with pytest.raises(FirmwareError):
        fw.get_firmware_from_list("<html>Nope</html>", "GW1000")


def test_ota_query() -> None:
    """Test signing against the example in broomix/ecowitt-tools."""
    with patch.object(fw, "RANDOM_MAC", "4C:B5:EB:D6:BE:42"):
        query = fw.get_ota_query("GW1100B", "2.1.8", 1719540356)
    assert query == (
        "id=4C%3AB5%3AEB%3AD6%3ABE%3A42&model=GW1100B&time=1719540356&user=1"
        "&version=V2.1.8&sign=DFAC2881CF652CA8A8A458B556C7A487"
    )


@pytest.mark.parametrize(
    "response,firmware",
    [
        (
            {
                "code": 0,
                "msg": "Success",
                "data": {"name": "V2.3.2", "content": "a\r\nb"},
            },
            Firmware("2.3.2", "a\nb"),
        ),
        (
            {"code": -1, "msg": "The firmware is up to date", "data": []},
            Firmware("2.1.8"),
        ),
        ({"code": 0, "msg": "Success", "data": []}, None),
        ({"code": 40013, "msg": "invalid model", "data": []}, None),
    ],
)
def test_ota_response(response: dict[str, Any], firmware: Firmware | None) -> None:
    """Test the OTA service's known answers."""
    assert fw.get_firmware_from_ota_response(json.dumps(response), "2.1.8") == firmware


@pytest.mark.parametrize(
    "response",
    ["", "[]", "{}", '{"code": -1, "msg": "Operation too frequent", "data": []}'],
)
def test_ota_response_error(response: str) -> None:
    """Test that throttling and unexpected answers raise."""
    with pytest.raises(FirmwareError):
        fw.get_firmware_from_ota_response(response, "2.1.8")


@pytest.mark.asyncio
async def test_lookup_uses_list_first(aresponses: ResponsesMockServer) -> None:
    """Test that a listed device is never sent to the OTA service."""
    aresponses.add(
        "download.ecowitt.net",
        "/down/filewave",
        "get",
        aresponses.Response(text=FIRMWARE_LIST),
    )
    firmware = await fw.async_get_latest_firmware("EasyWeather", "1.6.4", *URLS)
    assert firmware is not None
    assert firmware.version == "1.7.6"
    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "name,version,model",
    [
        ("GW2000A", "3.2.2", "GW2000A"),
        ("EasyWeatherPro", "5.2.8", "EASYWEATHER"),
        # Newer than the list's version, so that one is for other hardware:
        ("EasyWeather", "5.2.8", "EASYWEATHER"),
    ],
)
async def test_lookup_falls_back_to_ota(
    aresponses: ResponsesMockServer, name: str, version: str, model: str
) -> None:
    """Test that an unlisted device is looked up with an intact signed query."""
    aresponses.add(
        "download.ecowitt.net",
        "/down/filewave",
        "get",
        aresponses.Response(text=FIRMWARE_LIST),
    )
    aresponses.add(
        "ota.ecowitt.net",
        "/api/ota/v1/version/info",
        "get",
        aresponses.Response(
            text='{"code": 0, "msg": "Success", "data": {"name": "V5.3.1"}}',
            content_type="text/html",
        ),
    )
    with patch.object(fw, "time", return_value=1719540356):
        firmware = await fw.async_get_latest_firmware(name, version, *URLS)
    assert firmware == Firmware("5.3.1")
    query = aresponses.history[1].request.raw_path.split("?")[1]
    assert query == fw.get_ota_query(name, version, 1719540356)
    assert f"&model={model}&" in query


@pytest.mark.asyncio
async def test_custom_urls(
    aresponses: ResponsesMockServer, mock_aiomqtt_client: MagicMock
) -> None:
    """Test that configured URLs replace Ecowitt's."""
    aresponses.add(
        "list.example.com", "/fw", "get", aresponses.Response(text=FIRMWARE_LIST)
    )
    aresponses.add(
        "ota.example.com",
        "/info",
        "get",
        aresponses.Response(
            text='{"code": 0, "msg": "Success", "data": {"name": "V5.3.1"}}'
        ),
    )
    publisher = get_publisher(
        mock_aiomqtt_client,
        **{
            CONF_FIRMWARE_LIST_URL: "http://list.example.com/fw",
            CONF_FIRMWARE_OTA_URL: "http://ota.example.com/info?",
        },
    )
    await publish(publisher, mock_aiomqtt_client, "5.2.8")
    assert publisher._firmware_task is not None
    assert await publisher._firmware_task == Firmware("5.3.1")
    aresponses.assert_plan_strictly_followed()


@pytest.mark.asyncio
async def test_invalid_url_keeps_data_flowing(
    caplog: pytest.LogCaptureFixture, mock_aiomqtt_client: MagicMock
) -> None:
    """Test that a mistyped URL only affects the firmware check."""
    publisher = get_publisher(
        mock_aiomqtt_client, **{CONF_FIRMWARE_LIST_URL: "not a url"}
    )
    for _ in range(2):
        assert await publish(publisher, mock_aiomqtt_client, "5.2.8") == {}
        await asyncio.sleep(0.05)
        assert mock_aiomqtt_client.publish.await_count > 0
    assert "Unable to check for firmware updates" in caplog.text


@pytest.mark.asyncio
async def test_lookup_http_error(aresponses: ResponsesMockServer) -> None:
    """Test that an HTTP error raises."""
    aresponses.add(
        "download.ecowitt.net",
        "/down/filewave",
        "get",
        aresponses.Response(status=500),
    )
    with pytest.raises(ClientResponseError):
        await fw.async_get_latest_firmware("GW1000", "1.7.3", *URLS)


def get_publisher(client: MagicMock, **config: Any) -> HomeAssistantDiscoveryPublisher:
    """Get a publisher with the firmware check on."""
    configs = Configs(
        TEST_CONFIG_JSON
        | {CONF_HASS_DISCOVERY: True, CONF_FIRMWARE_UPDATE_CHECK: True}
        | config
    )
    return HomeAssistantDiscoveryPublisher(configs.default_config, client)


async def publish(
    publisher: HomeAssistantDiscoveryPublisher, client: MagicMock, version: str
) -> dict[str, Any]:
    """Publish a payload and return the messages of the update entity by topic."""
    client.publish.reset_mock()
    await publisher.async_publish(
        {
            "PASSKEY": "abc123",
            "stationtype": f"EasyWeatherPro_V{version}",
            "model": "WS2900_V2.02.06",
            "tempf": "41.0",
        }
    )
    await asyncio.sleep(0)  # Let the lookup finish
    return {
        call.args[0].removeprefix(f"{TOPIC}/"): call.kwargs
        for call in client.publish.call_args_list
        if "/update/" in call.args[0]
    }


@pytest.mark.asyncio
async def test_update_entity(mock_aiomqtt_client: MagicMock) -> None:
    """Test the update entity before, during and after an update."""
    client = mock_aiomqtt_client
    publisher = get_publisher(client, **{CONF_HASS_ENTITY_ID_PREFIX: "ws"})
    lookup = AsyncMock(return_value=Firmware("5.3.1", "- Fixed bugs"))
    with patch(LOOKUP, lookup), patch(MONOTONIC, return_value=1000.0):
        # The first payload only starts the lookup:
        assert await publish(publisher, client, "5.2.8") == {}

        messages = await publish(publisher, client, "5.2.8")
        config = json.loads(messages["config"]["payload"])
        assert messages["config"]["retain"] is True
        assert config["unique_id"] == "abc123_firmware"
        assert config["default_entity_id"] == "update.ws_firmware"
        assert config["state_topic"] == f"{TOPIC}/state"
        assert config["device"]["identifiers"] == ["abc123"]
        assert "command_topic" not in config
        # Home Assistant leaves diagnostic entities out of its automatic dashboards:
        assert "entity_category" not in config
        assert messages["availability"]["payload"] == b"online"
        assert json.loads(messages["state"]["payload"]) == {
            "installed_version": "5.2.8",
            "latest_version": "5.3.1",
            "release_summary": "- Fixed bugs",
        }

        # The config isn't repeated, and one lookup is enough:
        assert set(await publish(publisher, client, "5.2.8")) == {
            "availability",
            "state",
        }
        lookup.assert_awaited_once_with("EasyWeatherPro", "5.2.8", *URLS)

        # An installed update shows right away and starts a new lookup:
        messages = await publish(publisher, client, "5.3.1")
        assert json.loads(messages["state"]["payload"])["installed_version"] == "5.3.1"
        assert lookup.await_count == 2


@pytest.mark.asyncio
async def test_check_intervals(mock_aiomqtt_client: MagicMock) -> None:
    """Test daily lookups, retries and that a failure keeps the last result."""
    client = mock_aiomqtt_client
    publisher = get_publisher(client)
    lookup = AsyncMock(
        side_effect=[Firmware("5.3.1"), ClientError(), Firmware("5.3.2")]
    )
    with patch(LOOKUP, lookup), patch(MONOTONIC) as monotonic:
        now = 1000.0
        for seconds, lookups, latest in (
            (0, 1, None),
            (60, 1, "5.3.1"),
            (FIRMWARE_CHECK_INTERVAL - 60, 2, "5.3.1"),
            (60, 2, "5.3.1"),
            (FIRMWARE_RETRY_INTERVAL - 1, 2, "5.3.1"),
            (1, 3, "5.3.1"),
            (60, 3, "5.3.2"),
        ):
            now += seconds
            monotonic.return_value = now
            messages = await publish(publisher, client, "5.2.8")
            assert lookup.await_count == lookups
            state = json.loads(messages["state"]["payload"]) if messages else {}
            assert state.get("latest_version") == latest


@pytest.mark.asyncio
async def test_slow_lookup_does_not_delay_data(mock_aiomqtt_client: MagicMock) -> None:
    """Test that weather data is published while a lookup hangs."""
    publisher = get_publisher(mock_aiomqtt_client)

    async def hang(*_: str) -> None:
        await asyncio.Event().wait()

    with patch(LOOKUP, hang):
        async with asyncio.timeout(1):
            assert await publish(publisher, mock_aiomqtt_client, "5.2.8") == {}
        assert mock_aiomqtt_client.publish.await_count > 0
        assert publisher._firmware_task is not None
        publisher._firmware_task.cancel()


@pytest.mark.asyncio
async def test_unknown_device(mock_aiomqtt_client: MagicMock) -> None:
    """Test that a device unknown to Ecowitt gets no update entity."""
    publisher = get_publisher(mock_aiomqtt_client)
    with patch(LOOKUP, AsyncMock(return_value=None)) as lookup:
        for _ in range(3):
            assert await publish(publisher, mock_aiomqtt_client, "5.2.8") == {}
        lookup.assert_awaited_once()


@pytest.mark.asyncio
async def test_off_by_default(mock_aiomqtt_client: MagicMock) -> None:
    """Test that nothing is looked up unless asked for."""
    configs = Configs(TEST_CONFIG_JSON | {CONF_HASS_DISCOVERY: True})
    publisher = HomeAssistantDiscoveryPublisher(
        configs.default_config, mock_aiomqtt_client
    )
    with patch(LOOKUP, AsyncMock()) as lookup:
        for _ in range(2):
            assert await publish(publisher, mock_aiomqtt_client, "5.2.8") == {}
        lookup.assert_not_called()
