# Kilowatt-W's Home Assistant Add-on Repository

Maintained by Wolfgang ([Kilowatt-W](https://github.com/Kilowatt-W)). Modifications (c) 2026, see [LICENSE](./LICENSE).

[![Open your Home Assistant instance and show the add add-on repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FKilowatt-W%2Fecowitt2mqtt-addon)

# Add-ons

## [ecowitt2mqtt](./ecowitt2mqtt)

![Supports aarch64 Architecture][aarch64-shield]
![Supports amd64 Architecture][amd64-shield]

`ecowitt2mqtt` a small CLI/web server that can receive data from Fine Offset weather stations (and their numerous white-labeled counterparts, like Ecowitt and Ambient Weather), adjust that data in numerous ways, and send it on to one or more MQTT brokers.

## Upstream / Original Project

This repository is a consolidated fork/build of two originally separate, no-longer-actively-released repositories by [Aaron Bach (bachya)](https://github.com/bachya):

- Core library: [bachya/ecowitt2mqtt](https://github.com/bachya/ecowitt2mqtt) (vendored into `ecowitt2mqtt/src/`)
- Current sync source: [barcar/ecowitt2mqtt](https://github.com/barcar/ecowitt2mqtt), `dev` branch (bachya plus modernization), synced via `update_from_upstream.sh`
- Original add-on wrapper: [bachya/home-assistant-addons](https://github.com/bachya/home-assistant-addons)

All credit for the underlying `ecowitt2mqtt` project goes to Aaron Bach and its contributors. This fork exists to keep the add-on buildable and up to date against the current `dev` branch, and to add a few small features (e.g. `sensor_name_map`, credited to [cwdot](https://github.com/cwdot/ecowitt2mqtt)).

## Übernahmen aus Forks

| Fork | Übernommen |
|---|---|
| [barcar](https://github.com/barcar/ecowitt2mqtt) | Sync-Quelle: modernisierte Basis, BGT/WBGT |
| [cwdot](https://github.com/cwdot/ecowitt2mqtt) | Sensornamen, `sensor_name_map`, Gateway-Abfrage |
| [dimatx](https://github.com/dimatx/ecowitt2mqtt) | Geräteklasse Solarstrahlung (#1434), Friendly Names, Anzeigepräzision |
| [Mason10198](https://github.com/Mason10198/ecowitt2mqtt) | `expire_after` (#1445) |
| [chrisbertsch](https://github.com/chrisbertsch/ecowitt2mqtt) | Geräteklassen für Regen, Wind, Druck, Feuchte (#1393) |
| [jumpinf00l](https://github.com/jumpinf00l/ecowitt2mqtt) | Idee für den Lux-Sensor (`illuminance_sensor`), eigene Umsetzung |
| [CumulusMX](https://github.com/cumulusmx/CumulusMX), [foshkplugin](https://github.com/jeffkowalski/foshkplugin), [broomix/ecowitt-tools](https://github.com/broomix/ecowitt-tools) | Erkenntnisse zu Ecowitts Firmware-Servern (`firmware_update_check`), eigene Umsetzung |

[aarch64-shield]: https://img.shields.io/badge/aarch64-yes-green.svg
[amd64-shield]: https://img.shields.io/badge/amd64-yes-green.svg
