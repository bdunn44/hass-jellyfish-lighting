"""Tests for the firmware update entity."""

import json
from unittest.mock import patch

import pytest

from homeassistant.helpers import entity_registry as er

from custom_components.jellyfish_lighting import api as api_module
from custom_components.jellyfish_lighting.api import JellyfishLightingApiClient
from custom_components.jellyfish_lighting.const import DOMAIN

from .conftest import push
from .test_init import fake_get_data


def version_message(ver="4.6.1", is_update=False):
    """The controller's reply to a firmware version request."""
    return json.dumps(
        {
            "cmd": "fromCtlr",
            "version": {"ver": ver, "details": f"{ver} build", "isUpdate": is_update},
        }
    )


@pytest.fixture
async def client(hass, config_entry):
    with patch.object(JellyfishLightingApiClient, "async_get_data", fake_get_data):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()
        yield hass.data[DOMAIN][config_entry.entry_id].api


def update_state(hass, config_entry):
    entity_id = er.async_get(hass).async_get_entity_id(
        "update", DOMAIN, f"{config_entry.entry_id}_firmware"
    )
    assert entity_id == "update.test_jellyfish_firmware"
    return hass.states.get(entity_id)


async def test_state_is_unknown_until_the_controller_reports(
    hass, config_entry, client
):
    assert update_state(hass, config_entry).state == "unknown"


async def test_no_update_available(hass, config_entry, client):
    await push(hass, client, version_message(is_update=False))

    state = update_state(hass, config_entry)
    assert state.state == "off"
    assert state.attributes["installed_version"] == "4.6.1"
    assert state.attributes["latest_version"] == "4.6.1"


async def test_update_available(hass, config_entry, client):
    await push(hass, client, version_message(is_update=True))

    state = update_state(hass, config_entry)
    assert state.state == "on"
    assert state.attributes["installed_version"] == "4.6.1"
    assert state.attributes["latest_version"] == "newer than 4.6.1"
    assert "JellyFish Lighting app" in state.attributes["release_summary"]
    # The controller can't be told to update, so there is no install button
    assert state.attributes["supported_features"] == 0


async def test_update_clears_after_the_firmware_is_installed(
    hass, config_entry, client
):
    await push(hass, client, version_message(is_update=True))
    await push(hass, client, version_message("4.7.0", is_update=False))

    state = update_state(hass, config_entry)
    assert state.state == "off"
    assert state.attributes["installed_version"] == "4.7.0"


async def test_firmware_is_checked_once_per_interval(hass):
    client = JellyfishLightingApiClient("192.0.2.10", None, hass)
    with patch.object(client._controller, "get_firmware_version") as get_version:
        await client._async_check_firmware()
        assert get_version.call_count == 0

        client._last_firmware_check -= api_module.FIRMWARE_CHECK_INTERVAL
        await client._async_check_firmware()
        await client._async_check_firmware()
        assert get_version.call_count == 1
