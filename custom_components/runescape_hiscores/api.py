"""Client for the RuneScape 3 Hiscores "Index Lite" JSON API."""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
from typing import Any
from urllib.parse import quote

import aiohttp

from .const import API_URL, PREFER_CURL, REQUEST_TIMEOUT, USER_AGENT

_LOGGER = logging.getLogger(__name__)

# Resolved once at import time (imports run outside the event loop).
_CURL_PATH: str | None = shutil.which("curl") if PREFER_CURL else None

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


async def _fetch_with_curl(curl_path: str, player: str) -> tuple[int, str]:
    """Run curl as a fresh process and return (http_status, body).

    Arguments are passed as a list (no shell), and the player name is URL-quoted.
    """
    url = f"{API_URL}?player={quote(player, safe='')}"
    proc = await asyncio.create_subprocess_exec(
        curl_path,
        "-s",
        "-S",
        "-m",
        str(REQUEST_TIMEOUT),
        "-A",
        USER_AGENT,
        "-H",
        "Accept: application/json",
        "-w",
        "\n%{http_code}",
        url,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=REQUEST_TIMEOUT + 10
        )
    except TimeoutError as err:
        proc.kill()
        await proc.wait()
        raise CannotConnect("curl timed out") from err

    if proc.returncode != 0:
        detail = stderr.decode("utf-8", errors="replace").strip()[:200]
        raise CannotConnect(f"curl failed (exit {proc.returncode}): {detail}")

    body, _, status = stdout.decode("utf-8", errors="replace").rpartition("\n")
    try:
        return int(status), body
    except ValueError as err:
        raise CannotConnect(f"curl returned an unreadable status: {status!r}") from err


async def _fetch_with_aiohttp(
    session: aiohttp.ClientSession, player: str
) -> tuple[int, str]:
    """Fetch through Home Assistant's shared aiohttp session."""
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with session.get(
                API_URL,
                params={"player": player},
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            ) as response:
                return response.status, await response.text()
    except (aiohttp.ClientError, TimeoutError) as err:
        raise CannotConnect(str(err)) from err


async def async_fetch_player(
    session: aiohttp.ClientSession, player: str
) -> HiscoresData:
    """Fetch and parse the hiscores for one player."""
    method = "aiohttp"
    status: int
    text: str

    if _CURL_PATH:
        try:
            status, text = await _fetch_with_curl(_CURL_PATH, player)
            method = "curl"
        except (FileNotFoundError, PermissionError):
            _LOGGER.debug("curl was not usable; falling back to aiohttp")
            status, text = await _fetch_with_aiohttp(session, player)
    else:
        status, text = await _fetch_with_aiohttp(session, player)

    if status == 404:
        raise PlayerNotFound(player)
    if not 200 <= status < 300:
        raise CannotConnect(f"HTTP {status} via {method}")

    try:
        raw = json.loads(text)
    except ValueError as err:
        # Include the start of the body so a log line shows exactly what came
        # back (e.g. an HTML page instead of JSON).
        raise CannotConnect(
            f"Response was not JSON (via {method}, status {status}, "
            f"starts with: {text[:100]!r})"
        ) from err

    return parse_hiscores(raw)
