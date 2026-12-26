#!/bin/bash
export PATH="$HOME/.local/bin:$PATH"
export XLA_PYTHON_CLIENT_PREALLOCATE=true
export XLA_PYTHON_CLIENT_MEM_FRACTION=0.75
cd "$HOME/duck"

while true; do
    LATEST_CKPT=$(find "$HOME/duck/checkpoints"/standing -maxdepth 1 -mindepth 1 -type d | awk -F'_' '{print $NF, $0}' | sort -n | tail -1 | cut -d' ' -f2-)
    if [ -n "$LATEST_CKPT" ]; then
        echo "=== RESUMING STANDING FROM: $LATEST_CKPT ==="
        .venv/bin/python playground/open_duck_mini_v2/runner.py --env standing --output_dir checkpoints/standing --restore_checkpoint_path "$LATEST_CKPT"
    else
        echo "=== STARTING STANDING FROM SCRATCH ==="
        .venv/bin/python playground/open_duck_mini_v2/runner.py --env standing --output_dir checkpoints/standing
    fi
    EXIT_CODE=$?
    [ $EXIT_CODE -eq 0 ] && break
    [ $EXIT_CODE -eq 130 ] && break
    echo "Training paused/interrupted (code $EXIT_CODE). Auto-resuming from latest checkpoint in 5 seconds..."
    sleep 5
done
exec bash
