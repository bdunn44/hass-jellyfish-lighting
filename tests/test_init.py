"""Tests for setting up the integration and its actions."""

from datetime import timedelta
import json
from unittest.mock import patch

import pytest

from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.jellyfish_lighting import async_remove_config_entry_device
from custom_components.jellyfish_lighting.api import (
    JellyfishLightingApiClient,
    JellyFishLightingZoneData,
)
from custom_components.jellyfish_lighting.const import (
    CONF_ADDRESS,
    CONF_HOSTNAME,
    CONF_NAME,
    DOMAIN,
)

from .conftest import FIREWORKS, HOSTNAME, find_device

PATTERN = "Halloween/Candy Corn Fireworks"


async def fake_get_data(self):
    """Populates the client as a poll of a controller on firmware 4.6.1 would."""
    self.name = "Test JellyFish"
    self.hostname = HOSTNAME
    self.version = "4.6.1"
    self.zones = ["Front", "Back"]
    self.states = {zone: JellyFishLightingZoneData(False) for zone in self.zones}
    self._controller_patterns = ["Christmas/Mint"]
    self._update_patterns()


async def fake_get_data_before_info(self):
    """A poll that finishes before the controller has reported its info."""
    await fake_get_data(self)
    self.name = None
    self.hostname = None


async def fake_get_data_other(self):
    """A poll of a second controller with the same zone names."""
    await fake_get_data(self)
    self.name = "Other JellyFish"
    self.hostname = "JellyFish-OTHER.local"


@pytest.fixture
async def setup_entry(hass, config_entry):
    with patch.object(JellyfishLightingApiClient, "async_get_data", fake_get_data):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()
        yield config_entry


async def test_device_reports_current_firmware(hass, setup_entry):
    # The config entry was created on 3.1.4; the controller now reports 4.6.1
    device = find_device(hass, setup_entry, HOSTNAME)

    assert device.sw_version == "4.6.1"
    entities = er.async_entries_for_device(er.async_get(hass), device.id)
    assert len(entities) == 2


async def test_setup_gives_older_entries_a_unique_id(hass, setup_entry):
    assert setup_entry.unique_id == HOSTNAME


async def test_setup_leaves_a_duplicate_entry_without_unique_id(hass, setup_entry):
    """A controller added twice before 1.3.13 keeps working on both entries."""
    duplicate = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_ADDRESS: "192.0.2.10",
            CONF_NAME: "Test JellyFish",
            CONF_HOSTNAME: HOSTNAME,
        },
    )
    duplicate.add_to_hass(hass)
    with patch.object(JellyfishLightingApiClient, "async_get_data", fake_get_data):
        assert await hass.config_entries.async_setup(duplicate.entry_id)
        await hass.async_block_till_done()

    assert duplicate.unique_id is None


async def test_device_firmware_is_refreshed_after_an_update(hass, setup_entry):
    client = hass.data[DOMAIN][setup_entry.entry_id].api
    client.version = "4.7.0"
    client._update_device_info()

    assert find_device(hass, setup_entry, HOSTNAME).sw_version == "4.7.0"


async def test_device_uses_saved_info_until_controller_reports_it(hass, config_entry):
    with patch.object(
        JellyfishLightingApiClient, "async_get_data", fake_get_data_before_info
    ):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    assert find_device(hass, config_entry, None) is None
    device = find_device(hass, config_entry, HOSTNAME)
    assert device.name == "Test JellyFish"
    entities = er.async_entries_for_device(er.async_get(hass), device.id)
    assert len(entities) == 2
    assert config_entry.title == f"Test JellyFish ({HOSTNAME})"


async def test_controllers_can_share_a_zone_name(hass, setup_entry):
    other = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_ADDRESS: "192.0.2.11",
            CONF_NAME: "Other JellyFish",
            CONF_HOSTNAME: "JellyFish-OTHER.local",
        },
    )
    other.add_to_hass(hass)
    with patch.object(
        JellyfishLightingApiClient, "async_get_data", fake_get_data_other
    ):
        assert await hass.config_entries.async_setup(other.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get("light.test_jellyfish_front")
    assert hass.states.get("light.other_jellyfish_front")


async def test_zone_name_unique_ids_are_migrated(hass, config_entry):
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "light", DOMAIN, "front", config_entry=config_entry
    )
    with patch.object(JellyfishLightingApiClient, "async_get_data", fake_get_data):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    migrated = registry.async_get(old.entity_id)
    assert migrated.unique_id == f"{config_entry.entry_id}_front"
    assert hass.states.get(old.entity_id)
    assert len(er.async_entries_for_config_entry(registry, config_entry.entry_id)) == 2


async def test_migration_skips_ids_already_in_use(hass, config_entry):
    registry = er.async_get(hass)
    for unique_id in ("front", f"{config_entry.entry_id}_front"):
        registry.async_get_or_create(
            "light", DOMAIN, unique_id, config_entry=config_entry
        )
    with patch.object(JellyfishLightingApiClient, "async_get_data", fake_get_data):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get("light.test_jellyfish_back")


async def test_only_stale_devices_can_be_removed(hass, setup_entry):
    registry = dr.async_get(hass)
    current = find_device(hass, setup_entry, HOSTNAME)
    stale = registry.async_get_or_create(
        config_entry_id=setup_entry.entry_id,
        identifiers={(DOMAIN, "JellyFish-OLD.local")},
    )

    assert await async_remove_config_entry_device(hass, setup_entry, stale)
    assert not await async_remove_config_entry_device(hass, setup_entry, current)


async def test_forget_action(hass, setup_entry):
    api = hass.data[DOMAIN][setup_entry.entry_id].api
    api._captured[PATTERN] = json.dumps(FIREWORKS)
    api._update_patterns()

    await hass.services.async_call(
        DOMAIN, "forget_captured_pattern", {"pattern": PATTERN}, blocking=True
    )

    assert PATTERN not in api.patterns
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "forget_captured_pattern", {"pattern": PATTERN}, blocking=True
        )


async def test_saved_pattern_cannot_be_forgotten(hass, setup_entry):
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "forget_captured_pattern",
            {"pattern": "Christmas/Mint"},
            blocking=True,
        )


async def test_captured_patterns_loaded_on_setup(hass, hass_storage, config_entry):
    hass_storage[f"{DOMAIN}.captured_patterns.{config_entry.entry_id}"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.captured_patterns.{config_entry.entry_id}",
        "data": {PATTERN: json.dumps(FIREWORKS)},
    }
    with patch.object(JellyfishLightingApiClient, "async_get_data", fake_get_data):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("light.test_jellyfish_front")
    assert state.attributes["effect_list"] == ["Christmas/Mint", PATTERN]


async def test_removing_entry_deletes_captured_patterns(
    hass, hass_storage, setup_entry
):
    api = hass.data[DOMAIN][setup_entry.entry_id].api
    api._captured[PATTERN] = json.dumps(FIREWORKS)
    api._patterns_changed()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=10))
    await hass.async_block_till_done()
    key = f"{DOMAIN}.captured_patterns.{setup_entry.entry_id}"
    assert key in hass_storage

    await hass.config_entries.async_remove(setup_entry.entry_id)
    await hass.async_block_till_done()

    assert key not in hass_storage
