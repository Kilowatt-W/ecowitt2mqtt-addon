"""Define MQTT publishing."""

# pylint: disable=unused-argument
from __future__ import annotations

import asyncio
import re
from dataclasses import asdict, dataclass
from time import monotonic
from typing import TypedDict

from aiohttp import ClientError
from aiomqtt import Client, MqttError

from ecowitt2mqtt.backports.enum import StrEnum
from ecowitt2mqtt.config import Config
from ecowitt2mqtt.const import (
    DATA_POINT_BEAUFORT_SCALE,
    DATA_POINT_CO2,
    DATA_POINT_CO2_24H,
    DATA_POINT_DAILY_RAIN,
    DATA_POINT_DEWPOINT,
    DATA_POINT_DRAIN_PIEZO,
    DATA_POINT_ERAIN_PIEZO,
    DATA_POINT_EVENT_RAIN,
    DATA_POINT_FEELSLIKE,
    DATA_POINT_FROST_POINT,
    DATA_POINT_FROST_RISK,
    DATA_POINT_GLOB_BAROM,
    DATA_POINT_GLOB_BATT,
    DATA_POINT_GLOB_GAIN_PIEZO,
    DATA_POINT_GLOB_GUST,
    DATA_POINT_GLOB_HUMIDITY,
    DATA_POINT_GLOB_LEAK,
    DATA_POINT_GLOB_MOISTURE,
    DATA_POINT_GLOB_PM10,
    DATA_POINT_GLOB_PM25,
    DATA_POINT_GLOB_R_RAIN,
    DATA_POINT_GLOB_RAIN,
    DATA_POINT_GLOB_RAIN_PIEZO,
    DATA_POINT_GLOB_TEMP,
    DATA_POINT_GLOB_TF,
    DATA_POINT_GLOB_VOLT,
    DATA_POINT_GLOB_WETNESS,
    DATA_POINT_GLOB_WIND,
    DATA_POINT_GLOB_WINDDIR,
    DATA_POINT_HEAP,
    DATA_POINT_HEATINDEX,
    DATA_POINT_HOURLY_RAIN,
    DATA_POINT_HRAIN_PIEZO,
    DATA_POINT_HUMI_CO2,
    DATA_POINT_HUMIDEX,
    DATA_POINT_HUMIDEX_PERCEPTION,
    DATA_POINT_HUMIDITY_ABS,
    DATA_POINT_HUMIDITY_ABS_IN,
    DATA_POINT_INTERVAL,
    DATA_POINT_LIGHTNING,
    DATA_POINT_LIGHTNING_NUM,
    DATA_POINT_LIGHTNING_TIME,
    DATA_POINT_MONTHLY_RAIN,
    DATA_POINT_MRAIN_PIEZO,
    DATA_POINT_R_RAIN_PIEZO,
    DATA_POINT_RAIN_RATE,
    DATA_POINT_RELATIVE_STRAIN_INDEX,
    DATA_POINT_RELATIVE_STRAIN_INDEX_PERCEPTION,
    DATA_POINT_RUNTIME,
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_1,
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_2,
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_3,
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_4,
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_5,
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_6,
    DATA_POINT_SIMMER_INDEX,
    DATA_POINT_SIMMER_ZONE,
    DATA_POINT_SOLARRADIATION,
    DATA_POINT_SOLARRADIATION_LUX,
    DATA_POINT_SOLARRADIATION_PERCEIVED,
    DATA_POINT_TF_CO2,
    DATA_POINT_THERMAL_PERCEPTION,
    DATA_POINT_TOTAL_RAIN,
    DATA_POINT_UV,
    DATA_POINT_WEEKLY_RAIN,
    DATA_POINT_WINDCHILL,
    DATA_POINT_WRAIN_PIEZO,
    DATA_POINT_WS90_VER,
    DATA_POINT_YEARLY_RAIN,
    DATA_POINT_YRAIN_PIEZO,
    DEGREE,
    LOGGER,
    PERCENTAGE,
    STRIKES,
    UV_INDEX,
    UnitOfElectricPotential,
    UnitOfIlluminance,
    UnitOfLength,
    UnitOfMemory,
    UnitOfPollutionConcentration,
    UnitOfPrecipitationRate,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from ecowitt2mqtt.data import ProcessedData
from ecowitt2mqtt.helpers.calculator import CalculatedDataPoint, DataPointType
from ecowitt2mqtt.helpers.calculator.battery import (
    BatteryStrategy,
    get_battery_strategy,
)
from ecowitt2mqtt.helpers.device import Device
from ecowitt2mqtt.helpers.firmware import (
    Firmware,
    FirmwareError,
    async_get_latest_firmware,
    parse_station_type,
)
from ecowitt2mqtt.helpers.gateway import async_get_soil_channel_names
from ecowitt2mqtt.helpers.publisher.mqtt import MqttPublisher, generate_mqtt_payload
from ecowitt2mqtt.helpers.publisher.mqtt.names import get_friendly_name
from ecowitt2mqtt.helpers.typing import CalculatedValueType


class DeviceClass(StrEnum):
    """Define a device class enum."""

    BATTERY = "battery"
    CO2 = "carbon_dioxide"
    DURATION = "duration"
    HUMIDITY = "humidity"
    ILLUMINANCE = "illuminance"
    IRRADIANCE = "irradiance"
    MOISTURE = "moisture"
    PM10 = "pm10"
    PM25 = "pm25"
    ATMOSPHERIC_PRESSURE = "atmospheric_pressure"
    PRECIPITATION = "precipitation"
    PRECIPITATION_INTENSITY = "precipitation_intensity"
    TEMPERATURE = "temperature"
    TIMESTAMP = "timestamp"
    VOLTAGE = "voltage"
    WIND_DIRECTION = "wind_direction"
    WIND_SPEED = "wind_speed"


class EntityCategory(StrEnum):
    """Define an entity category enum."""

    CONFIG = "config"
    DIAGNOSTIC = "diagnostic"


class Platform(StrEnum):
    """Define a platform enum."""

    BINARY_SENSOR = "binary_sensor"
    SENSOR = "sensor"
    UPDATE = "update"


class StateClass(StrEnum):
    """Define a state class enum."""

    MEASUREMENT = "measurement"
    MEASUREMENT_ANGLE = "measurement_angle"
    TOTAL = "total"
    TOTAL_INCREASING = "total_increasing"


class DeviceType(TypedDict):
    """Define a type that represents a Home Assistant device."""

    identifiers: list[str]
    manufacturer: str
    model: str
    name: str
    sw_version: str


@dataclass
class EntityDescription:
    """Define a description (set of characteristics) of a Home Assistant entity."""

    device_class: str | None = None
    entity_category: str | None = None
    icon: str | None = None
    state_class: str | None = None
    suggested_display_precision: int | None = None


@dataclass(frozen=True)
class HassDiscoveryDevice:
    """Define an MQTT Discovery device."""

    identifiers: list[str]
    manufacturer: str
    model: str
    name: str
    sw_version: str


@dataclass
class HassDiscoveryInfo:
    """Define an MQTT Discovery payload."""

    availability_topic: str
    config_topic: str
    device: HassDiscoveryDevice
    json_attributes_topic: str
    name: str
    retain: bool
    state_topic: str
    unique_id: str

    device_class: str | None = None
    entity_category: str | None = None
    icon: str | None = None
    default_entity_id: str | None = None
    qos: int = 1
    state_class: str | None = None
    suggested_display_precision: int | None = None
    unit_of_measurement: str | None = None
    expire_after: int | None = None


AVAILABILITY_OFFLINE = "offline"
AVAILABILITY_ONLINE = "online"

DATA_POINT_BATTERY_BOOLEAN = "battery_boolean"
DATA_POINT_BATTERY_NUMERIC = "battery_numeric"
DATA_POINT_BATTERY_PERCENTAGE = "battery_percentage"

ENTITY_DESCRIPTIONS = {
    DATA_POINT_BATTERY_BOOLEAN: EntityDescription(
        device_class=DeviceClass.BATTERY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DATA_POINT_BATTERY_NUMERIC: EntityDescription(
        device_class=DeviceClass.VOLTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_BATTERY_PERCENTAGE: EntityDescription(
        device_class=DeviceClass.BATTERY,
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_BEAUFORT_SCALE: EntityDescription(
        icon="mdi:weather-windy",
    ),
    DATA_POINT_CO2: EntityDescription(
        device_class=DeviceClass.CO2,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_CO2_24H: EntityDescription(
        device_class=DeviceClass.CO2,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_DEWPOINT: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_FEELSLIKE: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_FROST_POINT: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_FROST_RISK: EntityDescription(
        icon="mdi:snowflake-alert",
    ),
    DATA_POINT_GLOB_BAROM: EntityDescription(
        device_class=DeviceClass.ATMOSPHERIC_PRESSURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_GAIN_PIEZO: EntityDescription(
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DATA_POINT_GLOB_GUST: EntityDescription(
        device_class=DeviceClass.WIND_SPEED,
        icon="mdi:weather-windy",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_HUMIDITY: EntityDescription(
        device_class=DeviceClass.HUMIDITY,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_LEAK: EntityDescription(
        device_class=DeviceClass.MOISTURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_MOISTURE: EntityDescription(
        device_class=DeviceClass.MOISTURE,
        icon="mdi:water-percent",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_PM10: EntityDescription(
        device_class=DeviceClass.PM10,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_PM25: EntityDescription(
        device_class=DeviceClass.PM25,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_R_RAIN: EntityDescription(
        device_class=DeviceClass.PRECIPITATION_INTENSITY,
        icon="mdi:water",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_RAIN: EntityDescription(
        device_class=DeviceClass.PRECIPITATION,
        icon="mdi:water",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_RAIN_PIEZO: EntityDescription(
        device_class=DeviceClass.PRECIPITATION,
        icon="mdi:water",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_TEMP: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_TF: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_VOLT: EntityDescription(
        device_class=DeviceClass.VOLTAGE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_WETNESS: EntityDescription(
        device_class=DeviceClass.MOISTURE,
        icon="mdi:water-percent",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_WIND: EntityDescription(
        device_class=DeviceClass.WIND_SPEED,
        icon="mdi:weather-windy",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_GLOB_WINDDIR: EntityDescription(
        device_class=DeviceClass.WIND_DIRECTION,
        icon="mdi:compass",
        state_class=StateClass.MEASUREMENT_ANGLE,
    ),
    DATA_POINT_HEAP: EntityDescription(
        icon="mdi:memory",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_HEATINDEX: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_HUMIDEX: EntityDescription(
        icon="mdi:water",
        state_class=StateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    DATA_POINT_HUMIDEX_PERCEPTION: EntityDescription(
        icon="mdi:water",
    ),
    DATA_POINT_HUMI_CO2: EntityDescription(
        device_class=DeviceClass.HUMIDITY,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_HUMIDITY_ABS: EntityDescription(
        icon="mdi:water-percent",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_HUMIDITY_ABS_IN: EntityDescription(
        icon="mdi:water-percent",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_INTERVAL: EntityDescription(
        icon="mdi:water-percent",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DATA_POINT_LIGHTNING: EntityDescription(
        icon="mdi:map-marker-distance",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_LIGHTNING_NUM: EntityDescription(
        icon="mdi:weather-lightning",
        state_class=StateClass.TOTAL_INCREASING,
    ),
    DATA_POINT_LIGHTNING_TIME: EntityDescription(
        device_class=DeviceClass.TIMESTAMP,
    ),
    DATA_POINT_R_RAIN_PIEZO: EntityDescription(
        device_class=DeviceClass.PRECIPITATION_INTENSITY,
        icon="mdi:water",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_1: EntityDescription(
        icon="mdi:timer",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_2: EntityDescription(
        icon="mdi:timer",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_3: EntityDescription(
        icon="mdi:timer",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_4: EntityDescription(
        icon="mdi:timer",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_5: EntityDescription(
        icon="mdi:timer",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SAFE_EXPOSURE_TIME_SKIN_TYPE_6: EntityDescription(
        icon="mdi:timer",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SIMMER_INDEX: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SIMMER_ZONE: EntityDescription(
        icon="mdi:heat-wave",
    ),
    DATA_POINT_SOLARRADIATION: EntityDescription(
        device_class=DeviceClass.IRRADIANCE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SOLARRADIATION_LUX: EntityDescription(
        device_class=DeviceClass.ILLUMINANCE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_SOLARRADIATION_PERCEIVED: EntityDescription(
        icon="mdi:weather-sunny",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_RAIN_RATE: EntityDescription(
        device_class=DeviceClass.PRECIPITATION_INTENSITY,
        icon="mdi:water",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_RELATIVE_STRAIN_INDEX: EntityDescription(
        icon="mdi:heat-wave",
        state_class=StateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    DATA_POINT_RELATIVE_STRAIN_INDEX_PERCEPTION: EntityDescription(
        icon="mdi:heat-wave",
    ),
    DATA_POINT_RUNTIME: EntityDescription(
        device_class=DeviceClass.DURATION,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:timer",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_THERMAL_PERCEPTION: EntityDescription(
        icon="mdi:water",
    ),
    DATA_POINT_TF_CO2: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_UV: EntityDescription(
        icon="mdi:weather-sunny",
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_WINDCHILL: EntityDescription(
        device_class=DeviceClass.TEMPERATURE,
        state_class=StateClass.MEASUREMENT,
    ),
    DATA_POINT_WS90_VER: EntityDescription(
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
}

PLATFORM_MAP = {
    DataPointType.BOOLEAN: Platform.BINARY_SENSOR,
    DataPointType.NON_BOOLEAN: Platform.SENSOR,
}

# Suggested display precision, keyed by unit of measurement. Precision is primarily a
# property of the unit rather than of the data point: 29.616 inHg needs two decimals to
# be useful, while the same reading in hPa needs at most one. Note that several units
# share a string across unit enums (e.g. inches of length and of precipitation), so each
# string is only listed once here:
UNIT_DISPLAY_PRECISION: dict[str, int] = {
    DEGREE: 0,
    PERCENTAGE: 0,
    STRIKES: 0,
    UV_INDEX: 0,
    UnitOfElectricPotential.VOLT: 2,
    UnitOfIlluminance.FOOT_CANDLES: 0,
    UnitOfIlluminance.KILOFOOT_CANDLES: 2,
    UnitOfIlluminance.KILOLUX: 2,
    UnitOfIlluminance.LUX: 0,
    UnitOfIlluminance.WATTS_PER_SQUARE_METER: 1,
    UnitOfLength.CENTIMETERS: 1,
    UnitOfLength.FEET: 1,
    UnitOfLength.INCHES: 2,
    UnitOfLength.KILOMETERS: 1,
    UnitOfLength.METERS: 1,
    UnitOfLength.MILES: 1,
    UnitOfLength.MILLIMETERS: 1,
    UnitOfLength.YARD: 1,
    UnitOfMemory.BYTES: 0,
    UnitOfPollutionConcentration.MICROGRAMS_PER_CUBIC_METER: 1,
    UnitOfPollutionConcentration.PARTS_PER_MILLION: 0,
    UnitOfPrecipitationRate.MILLIMETERS_PER_HOUR: 1,
    UnitOfPressure.BAR: 3,
    UnitOfPressure.CBAR: 2,
    UnitOfPressure.HPA: 1,
    UnitOfPressure.INHG: 2,
    UnitOfPressure.KPA: 2,
    UnitOfPressure.MBAR: 1,
    UnitOfPressure.MMHG: 1,
    UnitOfPressure.PA: 0,
    UnitOfPressure.PSI: 2,
    UnitOfSpeed.FEET_PER_SECOND: 1,
    UnitOfSpeed.INCHES_PER_DAY: 2,
    UnitOfSpeed.INCHES_PER_HOUR: 2,
    UnitOfSpeed.KILOMETERS_PER_HOUR: 1,
    UnitOfSpeed.KNOTS: 1,
    UnitOfSpeed.METERS_PER_SECOND: 1,
    UnitOfSpeed.MILES_PER_HOUR: 1,
    UnitOfSpeed.MILLIMETERS_PER_DAY: 1,
    UnitOfTemperature.CELSIUS: 1,
    UnitOfTemperature.FAHRENHEIT: 1,
    UnitOfTemperature.KELVIN: 1,
    UnitOfTime.MINUTES: 0,
    UnitOfTime.SECONDS: 0,
    UnitOfVolume.GRAMS_PER_CUBIC_METER: 2,
    UnitOfVolume.POUNDS_PER_CUBIC_FOOT: 6,
}

STATE_CLASS_OVERRIDES = {
    DATA_POINT_DAILY_RAIN: StateClass.TOTAL,
    DATA_POINT_DRAIN_PIEZO: StateClass.TOTAL,
    DATA_POINT_ERAIN_PIEZO: StateClass.TOTAL,
    DATA_POINT_EVENT_RAIN: StateClass.TOTAL,
    DATA_POINT_HOURLY_RAIN: StateClass.TOTAL,
    DATA_POINT_HRAIN_PIEZO: StateClass.TOTAL,
    DATA_POINT_MONTHLY_RAIN: StateClass.TOTAL,
    DATA_POINT_MRAIN_PIEZO: StateClass.TOTAL,
    DATA_POINT_TOTAL_RAIN: StateClass.TOTAL,
    DATA_POINT_WEEKLY_RAIN: StateClass.TOTAL,
    DATA_POINT_WRAIN_PIEZO: StateClass.TOTAL,
    DATA_POINT_YEARLY_RAIN: StateClass.TOTAL,
    DATA_POINT_YRAIN_PIEZO: StateClass.TOTAL,
}

SENSOR_NAMES = {
    "baromabs": "Absolute Pressure",
    "baromrel": "Relative Pressure",
    "dailyrain": "Daily Rain",
    "eventrain": "Event Rain",
    "hourlyrain": "Hourly Rain",
    "humidityabsin": "Indoor Absolute Humidity",
    "humidityin": "Indoor Humidity",
    "last24hrain": "Last 24h Rain",
    "monthlyrain": "Monthly Rain",
    "rainrate": "Rain Rate",
    "tempin": "Indoor Temperature",
    "totalrain": "Total Rain",
    "weeklyrain": "Weekly Rain",
    "wn20batt": "WN20 Battery",
    "yearlyrain": "Yearly Rain",
}

# Soil sensors (WH51 and WH52) share one channel space; their payload keys are one of
# these prefixes followed by the channel number:
SOIL_SENSOR_NAMES = {
    "soil_ec": "Soil EC",
    "soil_ec_ad": "Soil EC AD",
    "soil_ec_batt": "Soil EC Battery",
    "soil_ec_hum": "Soil EC Moisture",
    "soil_ec_hum_ad": "Soil EC Moisture AD",
    "soil_ec_temp": "Soil EC Temperature",
    "soilad": "Soil Moisture AD",
    "soilbatt": "Soil Battery",
    "soilmoisture": "Soil Moisture",
}

SOIL_PAYLOAD_KEY_REGEX = re.compile(r"(?P<prefix>.+?)(?P<channel>\d+)")

# Seconds between polls of the gateway for its soil channel names:
GATEWAY_POLL_INTERVAL = 12 * 60 * 60

# Seconds between firmware lookups and before a failed lookup is retried:
FIRMWARE_CHECK_INTERVAL = 24 * 60 * 60
FIRMWARE_RETRY_INTERVAL = 60 * 60

# The (made up) payload key that identifies the firmware update entity:
FIRMWARE_KEY = "firmware"

# Home Assistant only accepts certain units of measurement for certain device classes,
# so data points whose output unit is user-selectable can't rely on a static device
# class. A None value means Home Assistant has no device class that accepts that unit,
# in which case none is published (which Home Assistant allows):
# https://github.com/home-assistant/core/blob/dev/homeassistant/components/sensor/const.py
UNIT_DEVICE_CLASS_OVERRIDES: dict[str, dict[str | None, str | None]] = {
    DATA_POINT_SOLARRADIATION: {
        UnitOfIlluminance.LUX: DeviceClass.ILLUMINANCE,
        UnitOfIlluminance.WATTS_PER_SQUARE_METER: DeviceClass.IRRADIANCE,
        UnitOfIlluminance.KILOLUX: None,
        UnitOfIlluminance.FOOT_CANDLES: None,
        UnitOfIlluminance.KILOFOOT_CANDLES: None,
    },
}


def get_availability_payload(
    data_point: CalculatedDataPoint,
) -> str:
    """Get the availability payload for a data point.

    Right now, this is hardcoded to always available.

    Args:
        data_point: A parsed CalculatedDataPoint object.

    Returns:
        An availability string.
    """
    return AVAILABILITY_ONLINE


class HomeAssistantDiscoveryPublisher(MqttPublisher):  # pylint: disable=too-few-public-methods
    """Define an MQTT publisher for the MQTT Discovery standard."""

    def __init__(self, config: Config, client: Client) -> None:
        """Initialize.

        Args:
            config: A Config object.
            client: An MQTT Client object.
        """
        super().__init__(config, client)

        self._discovery_infos: dict[str, HassDiscoveryInfo] = {}
        self._soil_channel_names: dict[str, str] = {}
        self._soil_channel_names_polled_at: float | None = None
        self._firmware: Firmware | None = None
        self._firmware_checked_station_type: str | None = None
        self._firmware_next_check_at = 0.0
        self._firmware_task: asyncio.Task[Firmware | None] | None = None

    async def _async_poll_soil_channel_names(self) -> None:
        """Poll the gateway for its soil channel names when they are stale.

        A failed poll keeps the current names and is retried on the next payload.
        """
        if not self._config.gateway_host:
            return

        now = monotonic()
        if (
            self._soil_channel_names_polled_at is not None
            and now - self._soil_channel_names_polled_at < GATEWAY_POLL_INTERVAL
        ):
            return

        try:
            self._soil_channel_names = await async_get_soil_channel_names(
                self._config.gateway_host
            )
        except (ClientError, asyncio.TimeoutError, ValueError) as err:
            LOGGER.error(
                "Unable to get soil channel names from gateway %s: %s",
                self._config.gateway_host,
                err,
            )
            return

        LOGGER.debug("Soil channel names from gateway: %s", self._soil_channel_names)
        self._soil_channel_names_polled_at = now

    def _check_firmware(self, station_type: str) -> tuple[str, Firmware] | None:
        """Check for the latest firmware when the last check is stale.

        The lookup runs in the background so that it never delays the weather data; its
        result is picked up by a later payload.

        Args:
            station_type: The device's station type, which has the installed version.

        Returns:
            The installed version and the latest firmware (None if either is unknown).
        """
        if not self._config.firmware_update_check:
            return None

        now = monotonic()

        if self._firmware_task and self._firmware_task.done():
            task, self._firmware_task = self._firmware_task, None
            try:
                self._firmware = task.result()
            except (ClientError, FirmwareError, OSError, ValueError) as err:
                LOGGER.warning(
                    "Unable to check for firmware updates: %s", err or type(err)
                )
                self._firmware_next_check_at = now + FIRMWARE_RETRY_INTERVAL
            else:
                if self._firmware:
                    LOGGER.info(
                        "Latest firmware from Ecowitt: %s (installed: %s)",
                        self._firmware.version,
                        self._firmware_checked_station_type,
                    )
                else:
                    LOGGER.warning(
                        "Ecowitt's update servers don't know this device: %s",
                        self._firmware_checked_station_type,
                    )

        if (parsed := parse_station_type(station_type)) is None:
            return None
        name, version = parsed

        if self._firmware_task is None and (
            # A different station type means that the firmware was just updated:
            station_type != self._firmware_checked_station_type
            or now >= self._firmware_next_check_at
        ):
            self._firmware_checked_station_type = station_type
            self._firmware_next_check_at = now + FIRMWARE_CHECK_INTERVAL
            self._firmware_task = asyncio.create_task(
                async_get_latest_firmware(
                    name,
                    version,
                    self._config.firmware_list_url,
                    self._config.firmware_ota_url,
                )
            )

        if self._firmware is None:
            return None
        return version, self._firmware

    def _get_firmware_messages(
        self, device: Device, version: str, firmware: Firmware
    ) -> list[tuple[str, CalculatedValueType | dict[str, str], bool]]:
        """Get the MQTT messages that make up the firmware update entity.

        There's deliberately no command topic: Home Assistant can show the update, but
        can't install it.

        Args:
            device: The device.
            version: The installed version.
            firmware: The latest firmware.

        Returns:
            A list of topics, payloads and whether the message must be retained.
        """
        base_topic = (
            f"{self._config.hass_discovery_prefix}/{Platform.UPDATE}"
            f"/{device.unique_id}/{FIRMWARE_KEY}"
        )
        discovery = HassDiscoveryInfo(
            availability_topic=f"{base_topic}/availability",
            config_topic=f"{base_topic}/config",
            device=self._get_discovery_device(device),
            device_class="firmware",
            entity_category=EntityCategory.DIAGNOSTIC,
            json_attributes_topic=f"{base_topic}/attributes",
            name="Firmware",
            retain=self._config.mqtt_retain,
            state_topic=f"{base_topic}/state",
            unique_id=f"{device.unique_id}_{FIRMWARE_KEY}",
        )
        if prefix := self._config.hass_entity_id_prefix:
            discovery.default_entity_id = f"{Platform.UPDATE}.{prefix}_{FIRMWARE_KEY}"

        state = {"installed_version": version, "latest_version": firmware.version}
        if firmware.notes:
            state["release_summary"] = firmware.notes

        messages: list[tuple[str, CalculatedValueType | dict[str, str], bool]] = []
        if self._discovery_infos.get(discovery.unique_id) != discovery:
            self._discovery_infos[discovery.unique_id] = discovery
            config = {k: v for k, v in asdict(discovery).items() if v is not None}
            messages.append((discovery.config_topic, config, True))
        messages.append(
            (
                discovery.availability_topic,
                AVAILABILITY_ONLINE,
                self._config.mqtt_retain,
            )
        )
        messages.append((discovery.state_topic, state, self._config.mqtt_retain))
        return messages

    def _get_data_point_key(
        self, payload_key: str, data_point: CalculatedDataPoint
    ) -> str:
        """Get the data point key."""
        if data_point.data_point_key in (DATA_POINT_GLOB_BATT, DATA_POINT_GLOB_VOLT):
            strategy = get_battery_strategy(self._config, payload_key)
            if strategy == BatteryStrategy.BOOLEAN:
                data_point_key = DATA_POINT_BATTERY_BOOLEAN
            elif strategy == BatteryStrategy.NUMERIC:
                data_point_key = DATA_POINT_BATTERY_NUMERIC
            else:
                data_point_key = DATA_POINT_BATTERY_PERCENTAGE
        else:
            data_point_key = data_point.data_point_key

        return data_point_key

    def _get_name(self, payload_key: str) -> str:
        """Get the entity name for a payload key.

        The sensor name map can name a single payload key or give a soil channel
        (CH<n>) a location that prefixes every sensor on that channel. A soil channel
        that isn't in the map uses the name assigned to it on the gateway.
        """
        sensor_name_map = self._config.sensor_name_map

        if name := sensor_name_map.get(payload_key):
            return name

        friendly = self._config.hass_discovery_friendly_names
        if not friendly and (name := SENSOR_NAMES.get(payload_key)):
            return name

        match = SOIL_PAYLOAD_KEY_REGEX.fullmatch(payload_key)
        if match and (name := SOIL_SENSOR_NAMES.get(match["prefix"])):
            channel = match["channel"]
            if location := sensor_name_map.get(
                f"CH{channel}"
            ) or self._soil_channel_names.get(channel):
                return f"{location} {name}"
            if not friendly:
                return f"{name} {channel}"

        if friendly:
            return get_friendly_name(payload_key)
        return payload_key

    def _get_display_precision(
        self, data_point: CalculatedDataPoint, description: EntityDescription | None
    ) -> int | None:
        """Get the suggested display precision for a data point.

        This is a display-only hint for Home Assistant; the published state value is
        never rounded or otherwise altered by it.

        Note that Home Assistant's frontend only formats states it considers numeric,
        which it decides from the presence of a unit of measurement or a state class.
        A unitless data point therefore only gets a precision if its entity description
        also carries a state class -- anything else would be written to the entity
        registry and then ignored.

        Args:
            data_point: A parsed CalculatedDataPoint object.
            description: The data point's EntityDescription (if one exists).

        Returns:
            A number of decimal places (if one is applicable).
        """
        if PLATFORM_MAP[data_point.data_type] is not Platform.SENSOR:
            # Precision is meaningless for binary sensors:
            return None

        if data_point.unit is not None:
            return UNIT_DISPLAY_PRECISION.get(data_point.unit)

        # Unitless data points are only given a precision if their entity description
        # opts in. Doing so is only useful alongside a state class, since Home
        # Assistant won't number-format a state that has neither a unit nor a state
        # class; this also keeps string-valued data points (perceptions, zones,
        # cardinal directions, etc.) out of it:
        if description is not None:
            return description.suggested_display_precision

        return None

    def _get_discovery_device(self, device: Device) -> HassDiscoveryDevice:
        """Get the discovery payload's device."""
        return HassDiscoveryDevice(
            identifiers=[device.unique_id],
            manufacturer=device.manufacturer,
            model=device.model,
            name=device.name,
            sw_version=device.station_type,
        )

    def _get_discovery_info(
        self, device: Device, payload_key: str, data_point: CalculatedDataPoint
    ) -> HassDiscoveryInfo:
        """Get the discovery payload from a payload."""
        base_topic = (
            f"{self._config.hass_discovery_prefix}/{PLATFORM_MAP[data_point.data_type]}"
            f"/{device.unique_id}/{payload_key}"
        )

        discovery = HassDiscoveryInfo(
            availability_topic=f"{base_topic}/availability",
            config_topic=f"{base_topic}/config",
            device=self._get_discovery_device(device),
            json_attributes_topic=f"{base_topic}/attributes",
            name=self._get_name(payload_key),
            retain=self._config.mqtt_retain,
            state_topic=f"{base_topic}/state",
            unique_id=f"{device.unique_id}_{payload_key}",
        )

        if PLATFORM_MAP[data_point.data_type] == Platform.SENSOR:
            discovery.expire_after = self._config.hass_expire_after

        if self._config.hass_entity_id_prefix:
            platform = PLATFORM_MAP[data_point.data_type]
            prefix = self._config.hass_entity_id_prefix
            discovery.default_entity_id = f"{platform}.{prefix}_{payload_key}"
        if data_point.unit:
            discovery.unit_of_measurement = data_point.unit

        # If we have an entity description, use it:
        data_point_key = self._get_data_point_key(payload_key, data_point)
        if description := ENTITY_DESCRIPTIONS.get(data_point_key):
            if description.device_class:
                discovery.device_class = UNIT_DEVICE_CLASS_OVERRIDES.get(
                    data_point_key, {}
                ).get(discovery.unit_of_measurement, description.device_class)
            if description.entity_category:
                discovery.entity_category = description.entity_category
            if description.icon:
                discovery.icon = description.icon
            if description.state_class:
                discovery.state_class = STATE_CLASS_OVERRIDES.get(
                    payload_key, description.state_class
                )
        else:
            LOGGER.debug(
                "No entity description found for data point %s", data_point_key
            )

        if self._config.hass_discovery_display_precision:
            discovery.suggested_display_precision = self._get_display_precision(
                data_point, description
            )

        return discovery

    async def async_publish(self, data: dict[str, CalculatedValueType]) -> None:
        """Publish to MQTT.

        Args:
            data: A data payload.

        Raises:
            MqttError: Raised on any MQTT error.
        """
        await self._async_poll_soil_channel_names()

        processed_data = ProcessedData(self._config, data)
        tasks: list[asyncio.Task] = []

        for payload_key, data_point in processed_data.output.items():
            discovery_info = self._get_discovery_info(
                processed_data.device, payload_key, data_point
            )

            if self._discovery_infos.get(discovery_info.unique_id) != discovery_info:
                LOGGER.debug(
                    "Publishing discovery info for %s", discovery_info.unique_id
                )
                self._discovery_infos[discovery_info.unique_id] = discovery_info
                tasks.append(
                    asyncio.create_task(
                        self._client.publish(
                            discovery_info.config_topic,
                            payload=generate_mqtt_payload(
                                asdict(
                                    discovery_info,
                                    dict_factory=lambda x: {
                                        k: v for (k, v) in x if v is not None
                                    },
                                )
                            ),
                            # We always retain the config payload:
                            # https://github.com/bachya/ecowitt2mqtt/issues/760#issuecomment-1821340217
                            retain=True,
                        )
                    )
                )

            for topic, payload in (
                (
                    discovery_info.availability_topic,
                    get_availability_payload(data_point),
                ),
                (discovery_info.json_attributes_topic, data_point.attributes),
                (
                    discovery_info.state_topic,
                    data_point.value,
                ),
            ):
                tasks.append(
                    asyncio.create_task(
                        self._client.publish(
                            topic,
                            payload=generate_mqtt_payload(payload),
                            retain=self._config.mqtt_retain,
                        )
                    )
                )

        if checked := self._check_firmware(processed_data.device.station_type):
            for topic, payload, retain in self._get_firmware_messages(
                processed_data.device, *checked
            ):
                tasks.append(
                    asyncio.create_task(
                        self._client.publish(
                            topic, payload=generate_mqtt_payload(payload), retain=retain
                        )
                    )
                )

        try:
            await asyncio.gather(*tasks)
        except MqttError:
            for task in tasks:
                task.cancel()
            raise

        LOGGER.info("Published to Home Assistant MQTT Discovery")
        LOGGER.debug("Published data: %s", processed_data.output)
