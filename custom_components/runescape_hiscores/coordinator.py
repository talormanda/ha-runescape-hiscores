"""Data update coordinator for RuneScape 3 Hiscores."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import CannotConnect, HiscoresData, PlayerNotFound, async_fetch_player
from .const import (
    CONF_PLAYER,
    CONF_POLL_HOURS,
    DEFAULT_POLL_HOURS,
    DOMAIN,
    REQUEST_GAP_SECONDS,
    RETRY_INTERVAL,
)
from .gate import RequestGate

_LOGGER = logging.getLogger(__name__)

type HiscoresConfigEntry = ConfigEntry[HiscoresCoordinator]


def _get_gate(hass: HomeAssistant) -> RequestGate:
    """Return the one queue shared by every tracked player."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    return domain_data.setdefault("request_gate", RequestGate(REQUEST_GAP_SECONDS))


class HiscoresCoordinator(DataUpdateCoordinator[HiscoresData]):
    """Fetch one player's hiscores once per interval for all entities."""

    config_entry: HiscoresConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HiscoresConfigEntry) -> None:
        """Initialize the coordinator."""
        poll_hours = int(entry.options.get(CONF_POLL_HOURS, DEFAULT_POLL_HOURS))
        self._poll_interval = timedelta(hours=poll_hours)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_PLAYER]}",
            update_interval=self._poll_interval,
        )
        self.player: str = entry.data[CONF_PLAYER]
        self._session = async_get_clientsession(hass)

    async def _async_update_data(self) -> HiscoresData:
        gate = _get_gate(self.hass)
        try:
            # Wait our turn: other players' requests are spaced out behind this queue.
            async with gate:
                data = await async_fetch_player(self._session, self.player)
        except PlayerNotFound as err:
            self._retry_sooner()
            raise UpdateFailed(
                f"Player '{self.player}' was not found on the RuneScape 3 hiscores"
            ) from err
        except CannotConnect as err:
            self._retry_sooner()
            raise UpdateFailed(f"Error fetching hiscores: {err}") from err

        self.update_interval = self._poll_interval
        return data

    def _retry_sooner(self) -> None:
        """After a failure, try again soon (but never later than the normal interval)."""
        self.update_interval = min(self._poll_interval, RETRY_INTERVAL)
