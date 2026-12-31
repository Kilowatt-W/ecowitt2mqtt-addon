# Forks zum gelegentlichen Prüfen

Liste: https://github.com/bachya/ecowitt2mqtt/forks
Stand 2026-12-31 (Filter: aktiv, 2 Jahre), alle Forks der Liste geprüft

| Fork | Befund am 2026-12-31 |
|---|---|
| barcar | Sync-Quelle |
| cwdot | übernommen: Namen, Gateway-Abfrage, `sensor_name_map` |
| dimatx | übernommen: Geräteklasse Solar (#1434), Friendly Names, Anzeigepräzision |
| Mason10198 | übernommen: `expire_after` (#1445) |
| chrisbertsch | übernommen: Geräteklassen (#1393) |
| timothybrown | BGT/WBGT, bereits upstream |
| IgnacioHR | `default_entity_id` (#1345): bereits upstream über #1355, im Add-on enthalten |
| andrew-codechimp | `default_entity_id`: bereits upstream (#1355). Docker/CI nur für das eigene Image, nicht übernommen |
| ruimarinho | String-Regensensoren, bereits upstream |
| gregrob | GW1200, bereits upstream |
| boecks | GW3000, bereits upstream |
| jumpinf00l | Stand d1abfc5: Idee Lux-Sensor übernommen (`illuminance_sensor`, eigene Umsetzung). Nicht übernommen: Umbenennung von `solarradiation` (Historie geht verloren), Rückschritt auf `object_id`, `delete_sensor` (Option fehlt in der Config), "perceived lux" (Lux mal Prozentwert, physikalisch fragwürdig), `backup: cold` (Add-on hält keine Daten) |
| Mazzelfassel | Stand 1807e74: gibt `dateutc` als Sensor aus, nicht übernommen (ändert sich bei jeder Sendung, füllt den Recorder; Ausfälle deckt `hass_expire_after` ab). CI: nur DockerHub-Login auskommentiert |
| 1mattyd | nur Markdown-Dateien gesehen |
| ThorstenKleinSmith | keine neuen Commits gefunden |
| dkadioglu | keine neuen Commits gefunden |
