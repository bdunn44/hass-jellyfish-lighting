"""Switch platform for jellyfish-lighting."""

import re
from typing import Any
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.components.light import (
    LightEntity,
    LightEntityFeature,
    ColorMode,
    ATTR_EFFECT,
    ATTR_BRIGHTNESS,
    ATTR_RGB_COLOR,
)
from .const import (
    LOGGER,
    DOMAIN,
    DEFAULT_BRIGHTNESS,
    DEFAULT_COLOR,
)
from . import JellyfishLightingDataUpdateCoordinator, JellyfishLightingApiClient
from .entity import JellyfishLightingEntity


def _to_jf_brightness(brightness: int) -> int:
    """Converts HA's 1..255 brightness to JellyFish's 1..100 scale"""
    return max(1, round(brightness / 255 * 100))


async def async_setup_entry(hass, entry, async_add_entities):
    """Setup light platform"""
    coord = hass.data[DOMAIN][entry.entry_id]

    # Unique IDs were the zone name alone, which clashes when two controllers
    # have a zone with the same name
    registry = er.async_get(hass)

    @callback
    def migrate_unique_id(entity: er.RegistryEntry) -> dict[str, str] | None:
        if entity.unique_id.startswith(f"{entry.entry_id}_"):
            return None
        unique_id = f"{entry.entry_id}_{entity.unique_id}"
        if registry.async_get_entity_id(entity.domain, DOMAIN, unique_id):
            return None
        return {"new_unique_id": unique_id}

    await er.async_migrate_entries(hass, entry.entry_id, migrate_unique_id)
    lights = [JellyfishLightingLight(coord, entry, zone) for zone in coord.api.zones]
    async_add_entities(lights)


class JellyfishLightingLight(JellyfishLightingEntity, LightEntity):
    """jellyfish-lighting light class."""

    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB
    _attr_icon = "mdi:led-strip-variant"
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: JellyfishLightingDataUpdateCoordinator,
        entry: ConfigEntry,
        zone: str,
    ) -> None:
        """Initialize."""
        self.api: JellyfishLightingApiClient = coordinator.api
        self.zone = zone
        zone_id = re.sub("[^a-z0-9]", "_", zone.lower().strip("_"))
        self._attr_unique_id = f"{entry.entry_id}_{zone_id}"
        self._attr_name = zone
        self._attr_is_on = False
        self._attr_effect = None
        self.api.register_push_listener(self)
        super().__init__(coordinator, entry)

    @property
    def unique_id(self) -> str:
        return self._attr_unique_id

    @property
    def available(self) -> bool:
        """Return True if entity is available.

        The controller closes idle WebSocket connections cleanly, and we
        reconnect automatically. Treat the entity as available while a
        (re)connect is in flight so a routine idle-close does not flap the
        light (and anything templated on it) to unavailable and back. It still
        reports unavailable when the controller is genuinely gone - i.e. once
        reconnect attempts have failed repeatedly.
        """
        if self.api.states.get(self.zone) is None:
            return False
        return self.api.available

    @property
    def effect_list(self) -> list[str]:
        """Return the list of supported effects."""
        return self.api.patterns

    @property
    def is_on(self) -> bool:
        """Return the state of the light."""
        state = self.api.states.get(self.zone)
        return state.is_on if state else False

    @property
    def effect(self) -> str | None:
        """Return the current effect of the light."""
        state = self.api.states.get(self.zone)
        return state.file if state else None

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        """Return the color value."""
        state = self.api.states.get(self.zone)
        return (state.color or DEFAULT_COLOR) if state else DEFAULT_COLOR

    @property
    def extra_state_attributes(self):
        """Add the running pattern's colors to the base attributes."""
        state = self.api.states.get(self.zone)
        return {
            **super().extra_state_attributes,
            "pattern_colors": state.pattern_colors if state else None,
        }

    @property
    def brightness(self) -> int | None:
        """Return the brightness of this light between 0..255."""
        state = self.api.states.get(self.zone)
        brightness = (state.brightness if state else None) or DEFAULT_BRIGHTNESS
        # JF API returns brightness as an int between 0 and 100
        return round(brightness / 100 * 255)

    async def async_added_to_hass(self) -> None:
        self._handle_coordinator_update()
        return await super().async_added_to_hass()

    async def async_refresh_data(self):
        """Refresh data for this entity"""
        await self.api.async_get_zone_states(self.zone)
        self._handle_coordinator_update()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the zone."""
        effect = kwargs.get(ATTR_EFFECT)
        rgb_color = kwargs.get(ATTR_RGB_COLOR)
        brightness = kwargs.get(ATTR_BRIGHTNESS)

        LOGGER.debug(
            "Turning on %s (effect: %s, color: %s, brightness: %s)",
            self.zone,
            effect,
            rgb_color,
            brightness,
        )
        if effect:
            # Convert HA's 0..255 brightness to JellyFish's 0..100 scale, if provided
            pattern_brightness = (
                _to_jf_brightness(brightness) if brightness is not None else None
            )
            await self.api.async_apply_pattern(effect, self.zone, pattern_brightness)
        elif rgb_color or brightness:
            # Fill in the blanks (kwargs only contains changed attributes)
            # Convert brightness back to a 0..100 value
            brightness = _to_jf_brightness(brightness or self.brightness)
            rgb_color = rgb_color or self.rgb_color
            await self.api.async_apply_color(rgb_color, brightness, self.zone)
        else:
            await self.api.async_turn_on(self.zone)
        await self.async_refresh_data()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the zone."""
        LOGGER.debug("Turning off zone '%s'", self.zone)
        await self.api.async_turn_off(self.zone)
        await self.async_refresh_data()
