"""Config flow for Kitchen Orders."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import CONF_TITLE, DEFAULT_TITLE, DOMAIN


class KitchenOrdersConfigFlow(ConfigFlow, domain=DOMAIN):
    """Only the name in the sidebar is asked for, everything else is set in the panel."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="Kitchen Orders", data=self._data(user_input))
        return self.async_show_form(step_id="user", data_schema=self._schema(DEFAULT_TITLE))

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            return self.async_update_reload_and_abort(entry, data_updates=self._data(user_input))
        return self.async_show_form(step_id="reconfigure", data_schema=self._schema(entry.data[CONF_TITLE]))

    @staticmethod
    def _data(user_input: dict[str, Any]) -> dict[str, Any]:
        return {CONF_TITLE: user_input[CONF_TITLE].strip() or DEFAULT_TITLE}

    @staticmethod
    def _schema(title: str) -> vol.Schema:
        return vol.Schema({vol.Required(CONF_TITLE, default=title): str})
