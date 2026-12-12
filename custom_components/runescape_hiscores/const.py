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

# Hiscores only change when the player plays, and Jagex asks API users to be
# considerate, so poll gently.
UPDATE_INTERVAL = timedelta(hours=1)

# Fetch with the system `curl` binary when it exists (falls back to aiohttp when it
# does not). On some Home Assistant installs the built-in HTTP clients get the Jagex
# website back instead of JSON on every request after the first, while curl does not.
PREFER_CURL = True
