#!/usr/bin/env bash
# Restart speech-api.service without cutting off customers.
#   1. stop accepting new speech (clients get 503 + Retry-After)
#   2. wait until every admitted/queued request has finished
#   3. restart, wait for the new process to serve, and check draining is off
# If requests do not finish within MAX_WAIT seconds nothing is restarted and
# normal service resumes. Use --force to restart anyway after the wait.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
URL="${SPEECH_API_URL:-http://127.0.0.1:8088}"
KEY_FILE="${ADMIN_API_KEY_FILE:-$ROOT/.secrets/admin.key}"
UNIT="${SPEECH_UNIT:-speech-api.service}"
MAX_WAIT="${MAX_WAIT:-120}"          # seconds to wait for active requests
START_WAIT="${START_WAIT:-240}"      # seconds to wait for the new process
CONFIRM_IDLE=3                       # consecutive idle readings required
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FORCE=0
[[ "${1:-}" == "--force" ]] && FORCE=1

log() { printf '[%s] %s\n' "$(date +%T)" "$*"; }
die() { log "ERROR: $*"; exit 1; }

[[ -r "$KEY_FILE" ]] || die "cannot read admin key file $KEY_FILE"
KEY="$(<"$KEY_FILE")"
SUDO=""
if [[ $EUID -ne 0 && -z "${NO_SUDO:-}" ]]; then SUDO="sudo"; $SUDO -v || die "sudo is needed to restart $UNIT"; fi

control() {   # control GET|POST [json]  -> prints the JSON reply
  local body=(); [[ -n "${2:-}" ]] && body=(-d "$2")
  curl -fsS -m 5 -X "$1" -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
       "${body[@]}" "$URL/internal/drain"
}
field() { python3 -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }

DRAIN_ON=0
resume() { if [[ $DRAIN_ON -eq 1 ]]; then control POST '{"draining": false}' >/dev/null 2>&1 \
             && log "Draining switched off; service accepts requests again." \
             || log "WARNING: could not switch draining off - it clears on restart."; DRAIN_ON=0; fi; }
trap 'resume' EXIT
trap 'log "Interrupted."; exit 130' INT TERM

state="$(control GET 2>/dev/null)" || state=""
if [[ -z "$state" ]]; then
  die "the running service has no drain endpoint (first deployment of this feature, or it is down).
       For this one restart, check 'ss -tn state established \"( sport = :8088 )\"' shows no
       connections, then run: $SUDO $SYSTEMCTL restart $UNIT"
fi
[[ "$(field draining <<<"$state")" == "False" ]] || log "Service was already draining."
OLD_PID="$($SYSTEMCTL show -p MainPID --value "$UNIT")"

log "Draining: new requests now get 503 Retry-After. Waiting up to ${MAX_WAIT}s for active work."
control POST '{"draining": true}' >/dev/null; DRAIN_ON=1
start=$SECONDS; idle_count=0
while :; do
  state="$(control GET)" || die "lost contact with the service while draining"
  active="$(field active <<<"$state")"; queued="$(field queued <<<"$state")"
  if [[ "$(field idle <<<"$state")" == "True" ]]; then idle_count=$((idle_count+1)); else idle_count=0; fi
  [[ $idle_count -ge $CONFIRM_IDLE ]] && break
  if (( SECONDS - start >= MAX_WAIT )); then
    if [[ $FORCE -eq 1 ]]; then log "Timeout with $active active, $queued queued: restarting anyway (--force)."; break; fi
    die "still $active active and $queued queued after ${MAX_WAIT}s; not restarting. Re-run later or use --force."
  fi
  log "  active=$active queued=$queued (waited $((SECONDS-start))s)"
  sleep 1
done
log "Idle. Restarting $UNIT."

restart_at=$SECONDS
$SUDO $SYSTEMCTL restart "$UNIT"
DRAIN_ON=0   # the new process starts with draining off
until curl -fsS -m 3 "$URL/health" >/dev/null 2>&1 && \
      [[ "$($SYSTEMCTL show -p MainPID --value "$UNIT")" != "$OLD_PID" ]]; do
  (( SECONDS - restart_at >= START_WAIT )) && die "service not healthy after ${START_WAIT}s: journalctl -u $UNIT"
  sleep 2
done
state="$(control GET)" || die "service is up but the control check failed"
[[ "$(field draining <<<"$state")" == "False" ]] || die "service restarted but is still draining"
log "Done: healthy and accepting requests after $((SECONDS-restart_at))s of downtime."
