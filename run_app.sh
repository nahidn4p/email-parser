#!/bin/bash

PROJECT_DIR="/path/to/your/project"
LOG_DIR="$PROJECT_DIR/logs"
LOG_FILE="$LOG_DIR/email_sync_$(date +%Y-%m-%d).log"

mkdir -p "$LOG_DIR"

cd "$PROJECT_DIR" || exit 1

source venv/bin/activate

echo "===== Sync started at $(date) =====" >> "$LOG_FILE"
python3 fetch_yahoo.py >> "$LOG_FILE" 2>&1
echo "===== Sync finished at $(date) =====" >> "$LOG_FILE"

deactivate