#!/bin/bash
for d in "$HOME"/comfyui/ComfyUI/custom_nodes/*/; do
    [ -d "$d/.git" ] || continue
    n=$(cd "$d" && git status --porcelain | grep -c '^ M\|^M ')
    if [ "$n" != 0 ]; then
        echo "PATCHED ($n): $(basename "$d")"
    else
        echo "clean:       $(basename "$d")"
    fi
done
