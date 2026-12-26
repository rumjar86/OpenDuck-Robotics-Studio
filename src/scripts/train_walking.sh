#!/bin/bash
export PATH="$HOME/.local/bin:$PATH"
export XLA_PYTHON_CLIENT_PREALLOCATE=true
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.75
TASK="${1:-flat_terrain}"
cd "$HOME/duck"

while true; do
    LATEST_CKPT=$(find "$HOME/duck/checkpoints/walking_${TASK}" -maxdepth 1 -mindepth 1 -type d 2>/dev/null | awk -F'_' '{print $NF, $0}' | sort -n | tail -1 | cut -d' ' -f2-)
    if [ -n "$LATEST_CKPT" ]; then
        echo "=== RESUMING WALKING ($TASK) FROM: $LATEST_CKPT ==="
        .venv/bin/python playground/open_duck_mini_v2/runner.py --env joystick --task "$TASK" --output_dir "checkpoints/walking_${TASK}" --restore_checkpoint_path "$LATEST_CKPT"
    else
        echo "=== STARTING WALKING ($TASK) FROM SCRATCH ==="
        .venv/bin/python playground/open_duck_mini_v2/runner.py --env joystick --task "$TASK" --output_dir "checkpoints/walking_${TASK}"
    fi
    EXIT_CODE=$?
    [ $EXIT_CODE -eq 0 ] && break
    [ $EXIT_CODE -eq 130 ] && break
    echo "Training paused/interrupted (code $EXIT_CODE). Auto-resuming from latest checkpoint in 5 seconds..."
    sleep 5
done
exec bash
