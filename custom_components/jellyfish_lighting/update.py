"""Firmware update entity for JellyFish Lighting controllers."""

from homeassistant.components.update import UpdateDeviceClass, UpdateEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant

from . import JellyfishLightingDataUpdateCoordinator
from .const import DOMAIN
from .entity import JellyfishLightingEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Add the controller's firmware update entity."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([JellyfishFirmwareUpdate(coordinator, entry)])


class JellyfishFirmwareUpdate(JellyfishLightingEntity, UpdateEntity):
    """Shows whether the controller reports a firmware update.

    The controller says only that an update exists, not its version, and
    updates are installed from the JellyFish app, so this entity can't name
    the new version or install it.
    """

    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_translation_key = "firmware"

    def __init__(
        self, coordinator: JellyfishLightingDataUpdateCoordinator, entry: ConfigEntry
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_firmware"

    @property
    def installed_version(self) -> str | None:
        """The firmware version the controller is running."""
        return self.coordinator.api.version

    @property
    def latest_version(self) -> str | None:
        """The installed version, or a placeholder when an update exists."""
        installed = self.installed_version
        available = self.coordinator.api.update_available
        if installed is None or available is None:
            return None
        return f"newer than {installed}" if available else installed

    def version_is_newer(self, latest_version: str, installed_version: str) -> bool:
        """The placeholder isn't a version number, so compare by equality."""
        return latest_version != installed_version

    @property
    def release_summary(self) -> str | None:
        """Tell the user where to install the update."""
        if self.coordinator.api.update_available:
            return (
                "The controller reports that a firmware update is available. "
                "Install it from the JellyFish Lighting app."
            )
        return None
