"""Switch platform for Daikin Tuya IR auxiliary toggles."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import (
    SwitchDeviceClass,
    SwitchEntity,
    SwitchEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import (
    DOMAIN,
    SWITCH_COMFORT,
    SWITCH_ECONO,
    SWITCH_INTELLIGENT_EYE,
    SWITCH_OUTDOOR_QUIET,
)
from .coordinator import DaikinTuyaIRCoordinator


@dataclass(frozen=True, kw_only=True)
class DaikinSwitchDescription(SwitchEntityDescription):
    """Describe a Daikin IR state toggle switch."""

    flag_key: str
    device_class: SwitchDeviceClass | None = None


SWITCH_DESCRIPTIONS: tuple[DaikinSwitchDescription, ...] = (
    DaikinSwitchDescription(
        key="econo",
        name="Econo",
        icon="mdi:leaf",
        entity_category=EntityCategory.CONFIG,
        flag_key=SWITCH_ECONO,
    ),
    DaikinSwitchDescription(
        key="comfort",
        name="Comfort Airflow",
        icon="mdi:air-filter",
        entity_category=EntityCategory.CONFIG,
        flag_key=SWITCH_COMFORT,
    ),
    DaikinSwitchDescription(
        key="intelligent_eye",
        name="Intelligent Eye",
        icon="mdi:motion-sensor",
        entity_category=EntityCategory.CONFIG,
        flag_key=SWITCH_INTELLIGENT_EYE,
    ),
    DaikinSwitchDescription(
        key="outdoor_quiet",
        name="Outdoor Quiet",
        icon="mdi:home-sound-out",
        entity_category=EntityCategory.CONFIG,
        flag_key=SWITCH_OUTDOOR_QUIET,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Daikin Tuya IR companion switches from a config entry."""
    coordinator: DaikinTuyaIRCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        DaikinTuyaIRSwitch(coordinator, entry, description)
        for description in SWITCH_DESCRIPTIONS
    )


class DaikinTuyaIRSwitch(SwitchEntity, RestoreEntity):
    """Representation of an independent Daikin ARC480 feature toggle."""

    entity_description: DaikinSwitchDescription
    _attr_has_entity_name = True
    _attr_assumed_state = False

    def __init__(
        self,
        coordinator: DaikinTuyaIRCoordinator,
        entry: ConfigEntry,
        description: DaikinSwitchDescription,
    ) -> None:
        self._coordinator = coordinator
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def is_on(self) -> bool:
        return self._coordinator.switches.get(self.entity_description.flag_key, False)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            self._coordinator.register_listener(self._handle_coordinator_update)
        )
        if (last_state := await self.async_get_last_state()) is not None:
            if last_state.state == "on":
                self._coordinator.switches[self.entity_description.flag_key] = True

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._coordinator.async_set_switch(self.entity_description.flag_key, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._coordinator.async_set_switch(self.entity_description.flag_key, False)
