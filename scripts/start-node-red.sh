#!/bin/bash
set -euo pipefail

flow_file=/data/d3-paper-controls.json

if [ ! -e "$flow_file" ]; then
    cp /usr/src/node-red/flows-seed.json "$flow_file"
fi

exec /usr/local/bin/node node_modules/node-red/red.js --userDir /data --safe
