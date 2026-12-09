#!/bin/sh
# Foreground product launcher. Ctrl+C requests the App's normal shutdown.
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
APP_PYTHON="$REPO_ROOT/.venv/bin/python"
APP_CONFIG="$REPO_ROOT/config.local.yaml"
APP_DEBUG=false
APP_READY_FD=

usage() {
    printf '%s\n' \
        'Usage: run-app.sh [--debug] [--config FILE] [--python EXECUTABLE]' \
        'Defaults: repository config.local.yaml and .venv/bin/python.' \
        "Installed entry: $REPO_ROOT/run.sh (from any working directory)." \
        'Wait for OLED standby before using the conversation button.' \
        'Short press: start/end a conversation. Long press or Ctrl+C: stop App.' \
        'Startup errors may appear on stderr in this terminal.' \
        "Fresh install log: $REPO_ROOT/logs/application.log (or log.file in your configuration)." \
        '--debug records private human-input diagnostics and attempts post-error screen clearing.' \
        'Stopping App does not power off the Pi. Closing the terminal may stop App.'
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --help|-h) usage; exit 0 ;;
        --debug) APP_DEBUG=true; shift ;;
        --config|--python|--ready-fd)
            if [ "$#" -lt 2 ] || [ -z "$2" ]; then
                printf '%s\n' 'ERROR: option requires a value.' >&2
                exit 2
            fi
            case "$1" in
                --config) APP_CONFIG=$2 ;;
                --python) APP_PYTHON=$2 ;;
                --ready-fd)
                    case "$2" in
                        *[!0-9]*) printf '%s\n' 'ERROR: invalid ready FD.' >&2; exit 2 ;;
                    esac
                    APP_READY_FD=$2 ;;
            esac
            shift 2 ;;
        *) printf '%s\n' 'ERROR: unknown argument; use --help.' >&2; exit 2 ;;
    esac
done

# Resolve operator-relative paths before changing to the repository directory.
case "$APP_CONFIG" in
    /*) ;;
    *) APP_CONFIG="$PWD/$APP_CONFIG" ;;
esac
if [ ! -f "$APP_CONFIG" ]; then
    printf '%s\n' 'ERROR: config file is missing; provide --config FILE.' >&2
    exit 2
fi
APP_PYTHON=$(command -v "$APP_PYTHON") || {
    printf '%s\n' 'ERROR: Python is unavailable; provide --python EXECUTABLE.' >&2
    exit 2
}
case "$APP_PYTHON" in
    /*) ;;
    *) APP_PYTHON="$PWD/$APP_PYTHON" ;;
esac

cd "$REPO_ROOT"
export PYTHONPATH="$REPO_ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
if [ -n "$APP_READY_FD" ] && [ "$APP_DEBUG" = true ]; then
    printf '%s\n' 'ERROR: ready FD requires the managed entry.' >&2
    exit 2
fi
if [ "$APP_DEBUG" = true ]; then
    unset ALPHA_EXPERIMENT ALPHA_TIMING_DIRECTORY
    exec "$APP_PYTHON" "$REPO_ROOT/scripts/run-manual-debug.py" \
        --config "$APP_CONFIG" --python "$APP_PYTHON"
fi
exec "$APP_PYTHON" -u -c '
import asyncio
import os
import sys
ready_fd = int(sys.argv[2]) if len(sys.argv) == 3 else None
if ready_fd is not None:
    if ready_fd < 3:
        raise SystemExit("ERROR: invalid ready FD.")
    os.set_inheritable(ready_fd, False)
from sbd.main import bootstrap_logging, run_app
bootstrap_logging()
if ready_fd is None and os.environ.get("ALPHA_EXPERIMENT"):
    from scripts.alpha_product import launch_installed
    raise SystemExit(asyncio.run(launch_installed(sys.argv[1], os.environ["ALPHA_EXPERIMENT"])))
if ready_fd is None and os.environ.get("ALPHA_TIMING_DIRECTORY"):
    from pathlib import Path
    from sbd.cognition import observability
    observability._PRIVATE_TIMING_RECORDER = observability.PrivateTimingRecorder(Path(os.environ["ALPHA_TIMING_DIRECTORY"]))
if ready_fd is None:
    raise SystemExit(asyncio.run(run_app(sys.argv[1])))

def ready():
    try:
        os.write(ready_fd, b"READY\n")
    finally:
        os.close(ready_fd)

raise SystemExit(asyncio.run(run_app(sys.argv[1], on_ready=ready)))
' "$APP_CONFIG" ${APP_READY_FD:+"$APP_READY_FD"}
