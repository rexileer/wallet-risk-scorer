#!/bin/sh
set -e

if [ -n "$DOZZLE_USERNAME" ] && [ -n "$DOZZLE_PASSWORD" ]; then
  mkdir -p /data
  dozzle generate "$DOZZLE_USERNAME" \
    --password "$DOZZLE_PASSWORD" \
    --email "${DOZZLE_USERNAME}@local" \
    --name "Admin" \
    > /data/users.yml 2>/dev/null || true
fi

unset DOZZLE_USERNAME DOZZLE_PASSWORD
exec dozzle --auth-provider simple
