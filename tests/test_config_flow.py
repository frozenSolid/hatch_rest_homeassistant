"""Tests for Hatch Rest config flow."""

from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bleak.backends.device import BLEDevice
from homeassistant import config_entries
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hatch_rest.config_flow import (
    format_unique_id,
    short_address,
)
from custom_components.hatch_rest.const import (
    BATTERY_SERVICE_UUID,
    DEVICE_INFORMATION_SERVICE_UUID,
    DOMAIN,
    MANUFACTURER_ID,
)


class TestHelperFunctions:
    """Tests for config flow helper functions."""

    def test_format_unique_id(self):
        """Test unique ID formatting."""
        assert format_unique_id("AA:BB:CC:DD:EE:FF") == "aabbccddeeff"
        assert format_unique_id("aa:bb:cc:dd:ee:ff") == "aabbccddeeff"

    def test_short_address(self):
        """Test short address formatting."""
        assert short_address("AA:BB:CC:DD:EE:FF") == "EEFF"
        assert short_address("AA-BB-CC-DD-EE-FF") == "EEFF"


class TestHatchBabyRestConfigFlow:
    """Tests for HatchBabyRestConfigFlow."""

    @pytest.fixture
    def mock_setup_entry(self) -> AsyncMock:
        """Mock async_setup_entry."""
        with patch(
            "custom_components.hatch_rest.async_setup_entry",
            return_value=True,
        ) as mock:
            yield mock

    @pytest.mark.asyncio
    async def test_bluetooth_discovery_step(
        self, hass: HomeAssistant, mock_service_info, mock_setup_entry
    ):
        """Test Bluetooth discovery initiates config flow."""
        mock_api = MagicMock()
        mock_api.name = "Hatch Rest"
        mock_api.refresh_data = AsyncMock()

        with patch(
            "custom_components.hatch_rest.config_flow.async_ble_device_from_address",
            return_value=MagicMock(),
        ):
            with patch(
                "custom_components.hatch_rest.config_flow.PyHatchBabyRestAsync",
                return_value=mock_api,
            ):
                result = await hass.config_entries.flow.async_init(
                    DOMAIN,
                    context={"source": config_entries.SOURCE_BLUETOOTH},
                    data=mock_service_info,
                )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "bluetooth_confirm"

    @pytest.mark.asyncio
    async def test_bluetooth_confirm_creates_entry(
        self, hass: HomeAssistant, mock_service_info, mock_setup_entry
    ):
        """Test Bluetooth confirmation creates config entry."""
        mock_api = MagicMock()
        mock_api.name = "Hatch Rest"
        mock_api.refresh_data = AsyncMock()

        with patch(
            "custom_components.hatch_rest.config_flow.async_ble_device_from_address",
            return_value=MagicMock(),
        ):
            with patch(
                "custom_components.hatch_rest.config_flow.PyHatchBabyRestAsync",
                return_value=mock_api,
            ):
                result = await hass.config_entries.flow.async_init(
                    DOMAIN,
                    context={"source": config_entries.SOURCE_BLUETOOTH},
                    data=mock_service_info,
                )

                result = await hass.config_entries.flow.async_configure(
                    result["flow_id"],
                    user_input={},
                )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["title"] == "Hatch Rest"
        assert result["data"][CONF_ADDRESS] == "AA:BB:CC:DD:EE:FF"

    @pytest.mark.asyncio
    async def test_bluetooth_discovery_no_ble_device(
        self, hass: HomeAssistant, mock_service_info
    ):
        """Test Bluetooth discovery aborts when BLE device not found."""
        with patch(
            "custom_components.hatch_rest.config_flow.async_ble_device_from_address",
            return_value=None,
        ):
            result = await hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": config_entries.SOURCE_BLUETOOTH},
                data=mock_service_info,
            )

        assert result["type"] == FlowResultType.ABORT
        assert result["reason"] == "unknown"

    @pytest.mark.asyncio
    async def test_bluetooth_discovery_connection_error(
        self, hass: HomeAssistant, mock_service_info
    ):
        """Test Bluetooth discovery aborts on connection error."""
        mock_api = MagicMock()
        mock_api.refresh_data = AsyncMock(side_effect=Exception("Connection failed"))

        with patch(
            "custom_components.hatch_rest.config_flow.async_ble_device_from_address",
            return_value=MagicMock(),
        ):
            with patch(
                "custom_components.hatch_rest.config_flow.PyHatchBabyRestAsync",
                return_value=mock_api,
            ):
                result = await hass.config_entries.flow.async_init(
                    DOMAIN,
                    context={"source": config_entries.SOURCE_BLUETOOTH},
                    data=mock_service_info,
                )

        assert result["type"] == FlowResultType.ABORT
        assert result["reason"] == "unknown"

    @pytest.mark.asyncio
    async def test_user_step_no_devices(self, hass: HomeAssistant):
        """Test user step aborts when no devices found."""
        with patch(
            "custom_components.hatch_rest.config_flow.async_discovered_service_info",
            return_value=[],
        ):
            result = await hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": config_entries.SOURCE_USER},
            )

        assert result["type"] == FlowResultType.ABORT
        assert result["reason"] == "no_devices_found"

    @pytest.mark.asyncio
    async def test_user_step_shows_discovered_devices(
        self, hass: HomeAssistant, mock_service_info
    ):
        """Test user step shows form with discovered devices."""
        mock_api = MagicMock()
        mock_api.name = "Hatch Rest"
        mock_api.refresh_data = AsyncMock()

        with patch(
            "custom_components.hatch_rest.config_flow.async_discovered_service_info",
            return_value=[mock_service_info],
        ):
            with patch(
                "custom_components.hatch_rest.config_flow.async_ble_device_from_address",
                return_value=MagicMock(),
            ):
                with patch(
                    "custom_components.hatch_rest.config_flow.PyHatchBabyRestAsync",
                    return_value=mock_api,
                ):
                    result = await hass.config_entries.flow.async_init(
                        DOMAIN,
                        context={"source": config_entries.SOURCE_USER},
                    )

        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "user"

    @pytest.mark.asyncio
    async def test_already_configured(self, hass: HomeAssistant, mock_service_info):
        """Test flow aborts if the device is already configured."""

        # Create a proper HA config entry
        existing_entry = MockConfigEntry(
            domain=DOMAIN,
            unique_id=format_unique_id(mock_service_info.address),
            data={
                "address": "AA:BB:CC:DD:EE:FF",
                "sensor_type": "switch",
            },
        )
        existing_entry.add_to_hass(hass)

        # Mock API + BLE
        mock_api = MagicMock()
        mock_api.name = "Hatch Rest"
        mock_api.refresh_data = AsyncMock()

        with (
            patch(
                "custom_components.hatch_rest.config_flow.async_ble_device_from_address",
                return_value=MagicMock(),
            ),
            patch(
                "custom_components.hatch_rest.config_flow.PyHatchBabyRestAsync",
                return_value=mock_api,
            ),
        ):
            result = await hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": config_entries.SOURCE_BLUETOOTH},
                data=mock_service_info,
            )

        assert result["type"] == FlowResultType.ABORT
        assert result["reason"] == "already_configured"

    @pytest.mark.asyncio
    async def test_user_step_filters_non_hatch_devices(
        self, hass: HomeAssistant, mock_service_info
    ):
        """Test user step filters out non-Hatch devices."""
        # Create a non-Hatch device (different manufacturer ID)
        non_hatch_info = MagicMock()
        non_hatch_info.address = "11:22:33:44:55:66"
        non_hatch_info.manufacturer_data = {9999: b"\x00"}  # Not Hatch

        with patch(
            "custom_components.hatch_rest.config_flow.async_discovered_service_info",
            return_value=[non_hatch_info],
        ):
            result = await hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": config_entries.SOURCE_USER},
            )

        assert result["type"] == FlowResultType.ABORT
        assert result["reason"] == "no_devices_found"


ADDRESS_H = "DB:00:00:00:00:01"
ADDRESS_W = "D5:00:00:00:00:02"


def _service_info(
    name: str, address: str, *, manufacturer_data: bool
) -> BluetoothServiceInfoBleak:
    """Create service info like a real Hatch Rest advertises."""
    return BluetoothServiceInfoBleak(
        name=name,
        address=address,
        rssi=-60,
        manufacturer_data={MANUFACTURER_ID: b"\x00"} if manufacturer_data else {},
        service_data={BATTERY_SERVICE_UUID: b"\x64"},
        service_uuids=[DEVICE_INFORMATION_SERVICE_UUID],
        source="local",
        device=MagicMock(spec=BLEDevice),
        advertisement=MagicMock(),
        connectable=True,
        time=0,
        tx_power=None,
    )


class TestUserStepMultipleDevices:
    """Tests for the user step with more than one Hatch Rest nearby."""

    @pytest.fixture
    def mock_api_class(self) -> Generator[MagicMock]:
        """Mock setup and Bluetooth, returning the mocked API class."""
        with (
            patch("custom_components.hatch_rest.async_setup_entry", return_value=True),
            patch(
                "custom_components.hatch_rest.config_flow.async_discovered_service_info",
                return_value=[
                    _service_info("H's Room", ADDRESS_H, manufacturer_data=True),
                    _service_info("W", ADDRESS_W, manufacturer_data=False),
                ],
            ),
            patch(
                "custom_components.hatch_rest.config_flow.async_ble_device_from_address",
                side_effect=lambda hass, address, connectable: MagicMock(
                    address=address
                ),
            ),
            patch(
                "custom_components.hatch_rest.config_flow.PyHatchBabyRestAsync",
            ) as mock_class,
        ):
            mock_class.return_value.refresh_data = AsyncMock()
            mock_class.return_value.power = True
            yield mock_class

    async def test_lists_each_device_without_connecting(
        self, hass: HomeAssistant, mock_api_class: MagicMock
    ):
        """Test every device is listed under its own name, before connecting."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        assert result["type"] == FlowResultType.FORM
        assert result["data_schema"].schema[CONF_ADDRESS].container == {
            ADDRESS_H: f"H's Room ({ADDRESS_H})",
            ADDRESS_W: f"W ({ADDRESS_W})",
        }
        mock_api_class.assert_not_called()

    async def test_connects_only_to_chosen_device(
        self, hass: HomeAssistant, mock_api_class: MagicMock
    ):
        """Test only the chosen device is connected to and added."""
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input={CONF_ADDRESS: ADDRESS_W}
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["title"] == "W"
        assert result["data"][CONF_ADDRESS] == ADDRESS_W
        assert result["result"].unique_id == format_unique_id(ADDRESS_W)
        mock_api_class.assert_called_once()
        assert mock_api_class.call_args.args[0].address == ADDRESS_W

    async def test_unreadable_device_can_be_retried(
        self, hass: HomeAssistant, mock_api_class: MagicMock
    ):
        """Test a device that can't be read shows an error, then can be retried."""
        mock_api_class.return_value.power = None
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input={CONF_ADDRESS: ADDRESS_H}
        )

        assert result["type"] == FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}

        mock_api_class.return_value.power = True
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input={CONF_ADDRESS: ADDRESS_H}
        )

        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["title"] == "H's Room"

    async def test_configured_device_not_listed(
        self, hass: HomeAssistant, mock_api_class: MagicMock
    ):
        """Test a device that is already set up is left out of the list."""
        MockConfigEntry(
            domain=DOMAIN,
            unique_id=format_unique_id(ADDRESS_H),
            data={CONF_ADDRESS: ADDRESS_H},
        ).add_to_hass(hass)

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        assert list(result["data_schema"].schema[CONF_ADDRESS].container) == [ADDRESS_W]
