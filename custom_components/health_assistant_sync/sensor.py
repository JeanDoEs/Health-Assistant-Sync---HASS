"""Sensor platform for Health Assistant Sync – one entity per user+metric combination."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN, DATA_SENSORS, DATA_ADD_ENTITIES_CALLBACK

# Suggested display precision per HealthKit slug.
# Values not listed here default to _DEFAULT_PRECISION.
_DISPLAY_PRECISION: dict[str, int] = {
    # Whole numbers
    "step_count": 0,
    "flights_climbed": 0,
    "apple_exercise_time": 0,
    "heart_rate": 0,
    "resting_heart_rate": 0,
    # 1 decimal
    "active_energy_burned": 1,
    "basal_energy_burned": 1,
    "body_mass": 1,
    "body_mass_index": 1,
    "body_fat_percentage": 1,
    "lean_body_mass": 1,
    "heart_rate_variability_s_d_n_n": 1,
    # 2 decimals
    "distance_walking_running": 2,
}
_DEFAULT_PRECISION = 2

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """
    Called by HA when this integration's sensor platform is set up.
    Registers the add_entities callback for dynamic creation, then
    restores any sensors that were created in previous HA sessions.
    """
    entry_data = hass.data[DOMAIN][entry.entry_id]

    # Make async_add_entities available to the HTTP view
    entry_data[DATA_ADD_ENTITIES_CALLBACK] = async_add_entities

    # Re-create sensor objects for every metric seen in past sessions
    stored: dict = entry_data["stored_data"]
    entities: list[HealthSyncSensor] = []

    for unique_id, definition in stored.get("sensors", {}).items():
        sensor = HealthSyncSensor(
            unique_id=unique_id,
            username=definition["username"],
            metric_name=definition["metric_name"],
            identifier=definition["identifier"],
            slug=definition["slug"],
            initial_value=None,  # restored from recorder via RestoreEntity
            unit=definition["unit"],
            category=definition["category"],
            recorded_date=None,
            last_synced=None,
        )
        entry_data[DATA_SENSORS][unique_id] = sensor
        entities.append(sensor)

    if entities:
        _LOGGER.debug("Health Assistant Sync: restoring %d sensor(s) from storage", len(entities))
        async_add_entities(entities)


class HealthSyncSensor(RestoreEntity, SensorEntity):
    """
    A single health metric for a single user.

    Entity id  :  sensor.health_sync_<username>_<metric_slug>
    Device     :  one virtual device per user (groups all metrics together)
    History    :  SensorStateClass.MEASUREMENT → HA recorder + long-term statistics
    Restore    :  last value recovered on HA restart via RestoreEntity
    """

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_icon = "mdi:heart-pulse"

    def __init__(
        self,
        *,
        unique_id: str,
        username: str,
        metric_name: str,
        identifier: str,
        slug: str,
        initial_value: float | None,
        unit: str,
        category: str,
        recorded_date: str | None,
        last_synced: str | None,
    ) -> None:
        self._attr_unique_id = unique_id
        self._username = username
        self._metric_name = metric_name
        self._identifier = identifier
        self._slug = slug
        self._attr_native_value = initial_value
        self._attr_native_unit_of_measurement = unit if unit else None
        self._category = category
        self._recorded_date = recorded_date
        self._last_synced = last_synced
        self._attr_suggested_display_precision = _DISPLAY_PRECISION.get(slug, _DEFAULT_PRECISION)

        # Shown in the UI as "<username> · <metric name>"
        self._attr_name = f"{username.capitalize()} · {metric_name}"

        # MEASUREMENT → HA stores hourly mean/min/max statistics
        # and the state history is fully graphable on the dashboard
        self._attr_state_class = SensorStateClass.MEASUREMENT

    # ── Device grouping ───────────────────────────────────────────────────────

    @property
    def device_info(self) -> dict:
        """
        Group all metrics for one user under a single virtual device.
        This keeps the HA device list clean: one device per person.
        """
        return {
            "identifiers": {(DOMAIN, f"health_assistant_sync_{self._username}")},
            "name": f"Health Assistant Sync – {self._username.capitalize()}",
            "manufacturer": "Health Assistant Sync",
            "model": "Apple Health",
            "entry_type": "service",
        }

    # ── Extra attributes exposed on the entity ────────────────────────────────

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """
        Attributes useful for automations and templates:
          - last_synced   : UTC timestamp of the last successful data push
          - recorded_date : timestamp from the source Apple Health record
          - category      : HealthKit category (Activity, Body, Heart, etc.)
          - identifier    : full HealthKit type identifier string
          - username      : owner of this metric
        """
        return {
            "username": self._username,
            "category": self._category,
            "identifier": self._identifier,
            "recorded_date": self._recorded_date,
            "last_synced": self._last_synced,
        }

    # ── State restore on HA restart ───────────────────────────────────────────

    async def async_added_to_hass(self) -> None:
        """Recover the last known state from the recorder when HA restarts."""
        await super().async_added_to_hass()

        if self._attr_native_value is not None:
            return  # initial value already provided (first-time creation)

        last_state = await self.async_get_last_state()
        if last_state and last_state.state not in ("unknown", "unavailable", None):
            try:
                self._attr_native_value = float(last_state.state)
            except (ValueError, TypeError):
                _LOGGER.debug("Could not restore state for %s", self.unique_id)
            self._recorded_date = last_state.attributes.get("recorded_date")
            self._last_synced = last_state.attributes.get("last_synced")

    # ── Live update from HTTP handler ─────────────────────────────────────────

    def update_state(
        self, value: float, recorded_date: str | None, last_synced: str
    ) -> None:
        """
        Called by the HTTP view each time new data arrives.
        Updates state in-memory and notifies HA to record it.
        """
        self._attr_native_value = value
        self._recorded_date = recorded_date
        self._last_synced = last_synced
        self.async_write_ha_state()
