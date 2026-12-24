#!/usr/bin/env bash
# Runs once when you run `mda deploy` or `mda dev`. The result is saved as a
# snapshot, and every new conversation's sandbox starts from that snapshot.
set -euo pipefail

# The sandbox image's Python is "externally managed", so allow a system-wide install.
# This only affects the isolated sandbox.
python3 -m pip install --no-cache-dir --break-system-packages pandas matplotlib

mkdir -p /workspace/work /workspace/out
