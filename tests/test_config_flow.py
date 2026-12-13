"""Tests for the config flow."""

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.jellyfish_lighting.api import JellyfishLightingApiClient
from custom_components.jellyfish_lighting.const import (
    CONF_ADDRESS,
    CONF_HOSTNAME,
    CONF_NAME,
    CONF_VERSION,
    DOMAIN,
)

from .conftest import ADDRESS, FIREWORKS, HOSTNAME, push, run_pattern_message

NEW_ADDRESS = "192.0.2.99"


async def fake_controller_info(self):
    self.name = "Test JellyFish"
    self.hostname = HOSTNAME
    self.version = "4.6.1"


async def start_flow(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    return result


async def test_user_flow_creates_entry(hass):
    result = await start_flow(hass)
    with (
        patch.object(JellyfishLightingApiClient, "async_connect", AsyncMock()),
        patch.object(
            JellyfishLightingApiClient,
            "async_get_controller_info",
            fake_controller_info,
        ),
        patch.object(JellyfishLightingApiClient, "async_disconnect", AsyncMock()),
        patch(
            "custom_components.jellyfish_lighting.async_setup_entry",
            return_value=True,
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_ADDRESS: ADDRESS}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_ADDRESS: ADDRESS,
        CONF_NAME: "Test JellyFish",
        CONF_HOSTNAME: HOSTNAME,
        CONF_VERSION: "4.6.1",
    }
    assert result["result"].unique_id == HOSTNAME


async def test_user_flow_cannot_connect(hass):
    result = await start_flow(hass)
    with patch.object(
        JellyfishLightingApiClient,
        "async_connect",
        AsyncMock(side_effect=HomeAssistantError("unreachable")),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_ADDRESS: ADDRESS}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_creates_entry_when_disconnect_fails(hass):
    result = await start_flow(hass)
    with (
        patch.object(JellyfishLightingApiClient, "async_connect", AsyncMock()),
        patch.object(
            JellyfishLightingApiClient,
            "async_get_controller_info",
            fake_controller_info,
        ),
        patch.object(
            JellyfishLightingApiClient,
            "async_disconnect",
            AsyncMock(side_effect=HomeAssistantError("timed out")),
        ),
        patch(
            "custom_components.jellyfish_lighting.async_setup_entry",
            return_value=True,
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_ADDRESS: ADDRESS}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_client_without_entry_handles_pushes(hass):
    """The config flow's client has no entry, but the controller still pushes
    zone states and app patterns while it's connected."""
    api = JellyfishLightingApiClient(ADDRESS, None, hass)
    await api.async_load_captured_patterns()

    pattern = "Halloween/Candy Corn Fireworks"
    await push(hass, api, run_pattern_message(pattern, FIREWORKS))

    assert pattern in api.patterns
    assert api.states["Front"].is_on


def controller_found():
    """Patches the client so the flow reaches a controller reporting HOSTNAME."""
    return (
        patch.object(JellyfishLightingApiClient, "async_connect", AsyncMock()),
        patch.object(
            JellyfishLightingApiClient,
            "async_get_controller_info",
            fake_controller_info,
        ),
        patch.object(JellyfishLightingApiClient, "async_disconnect", AsyncMock()),
        patch(
            "custom_components.jellyfish_lighting.async_setup_entry",
            return_value=True,
        ),
        patch(
            "custom_components.jellyfish_lighting.async_unload_entry",
            return_value=True,
        ),
    )


async def submit(hass, result, address):
    connect, info, disconnect, setup, unload = controller_found()
    with connect, info, disconnect, setup, unload:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_ADDRESS: address}
        )
        await hass.async_block_till_done()
    return result


async def test_user_flow_aborts_for_a_controller_already_set_up(hass, config_entry):
    hass.config_entries.async_update_entry(config_entry, unique_id=HOSTNAME)

    result = await submit(hass, await start_flow(hass), ADDRESS)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_user_flow_updates_the_address_of_a_known_controller(hass, config_entry):
    hass.config_entries.async_update_entry(config_entry, unique_id=HOSTNAME)

    result = await submit(hass, await start_flow(hass), NEW_ADDRESS)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert config_entry.data[CONF_ADDRESS] == NEW_ADDRESS


async def test_user_flow_aborts_for_an_entry_without_unique_id(hass, config_entry):
    """Entries created before 1.3.13 are matched by their saved hostname."""
    assert config_entry.unique_id is None

    result = await submit(hass, await start_flow(hass), NEW_ADDRESS)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_reconfigure_changes_the_address(hass, config_entry):
    result = await config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    result = await submit(hass, result, NEW_ADDRESS)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.data[CONF_ADDRESS] == NEW_ADDRESS
    assert config_entry.data[CONF_VERSION] == "4.6.1"
    assert config_entry.unique_id == HOSTNAME


async def test_reconfigure_cannot_connect(hass, config_entry):
    result = await config_entry.start_reconfigure_flow(hass)
    with patch.object(
        JellyfishLightingApiClient,
        "async_connect",
        AsyncMock(side_effect=HomeAssistantError("unreachable")),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_ADDRESS: NEW_ADDRESS}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert config_entry.data[CONF_ADDRESS] == ADDRESS


async def test_reconfigure_rejects_another_entrys_controller(hass, config_entry):
    other = MockConfigEntry(
        domain=DOMAIN,
        unique_id="JellyFish-OTHER.local",
        data={CONF_ADDRESS: NEW_ADDRESS, CONF_HOSTNAME: "JellyFish-OTHER.local"},
    )
    other.add_to_hass(hass)

    # The controller at ADDRESS reports HOSTNAME, which config_entry is set up for
    result = await submit(hass, await other.start_reconfigure_flow(hass), ADDRESS)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert other.data[CONF_ADDRESS] == NEW_ADDRESS
