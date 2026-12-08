"""Data update coordinator for RuneScape 3 Hiscores."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import CannotConnect, HiscoresData, PlayerNotFound, async_fetch_player
from .const import CONF_PLAYER, DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type HiscoresConfigEntry = ConfigEntry[HiscoresCoordinator]


class HiscoresCoordinator(DataUpdateCoordinator[HiscoresData]):
    """Fetch one player's hiscores once per interval for all entities."""

    config_entry: HiscoresConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HiscoresConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_PLAYER]}",
            update_interval=UPDATE_INTERVAL,
        )
        self.player: str = entry.data[CONF_PLAYER]
        self._session = async_get_clientsession(hass)

    async def _async_update_data(self) -> HiscoresData:
        try:
            return await async_fetch_player(self._session, self.player)
        except PlayerNotFound as err:
            raise UpdateFailed(
                f"Player '{self.player}' was not found on the RuneScape 3 hiscores"
            ) from err
        except CannotConnect as err:
            raise UpdateFailed(f"Error fetching hiscores: {err}") from err
