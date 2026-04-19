"""
Health Assistant Sync – Home Assistant Custom Integration
=========================================================
Receives Apple Health data (or any compatible JSON) from a mobile app
and stores each metric as a sensor entity with full state history.

Data flow:
  Mobile app  →  POST /api/health_assistant_sync/ingest  →  HealthSyncView  →  sensor entities
                                                                              ↓
                                                                     HA recorder stores history
                                                                     Long-term statistics enabled
"""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import (
    DOMAIN,
    DATA_SENSORS,
    DATA_ADD_ENTITIES_CALLBACK,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .http import HealthSyncView

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor"]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Global setup – runs before config entries."""
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """
    Set up Health Sync from a UI config entry.
    Initialises persistent storage, registers the HTTP endpoint, and
    forwards setup to the sensor platform.
    """
    hass.data.setdefault(DOMAIN, {})

    # Load persisted sensor definitions (username → identifier → slug/unit/etc.)
    store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    stored_data: dict = await store.async_load() or {"sensors": {}}

    hass.data[DOMAIN][entry.entry_id] = {
        DATA_SENSORS: {},                       # unique_id → HealthSyncSensor instance
        DATA_ADD_ENTITIES_CALLBACK: None,       # filled in by sensor.async_setup_entry
        "store": store,
        "stored_data": stored_data,
    }

    # Register the HTTP endpoint (idempotent – HA replaces if already registered)
    hass.http.register_view(HealthSyncView())

    # Set up the sensor platform
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    _LOGGER.info(
        "Health Assistant Sync: integration ready. POST health data to /api/health_assistant_sync/ingest"
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry and clean up."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
