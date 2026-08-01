# Home Assistant Add-on: ecowitt2mqtt

[![GitHub Release][releases-shield]][releases]
![Project Stage][project-stage-shield]
[![License][license-shield]](LICENSE)

![Supports aarch64 Architecture][aarch64-shield]
![Supports amd64 Architecture][amd64-shield]
![Supports armhf Architecture][armhf-shield]

[![Github Actions][github-actions-shield]][github-actions]
![Project Maintenance][maintenance-shield]
[![GitHub Activity][commits-shield]][commits]

[![Community Forum][forum-shield]][forum]


# About

`ecowitt2mqtt` is a small CLI/web server that allows [Ecowitt][ecowitt]
device data to be sent to an MQTT broker.

# Installation

1. Add this repository to your Home Assistant instance:

   [![Open your Home Assistant instance and show the add add-on repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FKilowatt-W%2Fecowitt2mqtt-addon)

   (A direct "Open this add-on" one-click badge isn't included here: Home
   Assistant generates the add-on's internal ID as a hash of this repository's
   URL only *after* you've added the repository, so that badge can't be
   pre-computed. Once installed, find the add-on under Settings -> Apps and
   install it manually from there - it's a one-time extra click.)

1. Click the "Install" button to install the add-on.
1. Start the "ecowitt2mqtt" add-on.
1. Check the logs of the add-on to see if everything started correctly.

# Configuration

**Note**: _Remember to restart the add-on when the configuration is changed._

## Option: `default_battery_strategy`

The `default_battery_strategy` option defines the default "strategy" to use when encountering an unknown type of battery. Possible values are:

- `boolean`: values are interpreted as `low`/`ok`
- `numeric`: values are interpreted as voltage remaining
- `percentage`: values are interpreted as the percentage of voltage remaining

## Option: `diagnostics`

The `diagnostics` option logs a diagnostics output and immediately exits the `ecowitt2mqtt` server.

## Option: `disable_calculated_data`

The `disable_calculated_data` option disables the creation of calculated data points (e.g., wind chill, heat index, etc.).

## Option: `endpoint`

The `endpoint` option defines the relative WS View endpoint/path to serve ecowitt2mqtt on.

## Option: `mqtt_discovery_prefix`

The `mqtt_discovery_prefix` option defines the MQTT Discovery prefix to use.

## Option: `hass_entity_id_prefix`

The `hass_entity_id_prefix` option defines a string prefix to prepend on all generated entity IDs.

## Option: `input_data_format`

The incoming data format to use. Possible values are:

- `ambient_weather`
- `ecowitt`

## Option: `input_unit_system`

The `input_unit_system` option the incoming unit system to use. Possible values are:

- `imperial`
- `metric`

## Option: `output_unit_system`

The `output_unit_system` option defines the unit system to use when outputting to MQTT.

- `imperial`
- `metric`

## Option: `mqtt_retain`

The `mqtt_retain` option defines whether the MQTT broker should retain data sent to it.

## Option: `mqtt_host`

The `mqtt_host` option defines the MQTT host to use. If the MQTT add-on is running, this add-on will use its value by default unless this option is provided.

## Option: `mqtt_password`

The `mqtt_password` option defines the MQTT password to use. If the MQTT add-on is running, this add-on will use its value by default unless this option is provided.

## Option: `mqtt_port`

The `mqtt_port` option defines the MQTT port to use. If the MQTT add-on is running, this add-on will use its value by default unless this option is provided.

## Option: `mqtt_username`

The `mqtt_username` option defines the MQTT username to use. If the MQTT add-on is running, this add-on will use its value by default unless this option is provided.

## Option: `output_unit_accumulated_precipitation`

The `output_unit_accumulated_precipitation` option defines the unit system to use when outputting accumulated precipitation data.

- `in`
- `mm`

## Option: `output_unit_distance`

The `output_unit_distance` option defines the unit system to use when outputting distance data.

- `cm`
- `ft`
- `in`
- `km`
- `m`
- `mi`
- `mm`
- `yd`

## Option: `output_unit_humidity`

The `output_unit_humidity` option defines the unit system to use when outputting absolute humidity data.

- `g/m³`
- `lbs/ft³`

## Option: `output_unit_illuminance`

The `output_unit_illuminance` option defines the unit system to use when outputting illuminance data.

- `fc`
- `kfc`
- `klx`
- `lx`
- `W/m²`
- `%`

## Option: `output_unit_precipitation_rate`

The `output_unit_precipitation_rate` option defines the unit system to use when outputting precipitation rate data.

- `in/h`
- `mm/h`

## Option: `output_unit_speed`

The `output_unit_speed` option defines the unit system to use when outputting speed data.

- `ft/s`
- `in/d`
- `in/h`
- `km/h`
- `kn`
- `m/s`
- `mph`
- `mm/d`

## Option: `precision`

The `precision` option defines the number of decimal points to round units to.

## Option: `verbose`

The `verbose` option enables verbose log output.

# Support

Got questions?

You have several options to get them answered:

- The [Home Assistant Discord chat server][discord-ha] for general Home
  Assistant discussions and questions.
- The Home Assistant [Community Forum][forum].
- Join the [Reddit subreddit][reddit] in [/r/homeassistant][reddit]

You could also [open an issue here][issue] GitHub.

# Contributing

This is an active open-source project. We are always open to people who want to
use the code or contribute to it.

We have set up a separate document containing our
[contribution guidelines](.github/CONTRIBUTING.md).

# Authors & Contributors

The original add-on wrapper was created by [Aaron Bach][bachya]
([bachya/home-assistant-addons](https://github.com/bachya/home-assistant-addons)).
The underlying `ecowitt2mqtt` library is likewise his work
([bachya/ecowitt2mqtt](https://github.com/bachya/ecowitt2mqtt)), vendored here
vendored here and kept in sync with its `dev` branch via `update_from_upstream.sh`.

This fork/consolidation is maintained by [Kilowatt-W](https://github.com/Kilowatt-W)
to keep the add-on buildable against current Home Assistant Supervisor versions
and current upstream `ecowitt2mqtt` commits. It also includes the `sensor_name_map`
feature contributed by [cwdot](https://github.com/cwdot/ecowitt2mqtt).

For a full list of all original authors and contributors to the upstream project,
check [the contributor's page][contributors].

# License

This add-on wrapper is a fork of
[bachya/home-assistant-addons](https://github.com/bachya/home-assistant-addons);
the vendored core library in `ecowitt2mqtt/src/` is a snapshot of
[bachya/ecowitt2mqtt](https://github.com/bachya/ecowitt2mqtt).
Both remain under the original MIT license below; this fork does not claim
authorship of the original work, only of the modifications made on top of it.

MIT License

Copyright (c) 2022 Aaron Bach

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

[aarch64-shield]: https://img.shields.io/badge/aarch64-yes-green.svg
[amd64-shield]: https://img.shields.io/badge/amd64-yes-green.svg
[armhf-shield]: https://img.shields.io/badge/armhf-yes-green.svg
[bachya]: https://github.com/bachya
[commits-shield]: https://img.shields.io/github/commit-activity/y/Kilowatt-W/ecowitt2mqtt-addon.svg
[commits]: https://github.com/Kilowatt-W/ecowitt2mqtt-addon/commits/main
[contributors]: https://github.com/Kilowatt-W/ecowitt2mqtt-addon/graphs/contributors
[discord-ha]: https://discord.gg/c5DvZ4e
[discord-shield]: https://img.shields.io/discord/478094546522079232.svg
[dockerhub]: https://hub.docker.com/r/Kilowatt-W/ecowitt2mqtt-addon
[ecowitt]: http://www.ecowitt.com
[forum-shield]: https://img.shields.io/badge/community-forum-brightgreen.svg
[forum]: https://community.home-assistant.io/t/ecowitt2mqtt-send-data-from-an-ecowitt-device-to-mqtt
[github-actions-shield]: https://github.com/Kilowatt-W/ecowitt2mqtt-addon/actions/workflows/builder.yaml/badge.svg?branch=main
[github-actions]: https://github.com/Kilowatt-W/ecowitt2mqtt-addon/actions
[issue]: https://github.com/Kilowatt-W/ecowitt2mqtt-addon/issues
[license-shield]: https://img.shields.io/github/license/Kilowatt-W/ecowitt2mqtt-addon.svg
[maintenance-shield]: https://img.shields.io/maintenance/yes/2023.svg
[project-stage-shield]: https://img.shields.io/badge/project%20stage-production%20ready-brightgreen.svg
[reddit]: https://reddit.com/r/homeassistant
[releases-shield]: https://img.shields.io/github/release/Kilowatt-W/ecowitt2mqtt-addon.svg
[releases]: https://github.com/Kilowatt-W/ecowitt2mqtt-addon/releases
[repository]: https://github.com/Kilowatt-W/ecowitt2mqtt-addon
