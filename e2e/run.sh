#!/bin/sh
# Runs the browser tests in their own copy of the app, then removes that copy.
cd "$(dirname "$0")" || exit 1
docker compose up --build --quiet-pull --abort-on-container-exit --exit-code-from cypress --attach cypress
result=$?
docker compose down --volumes
exit $result
