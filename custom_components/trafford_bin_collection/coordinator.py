from __future__ import annotations

import logging
from datetime import datetime, timedelta, time as dt_time

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from bs4 import BeautifulSoup

from .const import DOMAIN, ALL_BINS
from .schedule import calculate_next_collection_date, VariantSchedule

_LOGGER = logging.getLogger(__name__)
DISRUPTIONS_URL = "https://www.trafford.gov.uk/rubbish-and-recycling/disruptions"
RELEASES_URL = "https://github.com/matt-volp/trafford-bin-collection/releases"

# Raise a repair issue this many days before the rota for a weekday runs out
ROTA_WARNING_DAYS = 28


def rota_issue_id(weekday: str) -> str:
    return f"rota_ending_{weekday.lower()}"


class TraffordBinCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, schedule: VariantSchedule, weekday: str):
        super().__init__(
            hass=hass,
            logger=_LOGGER,
            name=f"{DOMAIN}_coordinator",
            update_interval=None,
        )
        self._schedule = schedule
        self._weekday = weekday
        self._rota_state: str | None = None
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

        self._check_rota_end(today)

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
        }

    def _check_rota_end(self, today) -> None:
        """Warn before the built-in rota runs out, and go unavailable once it has."""
        end = self._schedule.end_date
        days_left = (end - today).days
        issue_id = rota_issue_id(self._weekday)
        placeholders = {
            "weekday": self._weekday,
            "end_date": f"{end.day} {end:%B %Y}",
            "releases_url": RELEASES_URL,
        }

        if days_left < 0:
            state = "expired"
            severity = ir.IssueSeverity.ERROR
        elif days_left <= ROTA_WARNING_DAYS:
            state = "ending_soon"
            severity = ir.IssueSeverity.WARNING
        else:
            # Also clears an issue raised before the integration was updated
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            self._rota_state = "ok"
            return

        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            is_persistent=False,
            severity=severity,
            translation_key=f"rota_{state}",
            translation_placeholders=placeholders,
            learn_more_url=RELEASES_URL,
        )

        if self._rota_state != state:
            if state == "expired":
                _LOGGER.error(
                    "The %s collection rota built into this integration ended on %s. "
                    "Update Trafford Bin Collection to get the new calendar",
                    self._weekday, placeholders["end_date"],
                )
            else:
                _LOGGER.warning(
                    "The %s collection rota built into this integration ends on %s "
                    "(%d days). Update Trafford Bin Collection when a new release is available",
                    self._weekday, placeholders["end_date"], days_left,
                )
        self._rota_state = state

        if state == "expired":
            raise UpdateFailed(
                f"The {self._weekday} collection rota ended on {placeholders['end_date']}; "
                "update the integration to get the new calendar"
            )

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