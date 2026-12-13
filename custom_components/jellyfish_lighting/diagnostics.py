"""Diagnostics for JellyFish Lighting."""

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_ADDRESS, CONF_HOSTNAME, CONF_NAME, DOMAIN

# The address and hostname (which ends with part of the controller's MAC
# address) identify the user's network, and the name is chosen by the user
TO_REDACT = {CONF_ADDRESS, CONF_HOSTNAME, CONF_NAME, "title", "unique_id"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    client = coordinator.api
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "controller": {
            "firmware_version": client.version,
            "update_available": client.update_available,
            "connected": client.connected,
            "available": client.available,
            "last_update_success": coordinator.last_update_success,
            "zones": client.zones,
            "pattern_count": len(client.patterns),
            "captured_patterns": client.captured_patterns,
        },
        "zone_states": {
            zone: {
                "is_on": state.is_on,
                "file": state.file,
                "color": state.color,
                "brightness": state.brightness,
                "pattern_colors": state.pattern_colors,
            }
            for zone, state in client.states.items()
        },
    }
