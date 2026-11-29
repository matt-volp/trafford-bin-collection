from __future__ import annotations

import logging
from datetime import datetime, timedelta, time as dt_time

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from bs4 import BeautifulSoup

from .const import DOMAIN, ALL_BINS
from .schedule import active_notices, calculate_next_collection_date, VariantSchedule

_LOGGER = logging.getLogger(__name__)
DISRUPTIONS_URL = "https://www.trafford.gov.uk/rubbish-and-recycling/disruptions"


class TraffordBinCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, schedule: VariantSchedule):
        super().__init__(
            hass=hass,
            logger=_LOGGER,
            name=f"{DOMAIN}_coordinator",
            update_interval=None,
        )
        self._schedule = schedule
        self._unsub_daily: callable | None = None

        self._schedule_next_midnight_refresh()

    def _schedule_next_midnight_refresh(self) -> None:
        """Schedule a refresh at the next local midnight."""
        if self._unsub_daily is not None:
            self._unsub_daily()
            self._unsub_daily = None

        now_local = dt_util.as_local(dt_util.utcnow())
        target_local = datetime.combine(
            now_local.date(),
            dt_time(0, 0),
            tzinfo=now_local.tzinfo,
        )

        # If we've already passed midnight today, schedule tomorrow
        if now_local >= target_local:
            target_local = target_local + timedelta(days=1)

        async def _run_refresh(_now: datetime) -> None:
            await self.async_request_refresh()
            self._schedule_next_midnight_refresh()

        self._unsub_daily = async_track_point_in_time(
            self.hass,
            _run_refresh,
            target_local,
        )

    async def async_shutdown(self) -> None:
        if self._unsub_daily is not None:
            self._unsub_daily()
            self._unsub_daily = None

    async def _async_update_data(self) -> dict:
        today = dt_util.as_local(dt_util.utcnow()).date()

        per_bin = {}
        for b in ALL_BINS:
            per_bin[b] = calculate_next_collection_date(self._schedule, b, today)

        next_collection_date = min(
            (d for d in per_bin.values() if d is not None),
            default=None,
        )

        alt_bins = {
            k: v for k, v in per_bin.items()
            if k in ["Black", "Grey", "Blue"] and v is not None
        }
        next_bin_type = min(alt_bins, key=lambda k: alt_bins[k]) if alt_bins else None

        days_until_next = (next_collection_date - today).days if next_collection_date else None

        # Get the actual collection day name (e.g., "Saturday" if overridden from Friday)
        collection_day = None
        if next_collection_date:
            day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            collection_day = day_names[next_collection_date.weekday()]

        # Fetch disruption notice
        disruption_notice = await self._fetch_disruption_notice()

        return {
            "today": today,
            "per_bin": per_bin,
            "next_collection_date": next_collection_date,
            "next_bin_type": next_bin_type,
            "days_until_next": days_until_next,
            "collection_day": collection_day,
            "disruption_notice": disruption_notice,
            "schedule_notices": active_notices(self._schedule, today),
        }

    async def _fetch_disruption_notice(self) -> str | None:
        """Fetch the disruption notice from Trafford Council website."""
        try:
            session = async_get_clientsession(self.hass)
            async with session.get(DISRUPTIONS_URL, timeout=10) as response:
                if response.status != 200:
                    _LOGGER.warning("Failed to fetch disruptions page: HTTP %s", response.status)
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, "html.parser")
                
                # Find the callout paragraph
                callout = soup.find("p", class_="callout")
                if callout:
                    return callout.get_text(strip=True)
                
                return None
        except Exception as e:
            _LOGGER.error("Error fetching disruption notice: %s", e)
            return None