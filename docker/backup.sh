#!/bin/sh
# Saves the database and the uploaded pictures once a day, and deletes backups
# older than KEEP_DAYS. Run "backup.sh once" for one backup right now.
set -eu
KEEP_DAYS="${KEEP_DAYS:-14}"
FOLDER="${FOLDER:-/backups}"
MEDIA="${MEDIA:-/uploads}"

backup() {
    name="$(date +%Y-%m-%d_%H%M%S)"
    # Written under another name first, so that a half file is never mistaken
    # for a good backup.
    pg_dump --format=custom --file="$FOLDER/.partial-db" &&
        mv "$FOLDER/.partial-db" "$FOLDER/db_$name.dump" &&
        tar -czf "$FOLDER/.partial-media" -C "$MEDIA" . &&
        mv "$FOLDER/.partial-media" "$FOLDER/media_$name.tar.gz" || return 1
    find "$FOLDER" -name "db_*.dump" -mtime "+$KEEP_DAYS" -delete
    find "$FOLDER" -name "media_*.tar.gz" -mtime "+$KEEP_DAYS" -delete
    echo "Backup $name saved"
}

umask 077
if [ "${1:-}" = "once" ]; then
    backup
    exit
fi
while true; do
    if backup; then
        sleep 86400
    else
        echo "BACKUP FAILED, trying again in 10 minutes" >&2
        sleep 600
    fi
done
