#!/bin/bash

echo "========================================"
echo "Discord Moderation Bot - Quick Start"
echo "========================================"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "Error: Failed to create virtual environment"
        echo "Make sure Python 3.10+ is installed"
        exit 1
    fi
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Check if .env exists
if [ ! -f ".env" ]; then
    echo ""
    echo "WARNING: .env file not found!"
    echo "Please copy .env.example to .env and configure it."
    echo ""
    exit 1
fi

# Install/update dependencies
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "Error: Failed to install dependencies"
    exit 1
fi

# Ask what to run
echo ""
echo "What would you like to run?"
echo "1. Bot only"
echo "2. Dashboard only"
echo "3. Both (in background)"
echo ""
read -p "Enter your choice (1-3): " choice

case $choice in
    1)
        echo ""
        echo "Starting Discord Bot..."
        python bot/main.py
        ;;
    2)
        echo ""
        echo "Starting Dashboard..."
        python dashboard/main.py
        ;;
    3)
        echo ""
        echo "Starting both services in background..."
        nohup python bot/main.py > bot.log 2>&1 &
        BOT_PID=$!
        nohup python dashboard/main.py > dashboard.log 2>&1 &
        DASHBOARD_PID=$!
        echo "Bot started with PID: $BOT_PID"
        echo "Dashboard started with PID: $DASHBOARD_PID"
        echo ""
        echo "To stop the services, run:"
        echo "  kill $BOT_PID $DASHBOARD_PID"
        echo ""
        echo "To view logs:"
        echo "  tail -f bot.log"
        echo "  tail -f dashboard.log"
        ;;
    *)
        echo "Invalid choice!"
        exit 1
        ;;
esac
