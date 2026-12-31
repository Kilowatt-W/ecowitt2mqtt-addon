#!/usr/bin/env bash
#
# update_from_upstream.sh
# Holt den aktuellen ecowitt2mqtt-Source (dev-Branch) von barcar (Fork von bachya) und ersetzt
# damit komplett den Inhalt von ecowitt2mqtt/src/, dann werden lokale Patches
# (patches/*.patch) automatisch neu draufgelegt.
#
# Ersetzt die vorherige git-subtree-basierte Loesung, die auf manchen Systemen
# mit "fatal: can't squash-merge: ... was never added" fehlschlug, obwohl die
# Historie nachweislich korrekt war - Ursache nie zweifelsfrei geklaert.
# Plain Vendoring ist dafuer simpler und kann strukturell nicht auf die gleiche
# Art kaputtgehen.
#
# Nachteil ggue. git subtree: Commit-Historie des Upstreams wird nicht
# mitgefuehrt, nur der aktuelle Snapshot. Fuer ein Solo-Add-on-Repo ist das
# ein akzeptabler Trade-off.
#
set -euo pipefail

# Seit 2026.12: barcar-Fork (enthaelt bachya/dev komplett, plus Modernisierung)
UPSTREAM_URL="https://github.com/barcar/ecowitt2mqtt.git"
UPSTREAM_BRANCH="dev"
VENDOR_DIR="ecowitt2mqtt/src"
PATCH_DIR="patches"
TMP_CLONE="$(mktemp -d)"

if [ -n "$(git status --porcelain)" ]; then
    echo "ACHTUNG: Working tree ist nicht sauber. Erst committen/stashen." >&2
    exit 1
fi

cleanup() {
    rm -rf "${TMP_CLONE}"
}
trap cleanup EXIT

echo "==> Klone aktuellen Upstream-Stand (${UPSTREAM_URL}, ${UPSTREAM_BRANCH})"
git clone --quiet --depth 1 --branch "${UPSTREAM_BRANCH}" "${UPSTREAM_URL}" "${TMP_CLONE}"
NEW_VERSION="$(grep '^version' "${TMP_CLONE}/pyproject.toml" | head -1)"

echo "==> Ersetze ${VENDOR_DIR}/ komplett durch den frischen Stand"
rm -rf "${VENDOR_DIR}"
mkdir -p "${VENDOR_DIR}"
# .git nicht mit rueberkopieren, nur den eigentlichen Source.
# cp -a statt rsync, damit keine Extra-Abhaengigkeit noetig ist:
rm -rf "${TMP_CLONE}/.git"
cp -a "${TMP_CLONE}/." "${VENDOR_DIR}/"

echo "==> Lokale Patches erneut anwenden"
PATCH_FAILED=0
if [ -d "${PATCH_DIR}" ] && [ -n "$(ls -A "${PATCH_DIR}"/*.patch 2>/dev/null)" ]; then
    for patch in "${PATCH_DIR}"/*.patch; do
        echo "    -> ${patch}"
        if ! git apply --directory="${VENDOR_DIR}" -p1 "${patch}" 2>&1; then
            echo "    [WARNUNG] Patch ${patch} liess sich nicht automatisch anwenden -" >&2
            echo "    Upstream hat vermutlich die betroffenen Dateien veraendert." >&2
            echo "    Manuell pruefen und den Patch ggf. per Hand nachziehen." >&2
            PATCH_FAILED=1
        fi
    done
else
    echo "    (keine Patches in ${PATCH_DIR}/ gefunden)"
fi

echo ""
echo "==> Neuer Upstream-Stand: ${NEW_VERSION}"
echo ""
echo "==> Nicht vergessen:"
echo "    1. git diff pruefen (git add -A && git status)"
echo "    2. Version in ecowitt2mqtt/config.yaml manuell hochziehen"
echo "    3. Docker-Build lokal testen (docker build ./ecowitt2mqtt)"
echo "    4. Committen, pushen, im Supervisor Addon aktualisieren"

if [ "${PATCH_FAILED}" -ne 0 ]; then
    echo "FEHLER: Mindestens ein Patch fehlt - so nicht committen." >&2
    exit 1
fi
