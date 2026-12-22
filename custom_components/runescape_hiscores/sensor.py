"""Sensors for RuneScape 3 Hiscores."""

from __future__ import annotations

import re

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SKILL_DISPLAY_NAMES
from .coordinator import HiscoresConfigEntry, HiscoresCoordinator

# Which numeric fields become sensors for each group.
GROUP_FIELDS: dict[str, tuple[str, ...]] = {
    "skills": ("xp", "level", "rank"),
    "activities": ("score", "rank"),
}

FIELD_LABELS = {"xp": "XP", "level": "Level", "rank": "Rank", "score": "Score"}

# Everything else (ranks, activities) exists but is disabled by default so a
# fresh install is not buried in ~100 entities. Enable what you want in the UI.
ENABLED_BY_DEFAULT = {("skills", "xp"), ("skills", "level")}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HiscoresConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors, adding any new skills/activities Jagex introduces later."""
    coordinator = entry.runtime_data
    known: set[tuple[str, str, str]] = set()

    @callback
    def _async_add_new_entities() -> None:
        # The first fetch happens in the background, so there may be no data yet.
        if coordinator.data is None:
            return
        new: list[HiscoresSensor] = []
        for group, fields in GROUP_FIELDS.items():
            for key in coordinator.data.get(group, {}):
                for field in fields:
                    marker = (group, key, field)
                    if marker not in known:
                        known.add(marker)
                        new.append(HiscoresSensor(coordinator, group, key, field))
        if new:
            async_add_entities(new)

    _async_add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))


class HiscoresSensor(CoordinatorEntity[HiscoresCoordinator], SensorEntity):
    """One number from a player's hiscores (e.g. Attack XP)."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self,
        coordinator: HiscoresCoordinator,
        group: str,
        key: str,
        field: str,
    ) -> None:
        super().__init__(coordinator)
        self._group = group
        self._key = key
        self._field = field

        player = coordinator.player
        label = SKILL_DISPLAY_NAMES.get(key, key) if group == "skills" else key
        self._attr_name = f"{label} {FIELD_LABELS[field]}"
        self._attr_unique_id = f"{player.lower()}_{group}_{_slug(key)}_{field}"
        self._attr_entity_registry_enabled_default = (group, field) in ENABLED_BY_DEFAULT
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, player.lower())},
            name=f"RuneScape - {player}",
            manufacturer="Jagex (unofficial integration)",
            model="RuneScape 3 Hiscores",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> int | None:
        """Return the value, or None when Jagex has no data (-1)."""
        entry = self.coordinator.data.get(self._group, {}).get(self._key)
        if entry is None:
            return None
        value = entry.get(self._field)
        if not isinstance(value, int) or value < 0:
            return None
        return value
