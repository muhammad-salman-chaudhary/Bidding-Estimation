#!/bin/bash

set -e # Exit immediately if a command exits with a non-zero status.

echo ">>> Starting deployment script on server..."

# --- Configuration ---
SERVER_USER="azureuser"
APP_DIR="/home/$SERVER_USER/app"
BACKEND_DIR="$APP_DIR/backend"
VENV_DIR="$BACKEND_DIR/.venv"
PYTHON_EXEC="$VENV_DIR/bin/python"
PIP_EXEC="$VENV_DIR/bin/pip"
REQUIREMENTS_FILE="$BACKEND_DIR/requirements.txt"
SERVICE_NAME="mapper.service"

# --- Deployment Steps ---
cd "$APP_DIR"
echo ">>> Current directory: $(pwd)"
df -lh
ls

# 1. Setup/Update Virtual Environment
if [ ! -d "$VENV_DIR" ]; then
    echo ">>> Creating virtual environment in $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
else
    echo ">>> Virtual environment exists."
fi

# Activate
source "$VENV_DIR/bin/activate"

# 2. Install/Update Python Dependencies
if [ -f "$REQUIREMENTS_FILE" ]; then
    echo ">>> Installing/updating Python dependencies from $REQUIREMENTS_FILE..."
    "$PIP_EXEC" install --upgrade pip
    "$PIP_EXEC" install -r "$REQUIREMENTS_FILE"
else
    echo ">>> WARNING: requirements.txt not found in $BACKEND_DIR."
fi

# Deactivate
deactivate

# 6. Restart Application Service
echo ">>> Restarting systemd service: $SERVICE_NAME..."
sudo systemctl restart "$SERVICE_NAME"
sleep 2
sudo systemctl status "$SERVICE_NAME" --no-pager # Display status without paging

echo ">>> Deployment script finished successfully!"
