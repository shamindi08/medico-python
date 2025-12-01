#!/bin/bash
# Quick Start Script for ML Backend (Linux/Mac)

echo "========================================"
echo "Healthcare ML Backend - Quick Start"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed"
    echo "Please install Python 3.9 or higher"
    exit 1
fi

echo "[OK] Python is installed"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "[INFO] Creating virtual environment..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to create virtual environment"
        exit 1
    fi
    echo "[OK] Virtual environment created"
else
    echo "[OK] Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "[INFO] Activating virtual environment..."
source venv/bin/activate
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to activate virtual environment"
    exit 1
fi
echo "[OK] Virtual environment activated"
echo ""

# Check if dependencies are installed
echo "[INFO] Checking dependencies..."
if ! pip show fastapi &> /dev/null; then
    echo "[INFO] Installing dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to install dependencies"
        exit 1
    fi
    echo "[OK] Dependencies installed"
else
    echo "[OK] Dependencies already installed"
fi
echo ""

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "[INFO] Creating .env file from .env.example..."
    cp .env.example .env
    echo "[OK] .env file created - please configure it"
    echo ""
fi

# Create logs directory
if [ ! -d "logs" ]; then
    echo "[INFO] Creating logs directory..."
    mkdir logs
    echo "[OK] Logs directory created"
fi
echo ""

# Start the server
echo "========================================"
echo "Starting ML Backend Server..."
echo "========================================"
echo ""
echo "Server will start at: http://localhost:8001"
echo "API Documentation: http://localhost:8001/docs"
echo "Health Check: http://localhost:8001/health"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python main.py
