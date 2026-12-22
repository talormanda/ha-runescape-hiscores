"""Constants for the RuneScape 3 Hiscores integration."""

from datetime import timedelta

DOMAIN = "runescape_hiscores"

CONF_PLAYER = "player"

# Official Jagex "Index Lite" JSON endpoint for the main RuneScape 3 hiscores.
API_URL = "https://secure.runescape.com/m=hiscore/index_lite.json"
USER_AGENT = (
    "Home Assistant RuneScape hiscores integration "
    "(github.com/talormanda/ha-runescape-hiscores)"
)
REQUEST_TIMEOUT = 30

# Update interval, in whole hours, set per player under "Configure" on the integration.
# Hiscores only change when the player plays, and Jagex asks API users to be considerate,
# so the minimum is 1 hour. The maximum is one year (raise MAX_POLL_HOURS if you want).
CONF_POLL_HOURS = "poll_hours"
DEFAULT_POLL_HOURS = 1
MIN_POLL_HOURS = 1
MAX_POLL_HOURS = 8760

# Fetch with the system `curl` binary when it exists (falls back to aiohttp when it
# does not). On some Home Assistant installs the built-in HTTP clients get the Jagex
# website back instead of JSON on every request after the first, while curl does not.
PREFER_CURL = True

# All players share ONE queue: requests to Jagex are sent one at a time with at least this
# many seconds between them (measured from the end of one request to the start of the next).
REQUEST_GAP_SECONDS = 60

# After a failed fetch, retry sooner than the normal interval (never later than it).
RETRY_INTERVAL = timedelta(minutes=10)

# Jagex's API uses internal skill names that differ from what players see in game.
# Only the displayed name changes; entity unique IDs keep using the API name, so
# existing entities are updated in place instead of duplicated.
SKILL_DISPLAY_NAMES = {
    "Hitpoints": "Constitution",
    "Runecraft": "Runecrafting",
}
