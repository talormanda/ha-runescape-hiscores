"""The RuneScape 3 Hiscores integration (unofficial)."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import HiscoresConfigEntry, HiscoresCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: HiscoresConfigEntry) -> bool:
    """Set up a player from a config entry."""
    coordinator = HiscoresCoordinator(hass, entry)
    entry.runtime_data = coordinator

    # Sensors are created as soon as the first data arrives (see sensor.py).
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Changing the update interval under "Configure" reloads the entry so the new
    # interval takes effect immediately.
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    # The first fetch runs in the background. With several players it may have to
    # wait its turn in the shared request queue, and setup must not block on that
    # (Home Assistant limits how long an integration's setup may take).
    entry.async_create_background_task(
        hass,
        coordinator.async_refresh(),
        name=f"{DOMAIN}_initial_refresh_{entry.entry_id}",
    )
    return True


async def _async_options_updated(hass: HomeAssistant, entry: HiscoresConfigEntry) -> None:
    """Reload the entry when its options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: HiscoresConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
