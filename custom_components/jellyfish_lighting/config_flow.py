"""Config flow for JellyFish Lighting."""

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.exceptions import HomeAssistantError
import voluptuous as vol

from .api import JellyfishLightingApiClient
from .const import (
    LOGGER,
    DOMAIN,
    CONF_ADDRESS,
    CONF_NAME,
    CONF_HOSTNAME,
    CONF_VERSION,
)


class JellyfishLightingFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow for JellyFish Lighting"""

    VERSION = 1

    async def _async_get_controller_data(self, host: str) -> dict[str, Any]:
        """Connects to the controller at host and returns the entry data for it.

        Raises HomeAssistantError if the controller can't be reached.
        """
        client = JellyfishLightingApiClient(host, None, self.hass)
        try:
            LOGGER.info(
                "Testing connection to JellyFish Lighting controller at %s...", host
            )
            await client.async_connect()
            LOGGER.info(
                "Successfully connected to JellyFish Lighting controller at %s!",
                host,
            )
            await client.async_get_controller_info()
            return {
                CONF_ADDRESS: host,
                CONF_NAME: client.name,
                CONF_HOSTNAME: client.hostname,
                CONF_VERSION: client.version,
            }
        finally:
            try:
                await client.async_disconnect()
            except HomeAssistantError:
                LOGGER.warning("Failed to disconnect from the JellyFish controller")

    def _other_entry_has_controller(
        self, hostname: str | None, entry_id: str | None = None
    ) -> bool:
        """Whether an entry other than entry_id is set up for the controller.

        Entries created before 1.3.13 have no unique ID until their next setup,
        so the hostname saved in their data is checked too.
        """
        if not hostname:
            return False
        return any(
            hostname in (entry.unique_id, entry.data.get(CONF_HOSTNAME))
            for entry in self._async_current_entries(include_ignore=False)
            if entry.entry_id != entry_id
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle a flow initialized by the user."""
        errors = {}

        if user_input is not None:
            host = user_input[CONF_ADDRESS]
            try:
                data = await self._async_get_controller_data(host)
            except HomeAssistantError:
                LOGGER.exception(
                    "Failed to connect to JellyFish Lighting controller at %s", host
                )
                errors["base"] = "cannot_connect"
            else:
                hostname = data[CONF_HOSTNAME]
                if hostname:
                    await self.async_set_unique_id(hostname)
                    # A known controller at a new address: update the entry
                    self._abort_if_unique_id_configured(updates={CONF_ADDRESS: host})
                if self._other_entry_has_controller(hostname):
                    return self.async_abort(reason="already_configured")
                return self.async_create_entry(title=host, data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): str}),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user change the controller's address."""
        entry = self._get_reconfigure_entry()
        errors = {}

        if user_input is not None:
            host = user_input[CONF_ADDRESS]
            try:
                data = await self._async_get_controller_data(host)
            except HomeAssistantError:
                LOGGER.exception(
                    "Failed to connect to JellyFish Lighting controller at %s", host
                )
                errors["base"] = "cannot_connect"
            else:
                hostname = data[CONF_HOSTNAME]
                if self._other_entry_has_controller(hostname, entry.entry_id):
                    return self.async_abort(reason="already_configured")
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=hostname or entry.unique_id,
                    # Keep what's saved for anything the controller didn't report
                    data_updates={k: v for k, v in data.items() if v is not None},
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {vol.Required(CONF_ADDRESS, default=entry.data.get(CONF_ADDRESS)): str}
            ),
            errors=errors,
        )
