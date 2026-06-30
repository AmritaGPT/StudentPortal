#!/bin/bash
# Startup script for the Student Portal Scraper and Dashboard

# Ensure we are in the script's directory
cd "$(dirname "$0")"

# Activate the virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "Virtual environment 'venv' not found. Please create it and install requirements.txt first."
    exit 1
fi

echo "=========================================================="
echo " Starting AuraPortal - Student Portal Scraper & Dashboard"
echo "=========================================================="
echo "URL: http://127.0.0.1:8000"
echo "=========================================================="
echo "Press Ctrl+C to stop the server."
echo ""

# Start uvicorn server
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
