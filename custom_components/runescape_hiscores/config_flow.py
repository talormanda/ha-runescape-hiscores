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


def _poll_hours_schema(default: int) -> vol.Schema:
    """Schema for the update-interval field (used by setup and by Configure)."""
    return vol.Schema(
        {
            vol.Required(CONF_POLL_HOURS, default=default): NumberSelector(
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


class HiscoresConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow: player name, then update interval."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._player: str | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> HiscoresOptionsFlow:
        """Return the options flow (the "Configure" button)."""
        return HiscoresOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Step 1: ask for the player name and check it exists."""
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
                    self._player = player
                    return await self.async_step_interval()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_PLAYER): str}),
            errors=errors,
        )

    async def async_step_interval(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Step 2: choose how often to update (in hours)."""
        assert self._player is not None

        if user_input is not None:
            return self.async_create_entry(
                title=self._player,
                data={CONF_PLAYER: self._player},
                options={CONF_POLL_HOURS: int(user_input[CONF_POLL_HOURS])},
            )

        return self.async_show_form(
            step_id="interval",
            data_schema=_poll_hours_schema(DEFAULT_POLL_HOURS),
            description_placeholders={"player": self._player},
        )


class HiscoresOptionsFlow(OptionsFlow):
    """Let the user change how often to poll the hiscores, in hours."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show or save the update interval."""
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_POLL_HOURS: int(user_input[CONF_POLL_HOURS])}
            )

        current = int(self.config_entry.options.get(CONF_POLL_HOURS, DEFAULT_POLL_HOURS))
        return self.async_show_form(
            step_id="init", data_schema=_poll_hours_schema(current)
        )
