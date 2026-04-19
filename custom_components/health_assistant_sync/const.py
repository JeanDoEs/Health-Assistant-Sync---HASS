"""Constants for the Health Assistant Sync integration."""

DOMAIN = "health_assistant_sync"

# Keys used in hass.data[DOMAIN][entry_id]
DATA_SENSORS = "sensors"
DATA_ADD_ENTITIES_CALLBACK = "add_entities_callback"

# Persistent storage for sensor definitions (survives HA restarts)
STORAGE_VERSION = 1
STORAGE_KEY = f"{DOMAIN}.sensor_registry"

# HealthKit identifier prefixes to strip when building entity slugs
IDENTIFIER_PREFIXES = [
    "HKQuantityTypeIdentifier",
    "HKCategoryTypeIdentifier",
    "HKCorrelationTypeIdentifier",
    "HKActivitySummaryType",
]
