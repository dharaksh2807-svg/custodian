#!/bin/sh
# Only the fixed, isolated test project is cleaned up. No persistent volumes.
set -eu
TEST_DB_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')
export TEST_DB_PASSWORD
trap 'docker compose -p custodian-phase02-tests -f compose.test.yaml down --remove-orphans >/dev/null' EXIT
 docker compose -p custodian-phase02-tests -f compose.test.yaml up --build --abort-on-container-exit --exit-code-from verify
