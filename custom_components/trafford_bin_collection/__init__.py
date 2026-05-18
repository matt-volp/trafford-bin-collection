from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN

PLATFORMS = ["sensor", "binary_sensor"]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})

    # 1) Load the chosen variant schedule (based on config flow selection)
    from .variants import get_variant_schedule
    weekday = entry.data["weekday"]
    calendar = entry.data["calendar"]
    schedule = get_variant_schedule(weekday, calendar)

    # 2) Create coordinator and do first refresh
    from .coordinator import TraffordBinCoordinator
    coordinator = TraffordBinCoordinator(hass, schedule)
    await coordinator.async_config_entry_first_refresh()

    # 3) Store for platforms to use
    hass.data[DOMAIN][entry.entry_id] = {
        "schedule": schedule,
        "coordinator": coordinator,
    }

    # 4) Load platforms (sensor)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    await coordinator.async_shutdown()

    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)

    return unloaded