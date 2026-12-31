# Home Assistant add-on ecowitt2mqtt
# Modifications (c) 2026 Wolfgang (Kilowatt-W), MIT - see LICENSE in the repository root
# Seit HA Supervisor 2026.04.0 wird BUILD_FROM nicht mehr automatisch injiziert
# (siehe https://developers.home-assistant.io/docs/apps/configuration/).
# Deshalb explizit + gepinnt statt ueber ARG BUILD_FROM:
FROM ghcr.io/home-assistant/base-python:3.14-alpine3.24-2026.12.0

ARG BUILD_VERSION="2026.12.0"

ENV PIP_DEFAULT_TIMEOUT=100 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_PREFER_BINARY=1 \
    PYTHONFAULTHANDLER=1 \
    PYTHONHASHSEED=random \
    PYTHONUNBUFFERED=1

# Kein PyPI-Pin mehr - wir bauen aus dem vendorten Source (ecowitt2mqtt/src),
# der per `update_from_upstream.sh` (Vendoring) mit dem dev-Branch von barcar/ecowitt2mqtt (Basis: bachya) synchronisiert wird.

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

COPY src /tmp/ecowitt2mqtt-src

RUN apk add --no-cache --virtual build-dependencies \
        build-base \
        libc-dev \
        musl-dev \
        python3-dev \
    && pip3 install --no-cache-dir --upgrade pip setuptools wheel \
    && pip3 install --no-cache-dir /tmp/ecowitt2mqtt-src \
    && pip3 install --no-cache-dir --upgrade "uvloop>=0.22.1" \
    && rm -rf /tmp/ecowitt2mqtt-src \
    && apk del build-dependencies

LABEL \
    io.hass.version="${BUILD_VERSION}" \
    io.hass.type="app" \
    io.hass.arch="aarch64|amd64" \
    maintainer="Wolfgang (Kilowatt-W)" \
    org.opencontainers.image.source="https://github.com/Kilowatt-W/ecowitt2mqtt-addon" \
    org.opencontainers.image.licenses="MIT"

COPY rootfs /
