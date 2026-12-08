"""Config flow for RuneScape 3 Hiscores."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CannotConnect, PlayerNotFound, async_fetch_player
from .const import CONF_PLAYER, DOMAIN

# RuneScape display names: 1-12 characters, letters, digits, spaces, - and _
PLAYER_PATTERN = re.compile(r"^[A-Za-z0-9 _-]{1,12}$")


class HiscoresConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the player name and check it exists."""
        errors: dict[str, str] = {}

        if user_input is not None:
            player = user_input[CONF_PLAYER].strip()

            if not PLAYER_PATTERN.match(player):
                errors[CONF_PLAYER] = "invalid_player"
            else:
                await self.async_set_unique_id(player.lower())
                self._abort_if_unique_id_configured()

                try:
                    await async_fetch_player(async_get_clientsession(self.hass), player)
                except PlayerNotFound:
                    errors[CONF_PLAYER] = "player_not_found"
                except CannotConnect:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title=player, data={CONF_PLAYER: player}
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_PLAYER): str}),
            errors=errors,
        )
