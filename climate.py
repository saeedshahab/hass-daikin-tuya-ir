"""Climate platform for Daikin Tuya IR integration."""
from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.components.climate.const import (
    PRESET_BOOST,
    PRESET_NONE,
    SWING_BOTH,
    SWING_HORIZONTAL,
    SWING_OFF,
    SWING_VERTICAL,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DAIKIN_FAN_MODES, DOMAIN
from .coordinator import DaikinTuyaIRCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Daikin Tuya IR climate entity from a config entry."""
    coordinator: DaikinTuyaIRCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DaikinTuyaIRClimateEntity(coordinator, entry)])


class DaikinTuyaIRClimateEntity(ClimateEntity, RestoreEntity):
    """Main thermostat entity for Daikin ARC480 IR control."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1.0
    _attr_min_temp = 18.0
    _attr_max_temp = 30.0
    _attr_hvac_modes = [
        HVACMode.OFF,
        HVACMode.HEAT_COOL,
        HVACMode.COOL,
        HVACMode.HEAT,
        HVACMode.DRY,
        HVACMode.FAN_ONLY,
    ]
    _attr_fan_modes = DAIKIN_FAN_MODES
    _attr_swing_modes = [SWING_OFF, SWING_VERTICAL, SWING_HORIZONTAL, SWING_BOTH]
    _attr_preset_modes = [PRESET_NONE, PRESET_BOOST]

    def __init__(self, coordinator: DaikinTuyaIRCoordinator, entry: ConfigEntry) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_climate"
        self._attr_device_info = coordinator.device_info

    @property
    def supported_features(self) -> ClimateEntityFeature:
        features = (
            ClimateEntityFeature.FAN_MODE
            | ClimateEntityFeature.SWING_MODE
            | ClimateEntityFeature.PRESET_MODE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        )
        if self._coordinator.hvac_mode not in (HVACMode.DRY, HVACMode.FAN_ONLY):
            features |= ClimateEntityFeature.TARGET_TEMPERATURE
        return features

    @property
    def hvac_mode(self) -> HVACMode:
        return self._coordinator.hvac_mode

    @property
    def native_target_temperature(self) -> float | None:
        if self._coordinator.hvac_mode in (HVACMode.DRY, HVACMode.FAN_ONLY):
            return None
        return self._coordinator.target_temp

    @property
    def native_current_temperature(self) -> float | None:
        if not self._coordinator.temp_sensor:
            return None
        state = self.hass.states.get(self._coordinator.temp_sensor)
        if state and state.state not in ("unknown", "unavailable"):
            try:
                return float(state.state)
            except ValueError:
                return None
        return None

    @property
    def current_humidity(self) -> float | None:
        if not self._coordinator.humidity_sensor:
            return None
        state = self.hass.states.get(self._coordinator.humidity_sensor)
        if state and state.state not in ("unknown", "unavailable"):
            try:
                return float(state.state)
            except ValueError:
                return None
        return None

    @property
    def fan_mode(self) -> str:
        return self._coordinator.fan_mode

    @property
    def swing_mode(self) -> str:
        return self._coordinator.swing_mode

    @property
    def preset_mode(self) -> str:
        return self._coordinator.preset_mode

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"last_on_mode": self._coordinator.last_on_mode}

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            self._coordinator.register_listener(self._handle_coordinator_update)
        )
        if (last_state := await self.async_get_last_state()) is not None:
            if last_state.state in self._attr_hvac_modes:
                self._coordinator.hvac_mode = HVACMode(last_state.state)
                if self._coordinator.hvac_mode != HVACMode.OFF:
                    self._coordinator.last_on_mode = self._coordinator.hvac_mode
            if (saved := last_state.attributes.get("last_on_mode")) in self._attr_hvac_modes:
                if saved != HVACMode.OFF:
                    self._coordinator.last_on_mode = HVACMode(saved)
            if (temp := last_state.attributes.get(ATTR_TEMPERATURE)) is not None:
                self._coordinator.target_temp = float(temp)
            if (fan := last_state.attributes.get("fan_mode")) in DAIKIN_FAN_MODES:
                self._coordinator.fan_mode = fan
            if (swing := last_state.attributes.get("swing_mode")) in self._attr_swing_modes:
                self._coordinator.swing_mode = swing
            if (preset := last_state.attributes.get("preset_mode")) in self._attr_preset_modes:
                self._coordinator.preset_mode = preset

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        await self._coordinator.async_set_hvac_mode(hvac_mode)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        if (temp := kwargs.get(ATTR_TEMPERATURE)) is not None:
            await self._coordinator.async_set_temperature(float(temp))

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        await self._coordinator.async_set_fan_mode(fan_mode)

    async def async_set_swing_mode(self, swing_mode: str) -> None:
        await self._coordinator.async_set_swing_mode(swing_mode)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self._coordinator.async_set_preset_mode(preset_mode)

    async def async_turn_on(self) -> None:
        await self._coordinator.async_turn_on()

    async def async_turn_off(self) -> None:
        await self._coordinator.async_turn_off()
