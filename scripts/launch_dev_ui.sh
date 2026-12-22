#!/bin/bash

set -e

cd "$(dirname "$0")/.."
source .venv/bin/activate
export VITE_PYRA_DIRECTORY="$PWD"
export VITE_PYTHON_INTERPRETER=venv
cd packages/ui
bun i
bun run tauri dev
