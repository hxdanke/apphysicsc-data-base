#!/usr/bin/env bash
# Start the question bank for this computer and, on the same network, phones and
# tablets.  serve.py prints the addresses to use.
#
#   ./run.sh                      every interface, port 8765, opens the page
#   ./run.sh --no-open            serve only (headless box, systemd)
#   ./run.sh --host 127.0.0.1     this computer only
#   ./run.sh --port 8080 --reload
#
# On a server without a console, supervise it with systemd (see README) instead
# of running it by hand; the process stays in the foreground on purpose.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
exec "$PY" serve.py "$@"
