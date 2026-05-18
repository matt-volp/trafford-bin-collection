from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN, CONF_WEEKDAY, CONF_CALENDAR, ALLOWED_WEEKDAYS, CALENDARS

class TraffordBinCollectionConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None) -> FlowResult:
        if user_input is None:
            schema = vol.Schema({
                vol.Required(CONF_WEEKDAY, default="Monday"): vol.In(ALLOWED_WEEKDAYS),
                vol.Required(CONF_CALENDAR, default="A"): vol.In(CALENDARS),
            })
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                description_placeholders={"schedule_url": "https://legacy.trafford.gov.uk/bincollections"},
            )

        # One instance per (weekday, calendar)
        await self.async_set_unique_id(f"{user_input[CONF_WEEKDAY]}_{user_input[CONF_CALENDAR]}")
        self._abort_if_unique_id_configured()

        title = f"Trafford Bin Collection {user_input[CONF_WEEKDAY]} {user_input[CONF_CALENDAR]}"
        return self.async_create_entry(title=title, data=user_input)

    async def async_step_reconfigure(self, user_input=None) -> FlowResult:
        """Handle reconfiguration of the integration."""
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        
        if user_input is None:
            schema = vol.Schema({
                vol.Required(CONF_WEEKDAY, default=entry.data.get(CONF_WEEKDAY, "Monday")): vol.In(ALLOWED_WEEKDAYS),
                vol.Required(CONF_CALENDAR, default=entry.data.get(CONF_CALENDAR, "A")): vol.In(CALENDARS),
            })
            return self.async_show_form(step_id="reconfigure", data_schema=schema)

        # Update the entry with new data
        return self.async_update_reload_and_abort(
            entry,
            data=user_input,
            reason="reconfigure_successful"
        )