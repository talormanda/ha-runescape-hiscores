"""Config flow for RuneScape 3 Hiscores."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .api import CannotConnect, PlayerNotFound, async_fetch_player
from .const import (
    CONF_PLAYER,
    CONF_POLL_HOURS,
    DEFAULT_POLL_HOURS,
    DOMAIN,
    MAX_POLL_HOURS,
    MIN_POLL_HOURS,
)

# RuneScape display names: 1-12 characters, letters, digits, spaces, - and _
PLAYER_PATTERN = re.compile(r"^[A-Za-z0-9 _-]{1,12}$")


class HiscoresConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> HiscoresOptionsFlow:
        """Return the options flow (the "Configure" button)."""
        return HiscoresOptionsFlow()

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


class HiscoresOptionsFlow(OptionsFlow):
    """Let the user choose how often to poll the hiscores, in hours."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show or save the update interval."""
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_POLL_HOURS: int(user_input[CONF_POLL_HOURS])}
            )

        current = int(self.config_entry.options.get(CONF_POLL_HOURS, DEFAULT_POLL_HOURS))
        schema = vol.Schema(
            {
                vol.Required(CONF_POLL_HOURS, default=current): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_POLL_HOURS,
                        max=MAX_POLL_HOURS,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="h",
                    )
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
