"""HTTP endpoint that receives health data from the mobile app."""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

from aiohttp import web
from homeassistant.components.http import HomeAssistantView

from .const import DOMAIN, DATA_SENSORS, DATA_ADD_ENTITIES_CALLBACK, IDENTIFIER_PREFIXES

_LOGGER = logging.getLogger(__name__)


def _identifier_to_slug(identifier: str) -> str:
    """Convert a HealthKit identifier like HKQuantityTypeIdentifierStepCount → step_count."""
    slug = identifier
    for prefix in IDENTIFIER_PREFIXES:
        if slug.startswith(prefix):
            slug = slug[len(prefix):]
            break
    # CamelCase → snake_case
    slug = re.sub(r"(?<!^)(?=[A-Z])", "_", slug).lower()
    return slug


def _safe_username(raw: str) -> str:
    """Normalise username: lowercase, only alphanumeric + underscore."""
    return re.sub(r"[^a-z0-9_]", "_", raw.lower().strip())[:32]


class HealthSyncView(HomeAssistantView):
    """
    Receive a POST with Apple Health metrics and push them into HA sensor entities.

    Endpoint : POST /api/health_assistant_sync/ingest
    Auth     : Authorization: Bearer <token>   (or  "token" key in the JSON body)
    Body     : standard sample.json payload + top-level "user" field

    Example minimal body:
        {
          "user": "jean",
          "token": "optional-if-using-header",
          "metrics": [ { "name": "Steps", "identifier": "...", "value": 8432, "unit": "count", ... } ]
        }
    """

    url = "/api/health_assistant_sync/ingest"
    name = "api:health_assistant_sync:ingest"
    requires_auth = True  # HA validates the Long-Lived Access Token for us

    async def post(self, request: web.Request) -> web.Response:
        """Handle incoming health data."""
        hass = request.app["hass"]

        # Find the (single) config entry for this integration
        entries = hass.config_entries.async_entries(DOMAIN)
        if not entries:
            _LOGGER.error("Health Assistant Sync: no config entry found – integration not set up")
            return self.json_message("Integration not configured", status_code=503)

        entry = entries[0]
        entry_data = hass.data[DOMAIN][entry.entry_id]

        # ── Parse body ────────────────────────────────────────────────────────
        try:
            payload = await request.json()
        except Exception:
            return self.json_message("Body must be valid JSON", status_code=400)

        if not isinstance(payload, dict):
            return self.json_message("Body must be a JSON object", status_code=400)

        # Unwrap "body" key if present (app sends { "body": { "user": ..., "metrics": [...] } })
        body = payload.get("body", payload)
        if not isinstance(body, dict):
            return self.json_message('"body" must be a JSON object', status_code=400)

        # ── Resolve user ──────────────────────────────────────────────────────
        raw_user = body.get("user", "default")
        if not isinstance(raw_user, str) or not raw_user.strip():
            raw_user = "default"
        username = _safe_username(raw_user)

        # ── Process metrics ───────────────────────────────────────────────────
        metrics = body.get("metrics", [])
        if not isinstance(metrics, list):
            return self.json_message('"metrics" must be an array', status_code=400)

        updated = 0
        created = 0
        skipped = 0
        now_iso = datetime.now(timezone.utc).isoformat()

        for metric in metrics:
            if not isinstance(metric, dict):
                continue

            # Skip metrics that have no value
            if "value" not in metric or metric["value"] is None:
                skipped += 1
                continue

            identifier = metric.get("identifier", "").strip()
            if not identifier:
                skipped += 1
                continue

            try:
                value = float(metric["value"])
            except (TypeError, ValueError):
                skipped += 1
                continue

            name: str = metric.get("name", identifier)
            unit: str = metric.get("unit", "")
            category: str = metric.get("category", "")
            recorded_date: str | None = metric.get("recordedDate")

            slug = _identifier_to_slug(identifier)
            unique_id = f"health_assistant_sync_{username}_{slug}"

            sensors: dict = entry_data[DATA_SENSORS]

            if unique_id in sensors:
                # Update existing sensor state
                sensors[unique_id].update_state(value, recorded_date, now_iso)
                updated += 1
            else:
                # Dynamically create a new sensor for this metric
                add_entities = entry_data.get(DATA_ADD_ENTITIES_CALLBACK)
                if add_entities is None:
                    _LOGGER.warning(
                        "Health Assistant Sync: add_entities callback not ready, skipping %s", unique_id
                    )
                    skipped += 1
                    continue

                from .sensor import HealthSyncSensor  # local import avoids circular deps

                sensor = HealthSyncSensor(
                    unique_id=unique_id,
                    username=username,
                    metric_name=name,
                    identifier=identifier,
                    slug=slug,
                    initial_value=value,
                    unit=unit,
                    category=category,
                    recorded_date=recorded_date,
                    last_synced=now_iso,
                )
                sensors[unique_id] = sensor
                add_entities([sensor], update_before_add=True)

                # Persist the sensor definition so it survives HA restarts
                stored = entry_data["stored_data"]
                stored["sensors"][unique_id] = {
                    "username": username,
                    "metric_name": name,
                    "identifier": identifier,
                    "slug": slug,
                    "unit": unit,
                    "category": category,
                }
                await entry_data["store"].async_save(stored)
                created += 1

        _LOGGER.info(
            "Health Assistant Sync [%s]: updated=%d  created=%d  skipped=%d",
            username,
            updated,
            created,
            skipped,
        )

        return self.json(
            {
                "status": "ok",
                "user": username,
                "metrics_updated": updated,
                "metrics_created": created,
                "metrics_skipped": skipped,
            }
        )
