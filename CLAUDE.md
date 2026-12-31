# ecowitt2mqtt-addon (Kilowatt-W)

Home-Assistant-Add-on für Wetterstationen (Ecowitt WS2900/WS2910), Ausgabe per MQTT.

## Aufbau
- `ecowitt2mqtt/src/`: vendored Source, NICHT direkt editieren (wird beim Sync ersetzt)
- `patches/`: eigene Änderungen am Source (nummeriert, Reihenfolge ist relevant: cwdot Namen, Quell-IP im Log, Upstream-PRs #1434/#1445/#1393, dimatx Friendly Names/Präzision, Lux-Sensor, Firmware-Check)
- `ecowitt2mqtt/{Dockerfile,config.yaml,rootfs}`: Add-on-Wrapper

## Upstream
- Sync-Quelle: barcar/ecowitt2mqtt, Branch `dev` (Fork von bachya/ecowitt2mqtt)
- Sync: `./update_from_upstream.sh` bei sauberem Working Tree
- Danach: Tests, `version` in config.yaml (CalVer), `BUILD_VERSION`, CHANGELOG

## Tests
In einer Kopie von `src/`, Python 3.14: `pip install . pytest "pytest-asyncio>=1.3" pytest-cov aresponses && pytest`

## Offen
- Werden #1434/#1445/#1393 upstream gemergt, das jeweilige Patch löschen
- Forks gelegentlich prüfen, siehe `FORKS.md`

## Lizenz
MIT. Bestehende Copyright-Vermerke bleiben erhalten.
