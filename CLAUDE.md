# ecowitt2mqtt-addon (Kilowatt-W)

Home-Assistant-Add-on für Wetterstationen (Ecowitt WS2900/WS2910), Ausgabe per MQTT.

## Aufbau
- `ecowitt2mqtt/src/`: vendored Source, NICHT direkt editieren (wird beim Sync ersetzt)
- `patches/`: eigene Änderungen am Source (`sensor_name_map` von cwdot; Quell-IP im Log von Kilowatt-W)
- `ecowitt2mqtt/{Dockerfile,config.yaml,rootfs}`: Add-on-Wrapper

## Upstream
- Sync-Quelle: barcar/ecowitt2mqtt, Branch `dev` (Fork von bachya/ecowitt2mqtt)
- Sync: `./update_from_upstream.sh` bei sauberem Working Tree
- Danach: Tests, `version` in config.yaml (CalVer), `BUILD_VERSION`, CHANGELOG

## Tests
In einer Kopie von `src/`, Python 3.14: `pip install . pytest "pytest-asyncio>=1.3" pytest-cov aiohttp && pytest`

## Offen
- `sensor_name_map` ist im Add-on nicht konfigurierbar (keine Option in config.yaml / run)

## Lizenz
MIT. Bestehende Copyright-Vermerke bleiben erhalten.
