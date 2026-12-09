"""Client for the RuneScape 3 Hiscores "Index Lite" JSON API."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import aiohttp

from .const import API_URL, REQUEST_TIMEOUT, USER_AGENT

type HiscoresData = dict[str, dict[str, dict[str, Any]]]


class HiscoresError(Exception):
    """Base error for the hiscores client."""


class CannotConnect(HiscoresError):
    """The API could not be reached or returned something unexpected."""


class PlayerNotFound(HiscoresError):
    """The API reports that the player does not exist (HTTP 404)."""


def parse_hiscores(raw: Any) -> HiscoresData:
    """Turn the raw API JSON into {"skills": {name: {...}}, "activities": {...}}.

    Skills and activities are keyed by *name*. Jagex warns that activity ids
    move around when new activities are added, so names are the stable key.
    """
    if not isinstance(raw, dict) or not isinstance(raw.get("skills"), list):
        raise CannotConnect("Unexpected response format from the hiscores API")

    skills: dict[str, dict[str, Any]] = {}
    for item in raw["skills"]:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            skills[item["name"]] = {
                "id": item.get("id"),
                "rank": item.get("rank"),
                "level": item.get("level"),
                "xp": item.get("xp"),
            }

    activities: dict[str, dict[str, Any]] = {}
    for item in raw.get("activities") or []:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            activities[item["name"]] = {
                "id": item.get("id"),
                "rank": item.get("rank"),
                "score": item.get("score"),
            }

    if not skills:
        raise CannotConnect("The hiscores API returned no skills")

    return {"skills": skills, "activities": activities}


async def async_fetch_player(
    session: aiohttp.ClientSession, player: str
) -> HiscoresData:
    """Fetch and parse the hiscores for one player."""
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with session.get(
                API_URL,
                params={"player": player},
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            ) as response:
                if response.status == 404:
                    raise PlayerNotFound(player)
                response.raise_for_status()
                status = response.status
                content_type = response.headers.get("content-type")
                text = await response.text()
        try:
            raw = json.loads(text)
        except ValueError as err:
            # Include the start of the body so a log line shows exactly what
            # came back (e.g. an HTML page instead of JSON).
            raise CannotConnect(
                f"Response was not JSON (status {status}, "
                f"content-type {content_type}, starts with: {text[:100]!r})"
            ) from err
    except PlayerNotFound:
        raise
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise CannotConnect(str(err)) from err

    return parse_hiscores(raw)
