#!/bin/bash
export PATH="$HOME/.local/bin:$PATH"
export XLA_PYTHON_CLIENT_PREALLOCATE=true
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.75
BEHAVIOR="${1:-standing}"
cd "$HOME/duck"

OUT_DIR="$HOME/duck/checkpoints/${BEHAVIOR}"
mkdir -p "$OUT_DIR"

while true; do
    LATEST_CKPT=$(find "$OUT_DIR" -maxdepth 1 -mindepth 1 -type d 2>/dev/null | awk -F'_' '{print $NF, $0}' | sort -n | tail -1 | cut -d' ' -f2-)
    if [ -n "$LATEST_CKPT" ]; then
        echo "=== RESUMING [$BEHAVIOR] FROM: $LATEST_CKPT ==="
        .venv/bin/python playground/open_duck_mini_v2/runner.py --env "$BEHAVIOR" --output_dir "$OUT_DIR" --restore_checkpoint_path "$LATEST_CKPT"
    else
        echo "=== STARTING [$BEHAVIOR] FROM SCRATCH ==="
        .venv/bin/python playground/open_duck_mini_v2/runner.py --env "$BEHAVIOR" --output_dir "$OUT_DIR"
    fi
    EXIT_CODE=$?
    [ $EXIT_CODE -eq 0 ] && break
    [ $EXIT_CODE -eq 130 ] && break
    echo "Training paused/interrupted (code $EXIT_CODE). Auto-resuming in 5 seconds..."
    sleep 5
done
exec bash
