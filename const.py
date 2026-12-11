"""Constants for Daikin Tuya IR Climate integration."""
from homeassistant.components.climate.const import (
    FAN_AUTO,
    FAN_DIFFUSE,
    FAN_HIGH,
    FAN_LOW,
    FAN_MEDIUM,
    FAN_MIDDLE,
    FAN_TOP,
)
from homeassistant.const import Platform

DOMAIN = "daikin_tuya_ir"
PLATFORMS: list[Platform] = [Platform.CLIMATE, Platform.SWITCH]

CONF_REMOTE_ENTITY = "remote_entity"
CONF_TEMP_SENSOR = "temperature_sensor"
CONF_HUMIDITY_SENSOR = "humidity_sensor"
CONF_HEAD = "head"
CONF_DEVICE = "device"
CONF_RAW_PREFIX = "raw_prefix"

DEFAULT_HEAD = "010ed800000000000700100032004100860536002603c9"
DEFAULT_DEVICE = "daikin_ac"
DEFAULT_RAW_PREFIX = "b64:"

DAIKIN_FAN_MODES: list[str] = [
    FAN_AUTO,
    FAN_DIFFUSE,
    FAN_LOW,
    FAN_MIDDLE,
    FAN_MEDIUM,
    FAN_HIGH,
    FAN_TOP,
]

SWITCH_ECONO = "econo"
SWITCH_COMFORT = "comfort"
SWITCH_INTELLIGENT_EYE = "intelligent_eye"
SWITCH_OUTDOOR_QUIET = "outdoor_quiet"
