"""Tests for Hatch Rest integration setup."""

from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hatch_rest import (
    PLATFORMS,
    async_setup_entry,
    async_unload_entry,
    options_update_listener,
)
from custom_components.hatch_rest.const import PyHatchBabyRestSound


class TestAsyncSetupEntry:
    """Tests for async_setup_entry."""

    @pytest.fixture
    def mock_entry(self) -> MagicMock:
        """Create mock config entry."""
        entry = MagicMock(spec=ConfigEntry)
        entry.entry_id = "test_entry"
        entry.unique_id = "aabbccddeeff"
        entry.data = {CONF_ADDRESS: "AA:BB:CC:DD:EE:FF"}
        entry.runtime_data = None
        entry.state = ConfigEntryState.SETUP_IN_PROGRESS
        return entry

    @pytest.mark.asyncio
    async def test_setup_entry_success(
        self, hass: HomeAssistant, mock_entry: MagicMock
    ):
        """Test successful setup entry."""
        mock_ble_device = MagicMock()
        mock_ble_device.address = "AA:BB:CC:DD:EE:FF"
        mock_ble_device.name = "Hatch Rest"

        mock_api = MagicMock()
        mock_api.device = mock_ble_device
        mock_api.address = mock_ble_device.address
        mock_api.name = "Hatch Rest"
        mock_api.brightness = 100
        mock_api.color = (255, 255, 255)
        mock_api.power = True
        mock_api.sound = PyHatchBabyRestSound.none
        mock_api.volume = 50
        mock_api.refresh_data = AsyncMock()

        with patch(
            "custom_components.hatch_rest.bluetooth.async_ble_device_from_address",
            return_value=mock_ble_device,
        ):
            with patch(
                "custom_components.hatch_rest.PyHatchBabyRestAsync",
                return_value=mock_api,
            ):
                with patch(
                    "homeassistant.config_entries.ConfigEntries.async_forward_entry_setups",
                    new_callable=AsyncMock,
                ) as mock_forward:
                    result = await async_setup_entry(hass, mock_entry)

        assert result is True
        assert mock_entry.runtime_data is not None
        mock_forward.assert_called_once()

    @pytest.mark.asyncio
    async def test_setup_entry_device_not_found(
        self, hass: HomeAssistant, mock_entry: MagicMock
    ):
        """Test setup entry fails when device not found."""
        with patch(
            "custom_components.hatch_rest.bluetooth.async_ble_device_from_address",
            return_value=None,
        ):
            with pytest.raises(ConfigEntryNotReady, match="Could not find"):
                await async_setup_entry(hass, mock_entry)

    @pytest.mark.asyncio
    async def test_setup_entry_refresh_fails(
        self, hass: HomeAssistant, mock_entry: MagicMock
    ):
        """Test setup entry fails when initial refresh fails."""
        mock_ble_device = MagicMock()
        mock_ble_device.address = "AA:BB:CC:DD:EE:FF"
        mock_ble_device.name = "Hatch Rest"

        mock_api = MagicMock()
        mock_api.device = mock_ble_device
        mock_api.address = mock_ble_device.address
        mock_api.name = "Hatch Rest"
        mock_api.brightness = None
        mock_api.color = None
        mock_api.power = None
        mock_api.sound = None
        mock_api.volume = None
        mock_api.refresh_data = AsyncMock(side_effect=Exception("Connection failed"))

        with patch(
            "custom_components.hatch_rest.bluetooth.async_ble_device_from_address",
            return_value=mock_ble_device,
        ):
            with patch(
                "custom_components.hatch_rest.PyHatchBabyRestAsync",
                return_value=mock_api,
            ):
                with pytest.raises(ConfigEntryNotReady):
                    await async_setup_entry(hass, mock_entry)


class TestAsyncUnloadEntry:
    """Tests for async_unload_entry."""

    @pytest.mark.asyncio
    async def test_unload_entry(self, hass: HomeAssistant):
        """Test unloading entry."""
        mock_entry = MagicMock(spec=ConfigEntry)
        mock_entry.entry_id = "test_entry"

        with patch(
            "homeassistant.config_entries.ConfigEntries.async_unload_platforms",
            new_callable=AsyncMock,
            return_value=True,
        ) as mock_unload:
            result = await async_unload_entry(hass, mock_entry)

        assert result is True
        mock_unload.assert_called_once_with(mock_entry, PLATFORMS)


class TestOptionsUpdateListener:
    """Tests for options_update_listener."""

    @pytest.mark.asyncio
    async def test_options_update_reloads_entry(self, hass: HomeAssistant):
        """Test options update triggers reload."""
        mock_entry = MagicMock(spec=ConfigEntry)
        mock_entry.entry_id = "test_entry"

        with patch(
            "homeassistant.config_entries.ConfigEntries.async_reload",
            new_callable=AsyncMock,
        ) as mock_reload:
            await options_update_listener(hass, mock_entry)

        mock_reload.assert_called_once_with("test_entry")


class TestSetupThroughHomeAssistant:
    """Tests that set the entry up the way Home Assistant does."""

    @pytest.fixture
    def mock_api(self, hass: HomeAssistant) -> Generator[MagicMock]:
        """Mock Bluetooth, returning the mocked API."""
        for component in ("bluetooth", "bluetooth_adapters"):
            hass.config.components.add(component)
        api = MagicMock()
        api.address = "AA:BB:CC:DD:EE:FF"
        api.name = "Hatch Rest"
        api.brightness = 100
        api.color = (255, 255, 255)
        api.power = True
        api.sound = PyHatchBabyRestSound.none
        api.volume = 50
        api.refresh_data = AsyncMock()
        with (
            patch(
                "custom_components.hatch_rest.bluetooth.async_ble_device_from_address",
                return_value=MagicMock(),
            ),
            patch(
                "custom_components.hatch_rest.PyHatchBabyRestAsync", return_value=api
            ),
            patch("custom_components.hatch_rest.PLATFORMS", [Platform.SWITCH]),
        ):
            yield api

    async def test_loads(
        self,
        hass: HomeAssistant,
        mock_api: MagicMock,
        mock_config_entry: MockConfigEntry,
    ):
        """Test the entry loads and its state is available."""
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        assert mock_config_entry.state is ConfigEntryState.LOADED
        assert mock_config_entry.runtime_data.config_entry is mock_config_entry
        assert [state.state for state in hass.states.async_all("switch")] == ["on"]

        assert await hass.config_entries.async_unload(mock_config_entry.entry_id)

    async def test_retries_when_nothing_received(
        self,
        hass: HomeAssistant,
        mock_api: MagicMock,
        mock_config_entry: MockConfigEntry,
    ):
        """Test setup is retried when the device can't be read."""
        mock_api.power = None
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY

        assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
