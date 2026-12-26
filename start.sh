#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! python3 -c 'import sys;sys.exit(sys.version_info < (3,11))'; then
  echo "Install Python 3.11+ or open index.html for the offline demo." >&2
  exit 1
fi
exec python3 -B -X utf8 serve.py
