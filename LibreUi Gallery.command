#!/bin/sh
# LibreUi Gallery, started from the Finder with this folder's environment (README: "Start").
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv.nosync/bin/python ]; then
    echo "The environment is missing: see Start in README.md."
    exit 1
fi
exec .venv.nosync/bin/python examples/gallery.py "$@"
