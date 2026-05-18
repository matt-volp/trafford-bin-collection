from __future__ import annotations

from datetime import date
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, ALL_BINS
from .coordinator import TraffordBinCoordinator

def _format_date(d: date | None) -> str | None:
    return d.isoformat() if d else None

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: TraffordBinCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities: list[SensorEntity] = []

    entities.append(CollectionDaySensor(coordinator, entry))
    entities.append(NextBinTypeSensor(coordinator, entry))
    entities.append(DaysUntilNextCollectionSensor(coordinator, entry))
    entities.append(NextCollectionDateSensor(coordinator, entry))

    # Per-bin date + days
    for b in ALL_BINS:
        entities.append(BinNextDateSensor(coordinator, entry, b))
        entities.append(BinDaysUntilSensor(coordinator, entry, b))

    async_add_entities(entities)

class _Base(CoordinatorEntity[TraffordBinCoordinator], SensorEntity):
    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry, key: str, name: str):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
        }

class BinNextDateSensor(_Base):
    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry, bin_type: str):
        self._bin_type = bin_type
        super().__init__(
            coordinator,
            entry,
            key=f"{bin_type.lower()}_next_date",
            name=f"{bin_type} Bin Next Collection",
        )
        self._attr_icon = "mdi:calendar"

    @property
    def native_value(self):
        d = self.coordinator.data["per_bin"].get(self._bin_type)
        return _format_date(d)

class BinDaysUntilSensor(_Base):
    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry, bin_type: str):
        self._bin_type = bin_type
        super().__init__(
            coordinator,
            entry,
            key=f"{bin_type.lower()}_days_until",
            name=f"{bin_type} Bin Days Until Next Collection",
        )
        self._attr_icon = "mdi:calendar-clock"

    @property
    def native_value(self):
        today = self.coordinator.data["today"]
        d = self.coordinator.data["per_bin"].get(self._bin_type)
        return (d - today).days if d else None

class NextCollectionDateSensor(_Base):
    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry):
        super().__init__(coordinator, entry, "next_collection_date", "Next Collection")
        self._attr_icon = "mdi:calendar"

    @property
    def native_value(self):
        return _format_date(self.coordinator.data["next_collection_date"])

class NextBinTypeSensor(_Base):
    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry):
        super().__init__(coordinator, entry, "next_bin_type", "Next Bin Type")

    @property
    def icon(self):
        """Return icon based on bin type."""
        bin_type = self.coordinator.data.get("next_bin_type")
        if bin_type == "Grey":
            return "mdi:trash-can"
        elif bin_type == "Blue":
            return "mdi:recycle"
        elif bin_type == "Black":
            return "mdi:recycle"
        return "mdi:trash-can"

    @property
    def native_value(self):
        return self.coordinator.data["next_bin_type"]

class DaysUntilNextCollectionSensor(_Base):
    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry):
        super().__init__(coordinator, entry, "days_until_next", "Days Until Next Collection")
        self._attr_icon = "mdi:calendar-clock"

    @property
    def native_value(self):
        return self.coordinator.data["days_until_next"]

class CollectionDaySensor(_Base):
    def __init__(self, coordinator: TraffordBinCoordinator, entry: ConfigEntry):
        super().__init__(coordinator, entry, "collection_day", "Collection Day")
        self._attr_icon = "mdi:calendar"

    @property
    def native_value(self):
        return self.coordinator.data["collection_day"]