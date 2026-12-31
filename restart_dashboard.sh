#!/bin/bash
# Reinicio seguro del dashboard — mata por puerto, no por nombre de proceso
# Uso: bash restart_dashboard.sh
set -e
cd "$(dirname "$0")"

echo "Matando proceso en puerto 5001..."
lsof -ti:5001 | xargs kill -9 2>/dev/null || true
sleep 1

echo "Iniciando dashboard..."
PYTHONUNBUFFERED=1 python3 dashboard.py > logs/dashboard.log 2>&1 &
sleep 2

PID=$(lsof -ti:5001 | head -1)
echo "Dashboard corriendo — PID $PID — http://localhost:5001"
