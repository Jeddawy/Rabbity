#!/bin/bash
# Rabbitry Deployment Script
# Usage: ./deploy.sh

set -e

echo "=== Rabbitry Deployment ==="

# Check token
if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    if [ -f .env ]; then
        export $(cat .env | grep -v '^#' | xargs)
    fi
fi

if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    echo "ERROR: Set TELEGRAM_BOT_TOKEN first"
    echo "  export TELEGRAM_BOT_TOKEN='your-token'"
    echo "  or add it to .env file"
    exit 1
fi

echo "Token found: ${TELEGRAM_BOT_TOKEN:0:10}..."

# Check if Docker is available
if command -v docker &> /dev/null; then
    echo "Docker found. Deploying with Docker..."
    docker compose up -d --build
    echo ""
    echo "Bot is running! Check with:"
    echo "  docker logs -f rabbitry-bot"
else
    echo "No Docker. Running directly with Python..."

    # Setup venv if needed
    if [ ! -d ".venv" ]; then
        python3 -m venv .venv
        source .venv/bin/activate
        pip install -r requirements.txt
    else
        source .venv/bin/activate
    fi

    echo "Starting bot..."
    python main.py
fi
