# Spider Farmer GGS — Home Assistant Integration

Local BLE integration for the Spider Farmer GGS Controller. No cloud, no Wi-Fi hotspot, no extra hardware — works directly with your existing HA Bluetooth adapter or ESP32 Bluetooth proxy.

## What you get

| Entity | Type |
|--------|------|
| Temperature | sensor |
| Humidity | sensor |
| VPD | sensor |
| Fan Level | sensor |
| Light Level | sensor |
| Fan (on/off) | binary_sensor |
| Light (on/off) | binary_sensor |

## Installation

### HACS (recommended)
1. HACS → Integrations → Custom repositories
2. Add this repo URL, category: Integration
3. Install **Spider Farmer GGS**
4. Restart Home Assistant

### Manual
Copy `custom_components/spiderfarmer_ggs/` into your HA `config/custom_components/` folder and restart.

## Setup

After install, HA will auto-discover the GGS controller when it's powered on — just confirm the prompt. Or go to **Settings → Devices & Services → Add Integration → Spider Farmer GGS** to set it up manually.

## Requirements

- Home Assistant 2023.12+
- Bluetooth adapter (built-in, USB dongle, or ESP32 Bluetooth proxy)
- Spider Farmer GGS Controller

## Notes

BLE only surfaces the basic controller state (temp/humidity/VPD/fan/light). The SensorPro CO2, PAR, and soil sensors are cloud-side only and not available via BLE.
