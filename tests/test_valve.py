"""Tests for the DeltaFaucetValve entity."""
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest
from aioresponses import aioresponses
from homeassistant.exceptions import HomeAssistantError

from custom_components.delta_voiceiq.api import AuthExpired, CannotConnect, DeltaVoiceIQClient
from custom_components.delta_voiceiq.const import CONF_DEVICE_NAME, CONF_MAC_ADDRESS
from custom_components.delta_voiceiq.valve import DeltaFaucetValve


def _make_entry(client):
    entry = MagicMock()
    entry.data = {CONF_MAC_ADDRESS: "AABBCCDDEEFF", CONF_DEVICE_NAME: "Kitchen Faucet"}
    entry.runtime_data.client = client
    entry.async_start_reauth = MagicMock()
    return entry


@pytest.mark.asyncio
async def test_open_valve_calls_toggle_water_and_updates_state():
    client = AsyncMock()
    entry = _make_entry(client)
    valve = DeltaFaucetValve(entry)
    valve.hass = MagicMock()
    valve.async_write_ha_state = MagicMock()

    await valve.async_open_valve()

    client.toggle_water.assert_awaited_once_with("AABBCCDDEEFF", on=True)
    assert valve.is_closed is False


@pytest.mark.asyncio
async def test_close_valve_calls_toggle_water_and_updates_state():
    client = AsyncMock()
    entry = _make_entry(client)
    valve = DeltaFaucetValve(entry)
    valve.hass = MagicMock()
    valve.async_write_ha_state = MagicMock()

    await valve.async_close_valve()

    client.toggle_water.assert_awaited_once_with("AABBCCDDEEFF", on=False)
    assert valve.is_closed is True


@pytest.mark.asyncio
async def test_auth_expired_starts_reauth_and_raises():
    client = AsyncMock()
    client.toggle_water.side_effect = AuthExpired("nope")
    entry = _make_entry(client)
    valve = DeltaFaucetValve(entry)
    valve.hass = MagicMock()

    with pytest.raises(HomeAssistantError):
        await valve.async_open_valve()

    entry.async_start_reauth.assert_called_once_with(valve.hass)


@pytest.mark.asyncio
async def test_cannot_connect_raises_home_assistant_error():
    client = AsyncMock()
    client.toggle_water.side_effect = CannotConnect("down")
    entry = _make_entry(client)
    valve = DeltaFaucetValve(entry)
    valve.hass = MagicMock()

    with pytest.raises(HomeAssistantError):
        await valve.async_close_valve()


@pytest.mark.asyncio
async def test_async_dispense_converts_unit_and_calls_dispense():
    client = AsyncMock()
    entry = _make_entry(client)
    valve = DeltaFaucetValve(entry)
    valve.hass = MagicMock()
    valve.async_write_ha_state = MagicMock()

    await valve.async_dispense(amount=1, unit="l")

    client.dispense.assert_awaited_once_with("AABBCCDDEEFF", 1000.0)


@pytest.mark.asyncio
async def test_async_dispense_defaults_to_ml():
    client = AsyncMock()
    entry = _make_entry(client)
    valve = DeltaFaucetValve(entry)
    valve.hass = MagicMock()

    await valve.async_dispense(amount=355)

    client.dispense.assert_awaited_once_with("AABBCCDDEEFF", 355.0)


@pytest.mark.asyncio
async def test_async_dispense_auth_expired_starts_reauth():
    client = AsyncMock()
    client.dispense.side_effect = AuthExpired("nope")
    entry = _make_entry(client)
    valve = DeltaFaucetValve(entry)
    valve.hass = MagicMock()

    with pytest.raises(HomeAssistantError):
        await valve.async_dispense(amount=355)

    entry.async_start_reauth.assert_called_once_with(valve.hass)



@pytest.mark.asyncio
async def test_async_dispense_rejected_by_delta_raises_home_assistant_error():
    with aioresponses() as mocked:
        mocked.post(
            "https://device.deltafaucet.com/api/device/v2/Dispense?macAddress=AABBCCDDEEFF&milliliters=237",
            status=200,
            payload={"retCode": 3, "retMessage": "Device offline"},
        )
        async with aiohttp.ClientSession() as session:
            client = DeltaVoiceIQClient(session, access_token="tok")
            entry = _make_entry(client)
            valve = DeltaFaucetValve(entry)
            valve.hass = MagicMock()

            with pytest.raises(HomeAssistantError, match="Device offline"):
                await valve.async_dispense(amount=237)

    entry.async_start_reauth.assert_not_called()

@pytest.mark.asyncio
async def test_async_hand_wash_calls_client():
    client = AsyncMock()
    entry = _make_entry(client)
    valve = DeltaFaucetValve(entry)
    valve.hass = MagicMock()

    await valve.async_hand_wash()

    client.hand_wash.assert_awaited_once()
