#!/bin/sh
set -eu
exec "${PYTHON:-python3}" -B -X utf8 "$(dirname "$0")/manage.py" install "$@"
