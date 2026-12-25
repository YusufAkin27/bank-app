#!/bin/bash
# iterate: rebuild the cached scene and render one view in the background-friendly way: iter.sh out.png view samples
cd "$(dirname "$0")"; python3 make_materials.py; python3 window_layout.py; python3 window_preview.py build 2>&1 | grep -E "NO MAT|Error|line"; python3 window_preview.py "$1" "$2" "$3" 0 2>&1 | grep RENDER
