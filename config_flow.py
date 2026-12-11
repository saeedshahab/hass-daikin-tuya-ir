"""Config flow for Daikin Tuya IR Climate integration."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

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
)


def _build_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, "Daikin AC")): str,
            vol.Required(
                CONF_REMOTE_ENTITY, default=defaults.get(CONF_REMOTE_ENTITY, "")
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["remote", "text"])
            ),
            vol.Optional(
                CONF_TEMP_SENSOR,
                description={"suggested_value": defaults.get(CONF_TEMP_SENSOR)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
            ),
            vol.Optional(
                CONF_HUMIDITY_SENSOR,
                description={"suggested_value": defaults.get(CONF_HUMIDITY_SENSOR)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="humidity")
            ),
            vol.Optional(
                CONF_HEAD, default=defaults.get(CONF_HEAD, DEFAULT_HEAD)
            ): str,
            vol.Optional(
                CONF_DEVICE, default=defaults.get(CONF_DEVICE, DEFAULT_DEVICE)
            ): str,
            vol.Optional(
                CONF_RAW_PREFIX, default=defaults.get(CONF_RAW_PREFIX, DEFAULT_RAW_PREFIX)
            ): str,
        }
    )


class DaikinTuyaIRConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Daikin Tuya IR Climate."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_NAME].lower().replace(" ", "_"))
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)

        return self.async_show_form(step_id="user", data_schema=_build_schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return DaikinTuyaIROptionsFlow(config_entry)


class DaikinTuyaIROptionsFlow(OptionsFlow):
    """Handle options flow to edit sensors or IR parameters without re-adding."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self._config_entry.data, **self._config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_build_schema(current))
