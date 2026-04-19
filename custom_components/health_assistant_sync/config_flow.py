"""Config flow – one-click setup, no configuration needed."""
from __future__ import annotations

from homeassistant import config_entries
from .const import DOMAIN


class HealthSyncConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Single confirmation step – no token needed, HA auth handles security."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(title="Health Assistant Sync", data={})

        return self.async_show_form(step_id="user")
