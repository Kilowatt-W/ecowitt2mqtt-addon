"""Define tests for the optional illuminance (lux) data point."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest

from ecowitt2mqtt.const import (
    CONF_DISABLE_CALCULATED_DATA,
    CONF_HASS_DISCOVERY,
    CONF_ILLUMINANCE_SENSOR,
    CONF_OUTPUT_UNIT_ILLUMINANCE,
    UnitOfIlluminance,
)
from ecowitt2mqtt.core import Ecowitt
from ecowitt2mqtt.data import ProcessedData
from ecowitt2mqtt.helpers.publisher.factory import get_publishers
from tests.common import TEST_CONFIG_JSON

ENABLED = TEST_CONFIG_JSON | {CONF_ILLUMINANCE_SENSOR: True}


@pytest.mark.parametrize(
    "config",
    [
        TEST_CONFIG_JSON,
        ENABLED | {CONF_DISABLE_CALCULATED_DATA: True},
    ],
)
def test_illuminance_absent(device_data: dict[str, Any], ecowitt: Ecowitt) -> None:
    """Test that the data point needs the option and calculated data."""
    output = ProcessedData(
        ecowitt.configs.default_config, device_data | {"solarradiation": "100"}
    ).output
    assert "solarradiation_lux" not in output


@pytest.mark.parametrize("config", [ENABLED])
def test_illuminance_without_solar_sensor(
    device_data: dict[str, Any], ecowitt: Ecowitt
) -> None:
    """Test that a station without a solar sensor doesn't get the data point."""
    data = {k: v for k, v in device_data.items() if k != "solarradiation"}
    output = ProcessedData(ecowitt.configs.default_config, data).output
    assert "solarradiation_lux" not in output


@pytest.mark.parametrize(
    "config,solar_unit",
    [
        (ENABLED, UnitOfIlluminance.WATTS_PER_SQUARE_METER),
        (
            ENABLED | {CONF_OUTPUT_UNIT_ILLUMINANCE: UnitOfIlluminance.KILOLUX},
            UnitOfIlluminance.KILOLUX,
        ),
    ],
)
@pytest.mark.parametrize("solar,lux", [("0", 0.0), ("100", 12658.2)])
def test_illuminance_value(
    device_data: dict[str, Any],
    ecowitt: Ecowitt,
    lux: float,
    solar: str,
    solar_unit: str,
) -> None:
    """Test that lux is always used and that solar radiation keeps its own unit."""
    output = ProcessedData(
        ecowitt.configs.default_config, device_data | {"solarradiation": solar}
    ).output
    assert output["solarradiation_lux"].value == pytest.approx(lux, abs=0.1)
    assert output["solarradiation_lux"].unit == UnitOfIlluminance.LUX
    assert output["solarradiation"].unit == solar_unit


@pytest.mark.asyncio
@pytest.mark.parametrize("config", [ENABLED | {CONF_HASS_DISCOVERY: True}])
async def test_illuminance_discovery(
    device_data: dict[str, Any], ecowitt: Ecowitt, mock_aiomqtt_client: MagicMock
) -> None:
    """Test Home Assistant discovery and that solar radiation is left alone."""
    publishers = get_publishers(ecowitt.configs.default_config, mock_aiomqtt_client)
    await publishers[0].async_publish(device_data | {"solarradiation": "100"})
    configs = {
        call.args[0].split("/")[-2]: json.loads(call.kwargs["payload"])
        for call in mock_aiomqtt_client.publish.call_args_list
        if call.args[0].endswith("/config")
    }
    assert configs["solarradiation_lux"]["device_class"] == "illuminance"
    assert configs["solarradiation_lux"]["state_class"] == "measurement"
    assert configs["solarradiation_lux"]["unit_of_measurement"] == "lx"
    assert configs["solarradiation"]["device_class"] == "irradiance"
    assert configs["solarradiation"]["unit_of_measurement"] == "W/m²"
