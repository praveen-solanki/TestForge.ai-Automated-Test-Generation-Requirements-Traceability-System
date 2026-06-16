#!/bin/bash
echo "Starting UKG Full Stack..."
bash unified_kg/api/start.sh &
sleep 2
bash unified_kg/frontend/start.sh
