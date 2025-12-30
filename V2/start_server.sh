#!/bin/bash

PORT=5000

echo "Checking for process on port $PORT..."
PID=$(lsof -ti:$PORT)

if [ -n "$PID" ]; then
  echo "Killing process $PID running on port $PORT..."
  kill -9 $PID
  echo "Process killed."
else
  echo "No process found on port $PORT."
fi

echo "Starting Flask Server..."
# Activate venv and run app
source venv/bin/activate
python app.py
