#!/bin/bash

echo "Starting Telegram Session Collection Bot..."
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Warning: .env file not found!"
    echo "Please create .env file from .env.example"
    exit 1
fi

# Install/update dependencies
echo "Installing dependencies..."
pip3 install -r requirements.txt

echo ""
echo "Starting bot..."
python3 bot.py

