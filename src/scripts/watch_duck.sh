#!/bin/bash
export PATH="$HOME/.local/bin:$PATH"
cd "$HOME/duck"
TARGET_DIR="${1:-checkpoints}"
BEST_ONNX=$(find "$TARGET_DIR" -name "*.onnx" 2>/dev/null | sed 's/\.onnx$//' | awk -F'_' '{print $NF, $0".onnx"}' | sort -n | tail -1 | cut -d' ' -f2-)
if [ -z "$BEST_ONNX" ]; then
    echo "No trained .onnx brain found yet in $TARGET_DIR! Train it for a few minutes first."
    read -p "Press Enter to close..."
    exit 1
fi

echo "Loading highest-step trained brain: $BEST_ONNX"
MODE="walking_flat"
MODEL_XML="playground/open_duck_mini_v2/xmls/scene_flat_terrain.xml"
EXTRA_ARGS=""

if [[ "$TARGET_DIR" == *"standing"* ]]; then
    MODE="standing"
    EXTRA_ARGS="--standing"
elif [[ "$TARGET_DIR" == *"rough"* ]]; then
    MODE="walking_rough"
    MODEL_XML="playground/open_duck_mini_v2/xmls/scene_mjx_rough_terrain.xml"
elif [[ "$TARGET_DIR" == *"dock"* ]]; then
    MODEL_XML="playground/open_duck_mini_v2/xmls/scene_dock.xml"
    MODE="dock_return"
elif [[ "$TARGET_DIR" == *"dance"* ]]; then
    MODE="happy_dance"
fi

export STUDIO_VIEW_MODE="$MODE"
.venv/bin/python playground/open_duck_mini_v2/mujoco_infer.py -o "$BEST_ONNX" --model_path "$MODEL_XML" $EXTRA_ARGS
exec bash
