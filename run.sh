#!/bin/bash
# Dividend Analysis - 백엔드 + 프론트엔드 실행 스크립트
# Usage: ./run.sh [start|stop|status]

DIR="$(cd "$(dirname "$0")" && pwd)"
PID_DIR="$DIR/.pids"
BACKEND_PORT=8000
FRONTEND_DIR="$DIR/frontend"

mkdir -p "$PID_DIR"

start() {
  echo "Starting Dividend Analysis..."

  # 이미 실행 중인지 확인
  if [ -f "$PID_DIR/backend.pid" ] && kill -0 "$(cat "$PID_DIR/backend.pid")" 2>/dev/null; then
    echo "  Backend already running (PID $(cat "$PID_DIR/backend.pid"))"
  else
    # 백엔드 시작
    cd "$DIR"
    uvicorn api:app --host 127.0.0.1 --port "$BACKEND_PORT" > "$PID_DIR/backend.log" 2>&1 &
    echo $! > "$PID_DIR/backend.pid"
    echo "  Backend started on http://localhost:$BACKEND_PORT (PID $!)"
  fi

  if [ -f "$PID_DIR/frontend.pid" ] && kill -0 "$(cat "$PID_DIR/frontend.pid")" 2>/dev/null; then
    echo "  Frontend already running (PID $(cat "$PID_DIR/frontend.pid"))"
  else
    # 프론트엔드 시작
    cd "$FRONTEND_DIR"
    npm run dev > "$PID_DIR/frontend.log" 2>&1 &
    echo $! > "$PID_DIR/frontend.pid"
    echo "  Frontend started (PID $!)"
  fi

  # 서버 준비 대기
  sleep 3
  echo ""
  echo "Ready!"
  echo "  Dashboard: http://localhost:5173"
  echo "  API:       http://localhost:$BACKEND_PORT/api/health"
  echo "  API Docs:  http://localhost:$BACKEND_PORT/docs"
  echo ""
  echo "Stop with: ./run.sh stop"
}

stop() {
  echo "Stopping Dividend Analysis..."

  for service in backend frontend; do
    if [ -f "$PID_DIR/$service.pid" ]; then
      pid=$(cat "$PID_DIR/$service.pid")
      if kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null
        echo "  $service stopped (PID $pid)"
      fi
      rm -f "$PID_DIR/$service.pid"
    fi
  done

  # 잔여 프로세스 정리
  pkill -f "uvicorn api:app" 2>/dev/null
  pkill -f "vite.*frontend" 2>/dev/null

  echo "Done."
}

status() {
  echo "Dividend Analysis Status:"
  for service in backend frontend; do
    if [ -f "$PID_DIR/$service.pid" ] && kill -0 "$(cat "$PID_DIR/$service.pid")" 2>/dev/null; then
      echo "  $service: running (PID $(cat "$PID_DIR/$service.pid"))"
    else
      echo "  $service: stopped"
    fi
  done
}

case "${1:-start}" in
  start)  start ;;
  stop)   stop ;;
  status) status ;;
  *)
    echo "Usage: $0 {start|stop|status}"
    exit 1
    ;;
esac
