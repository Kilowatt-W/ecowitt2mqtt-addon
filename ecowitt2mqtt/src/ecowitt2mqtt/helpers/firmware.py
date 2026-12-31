"""Define helpers to look up the latest firmware Ecowitt offers for a device.

Neither of the two services used here is officially documented. The lookups follow
what CumulusMX, foshkplugin and broomix/ecowitt-tools do. Nothing is ever installed.
"""

from __future__ import annotations

import configparser
import json
import re
import secrets
from dataclasses import dataclass
from hashlib import md5
from time import time

from aiohttp import ClientSession, ClientTimeout
from yarl import URL

from ecowitt2mqtt.errors import EcowittError

DEFAULT_TIMEOUT = 10

# A plain list of the latest versions for older devices (including the V1.x generation of
# the "EasyWeather" WiFi module in consoles like the WS2900). Asking for it reveals
# nothing about the device:
FIRMWARE_LIST_URL = "https://download.ecowitt.net/down/filewave?v=FirwaveReadme.txt"

# The service newer devices ask themselves; it needs a model, a version and a MAC:
FIRMWARE_OTA_URL = "https://ota.ecowitt.net/api/ota/v1/version/info"
FIRMWARE_OTA_SALT = "@ecowittnet"
FIRMWARE_OTA_INVALID_MODEL = 40013
FIRMWARE_OTA_UP_TO_DATE = "The firmware is up to date"

# The OTA service accepts any MAC address, so a random one is used instead of the
# device's real one:
RANDOM_MAC = ":".join(f"{byte:02X}" for byte in secrets.token_bytes(6))

STATION_TYPE_REGEX = re.compile(r"(?P<name>.+?)_?V(?P<version>\d+(?:\.\d+)+)")
VERSION_REGEX = re.compile(r"\d+(?:\.\d+)+")


class FirmwareError(EcowittError):
    """Define an error related to looking up firmware."""


@dataclass(frozen=True)
class Firmware:
    """Define the latest firmware available for a device."""

    version: str
    notes: str | None = None


def parse_station_type(station_type: str) -> tuple[str, str] | None:
    """Split a station type into a firmware name and a version.

    Args:
        station_type: A station type (e.g., "EasyWeatherPro_V5.2.8").

    Returns:
        The name and version (without the leading "V") or None if there's no version.
    """
    if match := STATION_TYPE_REGEX.fullmatch(station_type):
        return match["name"], match["version"]
    return None


def get_firmware_from_list(firmware_list: str, name: str) -> Firmware | None:
    """Get a device's latest firmware from Ecowitt's firmware list.

    Args:
        firmware_list: The INI-formatted firmware list.
        name: The firmware name to look for.

    Returns:
        A Firmware object or None if the list doesn't have the device.

    Raises:
        FirmwareError: Raised if the list can't be parsed.
    """
    parser = configparser.ConfigParser(
        allow_no_value=True, interpolation=None, strict=False
    )
    try:
        parser.read_string(firmware_list.lstrip("\ufeff"))
    except configparser.Error as err:
        raise FirmwareError(f"unexpected firmware list: {err}") from err

    sections = {section.lower(): section for section in parser.sections()}
    # Gateways append a hardware revision to their name (e.g., GW1000B):
    for candidate in (name, re.sub(r"(?<=\d)[A-Z]$", "", name)):
        if (section := sections.get(candidate.lower())) is None:
            continue
        if versions := VERSION_REGEX.findall(parser.get(section, "VER") or ""):
            notes = parser.get(section, "NOTES", fallback=None) or ""
            lines = [line.strip() for line in notes.split(";") if line.strip()]
            return Firmware(versions[-1], "\n".join(lines) or None)
    return None


def is_older(version: str, other: str) -> bool:
    """Return whether a version is older than another one."""
    return [int(part) for part in version.split(".")] < [
        int(part) for part in other.split(".")
    ]


def get_ota_model(name: str) -> str:
    """Get the model that the OTA service knows a firmware name by.

    The service only accepts upper case and lists "EasyWeatherPro" (V5.x) as
    "EASYWEATHER".

    Args:
        name: The firmware name.

    Returns:
        A model.
    """
    return name.upper().replace("EASYWEATHERPRO", "EASYWEATHER")


def get_ota_query(name: str, version: str, timestamp: int) -> str:
    """Get the signed query string for the OTA service.

    Args:
        name: The firmware name.
        version: The installed version (without the leading "V").
        timestamp: The current Unix time.

    Returns:
        A query string.
    """
    mac = RANDOM_MAC.replace(":", "%3A")
    query = f"id={mac}&model={get_ota_model(name)}&time={timestamp}&user=1&version=V{version}"
    signature = md5(  # noqa: S324
        f"{query}{FIRMWARE_OTA_SALT}".encode(), usedforsecurity=False
    ).hexdigest()
    return f"{query}&sign={signature.upper()}"


def get_firmware_from_ota_response(response: str, version: str) -> Firmware | None:
    """Get a device's latest firmware from a response of the OTA service.

    Args:
        response: The raw response.
        version: The installed version (without the leading "V").

    Returns:
        A Firmware object or None if the service doesn't offer any for the device.

    Raises:
        FirmwareError: Raised if the service refuses to answer or can't be understood.
    """
    try:
        data = json.loads(response)
        code, message = data["code"], data["msg"]
        if message == FIRMWARE_OTA_UP_TO_DATE:
            return Firmware(version)
        if code == FIRMWARE_OTA_INVALID_MODEL:
            return None
        if code != 0:
            raise FirmwareError(f"Ecowitt answered: {message}")
        if not data["data"]:
            return None
        if not (versions := VERSION_REGEX.findall(data["data"]["name"])):
            return None
        lines = (data["data"].get("content") or "").splitlines()
        notes = "\n".join(line.strip() for line in lines).strip()
    except (AttributeError, KeyError, TypeError, ValueError) as err:
        raise FirmwareError(f"unexpected response: {response[:200]!r}") from err
    return Firmware(versions[-1], notes or None)


async def async_get_latest_firmware(name: str, version: str) -> Firmware | None:
    """Get the latest firmware Ecowitt offers for a device.

    Args:
        name: The firmware name.
        version: The installed version (without the leading "V").

    Returns:
        A Firmware object or None if Ecowitt doesn't know the device.
    """
    async with ClientSession(timeout=ClientTimeout(total=DEFAULT_TIMEOUT)) as session:
        async with session.get(FIRMWARE_LIST_URL) as response:
            response.raise_for_status()
            firmware_list = await response.text(errors="replace")
        firmware = get_firmware_from_list(firmware_list, name)
        # An installed version newer than the list's means that the list is about an
        # older hardware generation of the same name:
        if firmware and not is_older(firmware.version, version):
            return firmware

        # The signature covers the query exactly as sent, so it must not be re-encoded:
        query = get_ota_query(name, version, int(time()))
        url = URL(f"{FIRMWARE_OTA_URL}?{query}", encoded=True)
        async with session.get(url) as response:
            response.raise_for_status()
            return get_firmware_from_ota_response(
                await response.text(errors="replace"), version
            )
