# Health Assistant Sync

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

Bring your Apple Health data into Home Assistant. Every metric your iPhone tracks becomes a sensor you can chart, automate, and share across your household — steps, sleep, heart rate, weight, nutrition, and 160+ more.

No cloud. No middleman. Data goes directly from your phone to your Home Assistant.

---

## Companion app required

This integration works together with the **Health Assistant Sync** iOS app (iOS 17+), which reads your Apple Health data and sends it to Home Assistant automatically.

**The app includes a 7-day free trial.** After that, it's €3.99/year. The subscription unlocks all metrics, background sync, and data export.

The price only covers the Apple Developer account fee. This is a personal project, not a business — the price is as low as it can reasonably be.

**Can't afford it?** Reach out and I'll send you a free code. I have a limited number available, no questions asked.

[Download on the App Store](#) *(link coming soon)*

---

## What you get

165+ Apple Health metrics, each one becoming its own sensor in Home Assistant:

| Category | Examples |
|----------|---------|
| Activity | Steps, distance, active calories, exercise time, flights climbed |
| Heart & Vitals | Heart rate, HRV, resting HR, blood pressure, oxygen saturation |
| Body | Weight, height, BMI, body fat %, lean body mass |
| Sleep | Total sleep duration, sleeping wrist temperature |
| Nutrition | Calories, water, protein, carbs, fat, fiber, 30+ vitamins & minerals |
| Mobility | Walking speed, step length, walking steadiness |
| Running & Cycling | Speed, power, cadence, stride length |
| Mental Health | Mindful session duration |
| Symptoms | 39 symptoms tracked as daily event counts |
| Reproductive Health | Menstrual flow, ovulation, and related metrics |

All sensors include full history and long-term statistics — ready for dashboards, graphs, and automations.

Entity IDs follow the pattern: `sensor.health_assistant_sync_<username>_<metric_slug>`

---

## Privacy

Your health data never passes through any server I control. The app reads from Apple Health and sends directly to the URL you configure — your Home Assistant instance. No accounts, no analytics, no advertising.

---

## Installation

### Via HACS (recommended)

1. Open HACS in your Home Assistant
2. Go to **Integrations → ⋮ → Custom repositories**
3. Add this repository URL and select **Integration**
4. Search for **Health Assistant Sync** and click **Download**
5. Restart Home Assistant

### Manual

Copy the `custom_components/health_assistant_sync/` folder into your HA config directory and restart.

---

## Setup

### 1. Add the integration

Go to **Settings → Integrations → Add Integration**, search for **Health Assistant Sync**, and click Submit.

### 2. Create an access token

Go to your **HA profile → Long-Lived Access Tokens → Create Token**.
Name it something like `Health iPhone` and save the token — you'll only see it once.

### 3. Configure the app

In the Health Assistant Sync app, choose **Home Assistant** as the endpoint and enter:

| Field | Value |
|-------|-------|
| HA URL | `http://YOUR_HA_IP:8123` |
| Token | The long-lived access token you just created |

Tap **Sync Health Data**, then **Send Data**. Your sensors will appear in **Developer Tools → States** (search `health_assistant_sync`).

### Background sync (optional)

In the app settings, pick a sync interval (1h, 2h, 4h, 8h, 12h, or daily) and the app will sync automatically in the background. Requires an active subscription.

---

## Multi-user

Everyone in your household sends data to the same endpoint using their own username in the app. Each person gets their own device and sensors in Home Assistant — no extra configuration needed.

---

## Troubleshooting

**Sensors not showing up after the first sync**
Check **Settings → System → Logs** and search `health_assistant_sync`. Make sure the integration is loaded and HA was restarted after installation.

**Authentication error in logs**
Your access token is wrong or expired. Create a new one in your HA profile and update the app.

**Sensor shows `unknown` after HA restarts**
Normal — the value restores automatically after the next sync from your iPhone.
