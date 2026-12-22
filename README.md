# RuneScape 3 Hiscores for Home Assistant

An **unofficial** Home Assistant integration that tracks a player's skills and
activities from the public RuneScape 3 hiscores, using Jagex's official
`index_lite.json` API.

> Not affiliated with or endorsed by Jagex Ltd. RuneScape is a trademark of
> Jagex Ltd. This project only reads the publicly documented hiscores API.

## Features

- Set up from the UI: type a player name, pick an update interval, done. No YAML.
- One request per player feeds every sensor, once an hour by default (adjustable).
- Multiple players supported (add the integration once per player).
- Skill **XP** and **Level** sensors enabled by default.
- Skill **Rank**, and all **activity** score/rank sensors, available but
  disabled by default (enable the ones you want under the device).
- New skills or activities Jagex adds later appear automatically.
- Players or fields with no data (Jagex reports `-1`) show as *unknown*
  instead of a misleading number.

<!-- ha-marketplace:exclude-start -->
## Install

This integration is **not in the Marketplace catalog yet**, so you add it from its
repository link as a custom repository. You need Home Assistant 2026.11 or newer, and the
Marketplace needs a GitHub connection for custom repositories.

1. Go to **Settings -> Marketplace**.
2. Choose **Add from link** and enter
   `https://github.com/talormanda/ha-runescape-hiscores`.
3. Open **RuneScape 3 Hiscores** in the Marketplace and press **Download**.

Shortcut: this badge opens the repository in the Marketplace of your own Home Assistant
and offers to add it as a custom repository.

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=talormanda&repository=ha-runescape-hiscores&category=integration)

The first install needs no restart. Later updates ask for one, with a restart button
under **Settings -> Repairs**.

On Home Assistant before 2026.11 there is no Marketplace: add the repository as a custom
repository in HACS instead (category **Integration**).

### Manual

Copy `custom_components/runescape_hiscores` into your Home Assistant
`config/custom_components/` folder and restart.
<!-- ha-marketplace:exclude-end -->

## Set up

After the download:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=runescape_hiscores)

Or go to **Settings -> Devices & services -> Add integration -> RuneScape 3 Hiscores**,
then enter the player's display name (1-12 characters). A second screen asks how often
to update, in hours (default 1); you can change it later with **Configure**.

Each player becomes a device named `RuneScape - <name>`, with entities like
`sensor.runescape_<name>_attack_xp` and `sensor.runescape_<name>_attack_level`.

## Notes

- Polling defaults to once per hour and is adjustable: **Settings -> Devices & services ->
  RuneScape 3 Hiscores -> Configure** lets you set the interval in whole hours (1 to 8760).
  The hiscores only update when the player plays, and a longer interval keeps load on
  Jagex's servers low. You can still force a refresh at any time with the
  `homeassistant.update_entity` action.
- With several players, all requests share one queue and are sent at least 60 seconds
  apart (`REQUEST_GAP_SECONDS` in `const.py`). After a restart each player's sensors fill
  in one by one, a minute apart, instead of all hitting Jagex at the same instant.
- When the `curl` program is available on the Home Assistant host/container, the
  integration uses it to fetch the hiscores; otherwise it uses Home Assistant's
  built-in HTTP client. Some installs get Jagex's website back instead of JSON from
  the built-in clients, while curl works. Set `PREFER_CURL = False` in `const.py`
  to always use the built-in client.
- Only the main RuneScape 3 hiscores are supported (not Old School, and not
  Ironman/Hardcore instances).
- If Home Assistant resolves `secure.runescape.com` to the wrong place (for
  example a bad DNS cache), the integration reports a connection error rather
  than bad data.

## Development

CI runs [hassfest](https://github.com/home-assistant/actions) and the
[HACS validation action](https://github.com/hacs/action) on every push. These are the
checks the Marketplace catalog requires; the integration can be submitted to the catalog
once it has a full GitHub release and both checks pass.
