#!/usr/bin/env bash
# Run on a trusted host with PG* credentials or a restricted pg_service.conf.
set -euo pipefail
umask 077
: "${PGDATABASE:?Set the BuildMind DB name}"
: "${BACKUP_DIR:?Choose an encrypted private destination}"
mkdir -p "$BACKUP_DIR"
tmp=$(mktemp "$BACKUP_DIR/.pending.XXXXXXXX")
trap 'rm -f "$tmp"' EXIT
pg_dump --format=custom --no-owner --no-acl --exclude-table-data=public.sessions --file="$tmp"
pg_restore --list "$tmp" >/dev/null
mv "$tmp" "$BACKUP_DIR/buildmind-$(date -u +%Y%m%dT%H%M%SZ)-$$.dump"
