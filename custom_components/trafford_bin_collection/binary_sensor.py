from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorDeviceClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TraffordBinCoordinator

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: TraffordBinCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    
    entities = [
        DisruptionNoticeBinarySensor(coordinator, entry),
        CollectionChangeBinarySensor(coordinator, entry),
    ]
    
    async_add_entities(entities)

class DisruptionNoticeBinarySensor(CoordinatorEntity[TraffordBinCoordinator], BinarySensorEntity):
    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_disruption_notice"
        self._attr_name = "Service Disruption"
        self._attr_device_class = BinarySensorDeviceClass.PROBLEM
        self._attr_icon = "mdi:alert-circle"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
        }

    @property
    def is_on(self) -> bool:
        """Return True if there is a disruption."""
        notice = self.coordinator.data.get("disruption_notice")
        return notice is not None and notice != ""

    @property
    def extra_state_attributes(self):
        """Return the full notice text as an attribute."""
        notice = self.coordinator.data.get("disruption_notice")
        return {
            "message": notice if notice else "No disruptions currently reported"
        }

class CollectionChangeBinarySensor(CoordinatorEntity[TraffordBinCoordinator], BinarySensorEntity):
    """On when the council calendar has a change near this week (e.g. Christmas)."""

    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_collection_change"
        self._attr_name = "Collection Change"
        self._attr_icon = "mdi:calendar-alert"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
        }

    @property
    def is_on(self) -> bool:
        """Return True if a schedule change is coming up or in effect."""
        return bool(self.coordinator.data.get("schedule_notices"))

    @property
    def extra_state_attributes(self):
        """Return the reason(s) for the change."""
        notices = self.coordinator.data.get("schedule_notices") or []
        return {
            "message": " ".join(notices) if notices else "No changes to your collections",
            "notices": notices,
        }
