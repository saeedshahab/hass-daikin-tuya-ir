"""State coordinator for Daikin Tuya IR Device & Entities."""
from __future__ import annotations

from collections.abc import Callable
import logging

from homeassistant.components.climate import HVACMode
from homeassistant.components.climate.const import (
    FAN_AUTO,
    PRESET_BOOST,
    PRESET_NONE,
    SWING_OFF,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo

from .const import (
    CONF_DEVICE,
    CONF_HEAD,
    CONF_HUMIDITY_SENSOR,
    CONF_RAW_PREFIX,
    CONF_REMOTE_ENTITY,
    CONF_TEMP_SENSOR,
    DEFAULT_DEVICE,
    DEFAULT_HEAD,
    DEFAULT_RAW_PREFIX,
    DOMAIN,
    SWITCH_COMFORT,
    SWITCH_ECONO,
    SWITCH_INTELLIGENT_EYE,
    SWITCH_OUTDOOR_QUIET,
)
from .ir_encoder import build_daikin_tuya_mapper_string

_LOGGER = logging.getLogger(__name__)


class DaikinTuyaIRCoordinator:
    """Centralized state manager enforcing Daikin ARC480 hardware interlocks."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        data = {**entry.data, **entry.options}

        self.name: str = data[CONF_NAME]
        self.remote_entity: str = data[CONF_REMOTE_ENTITY]
        self.temp_sensor: str | None = data.get(CONF_TEMP_SENSOR)
        self.humidity_sensor: str | None = data.get(CONF_HUMIDITY_SENSOR)
        self.head: str = data.get(CONF_HEAD, DEFAULT_HEAD)
        self.device_name: str = data.get(CONF_DEVICE, DEFAULT_DEVICE)
        self.raw_prefix: str = data.get(CONF_RAW_PREFIX, DEFAULT_RAW_PREFIX)

        self.hvac_mode: HVACMode = HVACMode.OFF
        self.last_on_mode: HVACMode = HVACMode.HEAT_COOL
        self.target_temp: float = 24.0
        self.fan_mode: str = FAN_AUTO
        self.swing_mode: str = SWING_OFF
        self.preset_mode: str = PRESET_NONE

        self.switches: dict[str, bool] = {
            SWITCH_ECONO: False,
            SWITCH_COMFORT: False,
            SWITCH_INTELLIGENT_EYE: False,
            SWITCH_OUTDOOR_QUIET: False,
        }

        self._listeners: list[Callable[[], None]] = []

    @property
    def device_info(self) -> DeviceInfo:
        """Return shared DeviceInfo so climate and switches group under one Device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.entry.entry_id)},
            name=self.name,
            manufacturer="Daikin",
            model="ARC480 IR (TuyaLocal)",
        )

    def register_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Register an entity callback to refresh UI state on interlock changes."""
        self._listeners.append(listener)

        def _remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return _remove

    def notify_listeners(self) -> None:
        """Notify all attached entities to write their updated state to HA."""
        for listener in self._listeners:
            listener()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        self.hvac_mode = hvac_mode
        if hvac_mode != HVACMode.OFF:
            self.last_on_mode = hvac_mode
        if hvac_mode in (HVACMode.DRY, HVACMode.FAN_ONLY):
            self.switches[SWITCH_ECONO] = False
        await self.async_send_ir()

    async def async_set_temperature(self, temp: float) -> None:
        self.target_temp = temp
        if self.hvac_mode == HVACMode.OFF:
            self.hvac_mode = self.last_on_mode
        await self.async_send_ir()

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        self.fan_mode = fan_mode
        if self.preset_mode == PRESET_BOOST:
            self.preset_mode = PRESET_NONE
        if fan_mode != FAN_AUTO and self.switches[SWITCH_COMFORT]:
            self.switches[SWITCH_COMFORT] = False
        await self.async_send_ir()

    async def async_set_swing_mode(self, swing_mode: str) -> None:
        self.swing_mode = swing_mode
        if swing_mode != SWING_OFF and self.switches[SWITCH_COMFORT]:
            self.switches[SWITCH_COMFORT] = False
        await self.async_send_ir()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        self.preset_mode = preset_mode
        if preset_mode == PRESET_BOOST:
            self.switches[SWITCH_ECONO] = False
            self.switches[SWITCH_COMFORT] = False
            self.switches[SWITCH_OUTDOOR_QUIET] = False
            self.fan_mode = FAN_AUTO
        await self.async_send_ir()

    async def async_set_switch(self, key: str, state: bool) -> None:
        self.switches[key] = state
        if state:
            if key in (SWITCH_ECONO, SWITCH_COMFORT, SWITCH_OUTDOOR_QUIET):
                if self.preset_mode == PRESET_BOOST:
                    self.preset_mode = PRESET_NONE
            if key == SWITCH_COMFORT:
                self.fan_mode = FAN_AUTO
                self.swing_mode = SWING_OFF
            if key == SWITCH_ECONO and self.hvac_mode in (HVACMode.DRY, HVACMode.FAN_ONLY):
                self.switches[SWITCH_ECONO] = False
        await self.async_send_ir()

    async def async_turn_on(self) -> None:
        if self.hvac_mode == HVACMode.OFF:
            self.hvac_mode = self.last_on_mode
        await self.async_send_ir()

    async def async_turn_off(self) -> None:
        self.hvac_mode = HVACMode.OFF
        await self.async_send_ir()

    async def async_send_ir(self) -> None:
        """Encode current state and dispatch to TuyaLocal IR blaster."""
        raw_cmd = build_daikin_tuya_mapper_string(
            head=self.head,
            hvac_mode=self.hvac_mode,
            last_on_mode=self.last_on_mode,
            target_temp=self.target_temp,
            fan_mode=self.fan_mode,
            swing_mode=self.swing_mode,
            preset_mode=self.preset_mode,
            econo=self.switches[SWITCH_ECONO],
            comfort=self.switches[SWITCH_COMFORT],
            intelligent_eye=self.switches[SWITCH_INTELLIGENT_EYE],
            outdoor_quiet=self.switches[SWITCH_OUTDOOR_QUIET],
        )
        _LOGGER.debug("Sending Daikin IR command: %s", raw_cmd)

        domain = self.remote_entity.split(".")[0]
        if domain == "remote":
            await self.hass.services.async_call(
                "remote",
                "send_command",
                {
                    "entity_id": self.remote_entity,
                    "device": self.device_name,
                    "command": f"{self.raw_prefix}{raw_cmd}",
                },
                blocking=True,
            )
        elif domain == "text":
            await self.hass.services.async_call(
                "text",
                "set_value",
                {"entity_id": self.remote_entity, "value": raw_cmd},
                blocking=True,
            )

        self.notify_listeners()
