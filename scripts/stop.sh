#!/usr/bin/env bash
# Stops backend (port 8081) and frontend (port 5173) processes.
# Sends SIGTERM first, then SIGKILL to anything still alive after 2s.

set -u

PORTS=(8081 5173)
stopped=()

for port in "${PORTS[@]}"; do
  pids=$(lsof -ti ":$port" -sTCP:LISTEN 2>/dev/null || true)
  if [ -n "$pids" ]; then
    echo "Stopping :$port (PIDs: $(echo "$pids" | tr '\n' ' '))"
    # shellcheck disable=SC2086
    kill -TERM $pids 2>/dev/null || true
    stopped+=("$port")
  fi
done

if [ ${#stopped[@]} -eq 0 ]; then
  echo "Nothing was running on ${PORTS[*]}"
fi

# Give them a chance to shut down cleanly
sleep 2

# Force kill anything still holding the ports
for port in "${PORTS[@]}"; do
  pids=$(lsof -ti ":$port" -sTCP:LISTEN 2>/dev/null || true)
  if [ -n "$pids" ]; then
    echo "Force killing :$port (PIDs: $(echo "$pids" | tr '\n' ' '))"
    # shellcheck disable=SC2086
    kill -KILL $pids 2>/dev/null || true
  fi
done

# Sweep for orphaned processes that may have bound a different port mid-startup
pkill -f "ExpenseTrackerApplication" 2>/dev/null || true
pkill -f "spring-boot:run" 2>/dev/null || true
pkill -f "node .*frontend/node_modules/.bin/vite" 2>/dev/null || true

echo "Done"
