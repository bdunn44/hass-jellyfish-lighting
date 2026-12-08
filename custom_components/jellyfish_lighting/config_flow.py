"""Adds config flow for Blueprint."""
from typing import Any
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult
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


class JellyfishLightingFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for JellyFish Lighting"""

    VERSION = 1
    CONNECTION_CLASS = config_entries.CONN_CLASS_LOCAL_POLL

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle a flow initialized by the user."""
        errors = {}

        if user_input is not None:
            host = user_input[CONF_ADDRESS]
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
                data = user_input.copy()
                data[CONF_NAME] = client.name
                data[CONF_HOSTNAME] = client.hostname
                data[CONF_VERSION] = client.version
                return self.async_create_entry(
                    title=user_input[CONF_ADDRESS], data=data
                )
            except HomeAssistantError:
                LOGGER.exception(
                    "Failed to connect to JellyFish Lighting controller at %s", host
                )
                errors["base"] = "cannot_connect"
            finally:
                try:
                    await client.async_disconnect()
                except HomeAssistantError:
                    LOGGER.warning("Failed to disconnect from the JellyFish controller")
        else:
            user_input = {}

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): str}),
            errors=errors or {},
        )
