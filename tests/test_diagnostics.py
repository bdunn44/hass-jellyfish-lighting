"""Tests for the diagnostics download."""

from unittest.mock import patch

from custom_components.jellyfish_lighting.api import JellyfishLightingApiClient
from custom_components.jellyfish_lighting.const import DOMAIN
from custom_components.jellyfish_lighting.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import ADDRESS, HOSTNAME
from .test_init import fake_get_data


async def test_diagnostics_describe_the_controller_without_identifying_it(
    hass, config_entry
):
    with patch.object(JellyfishLightingApiClient, "async_get_data", fake_get_data):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)

    assert diagnostics["controller"]["firmware_version"] == "4.6.1"
    assert diagnostics["controller"]["zones"] == ["Front", "Back"]
    assert set(diagnostics["zone_states"]) == {"Front", "Back"}
    assert diagnostics["entry"]["domain"] == DOMAIN
    dumped = str(diagnostics)
    assert ADDRESS not in dumped
    assert HOSTNAME not in dumped
    assert "Test JellyFish" not in dumped
