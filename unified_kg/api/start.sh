#!/bin/bash
echo "Starting UKG API server..."
cd "$(dirname "$0")"
uvicorn main:app --host 0.0.0.0 --port 9555 --reload
