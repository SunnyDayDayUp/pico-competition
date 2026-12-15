#!/usr/bin/env bash
# Mac-side debug helper for the gesture camera app on a real PICO headset.
#
#   tools/device_watch.sh            Tail `adb logcat -s GestureCam:I` into device-out/watch.log;
#                                    on every `phase=COUNTDOWN` line (a frame just locked) take a
#                                    headset screenshot into device-out/screens/<time>-<kind>-<by>.jpeg
#                                    (passthrough + virtual outline). Ctrl-C to stop.
#   tools/device_watch.sh --pull     adb-pull the app's joint recordings into device-out/recordings/.
#   tools/device_watch.sh --shot [name]  Take one screenshot now (to test the capture path).
#
# Options / env: --serial <adb serial> (or PICO_SERIAL), ADB=<path to adb>.
# A screenshot takes ~1.5 s and runs in the background; locks that arrive while one is still
# running are logged but not captured (the screenshot is taken ~0.3-1.5 s after the lock).
set -u

SERIAL="${PICO_SERIAL:-PB3210MGL9140174B}"
ADB="${ADB:-/Users/miaosong/Library/Android/sdk/platform-tools/adb}"
PKG="com.example.gesturecamera.p9b56714c"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/device-out"
MODE="watch"
SHOT_NAME="manual"

while [ $# -gt 0 ]; do
  case "$1" in
    --pull) MODE="pull" ;;
    --shot) MODE="shot"; if [ $# -gt 1 ] && [ "${2#--}" = "$2" ]; then SHOT_NAME="$2"; shift; fi ;;
    --serial) SERIAL="$2"; shift ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

stamp() { date +%Y%m%d-%H%M%S; }

# Screenshot into device-out/screens/<time>-<label>.jpeg; prints the path or the error.
take_shot() {
  local label="$1"
  local file="$OUT/screens/$(stamp)-${label}.jpeg"
  mkdir -p "$OUT/screens"
  if pico-cli capture screenshot --device "$SERIAL" --out "$file" >/dev/null 2>"$file.err"; then
    rm -f "$file.err"
    echo "$file"
  else
    echo "screenshot failed: $(tr '\n' ' ' < "$file.err")" >&2
    return 1
  fi
}

case "$MODE" in
  pull)
    mkdir -p "$OUT/recordings"
    remote="/sdcard/Android/data/$PKG/files/recordings"
    "$ADB" -s "$SERIAL" shell ls -l "$remote" || exit 1
    "$ADB" -s "$SERIAL" pull "$remote/." "$OUT/recordings/" || exit 1
    ls -l "$OUT/recordings"
    exit 0
    ;;
  shot)
    take_shot "$SHOT_NAME"
    exit $?
    ;;
esac

mkdir -p "$OUT/screens"
LOG="$OUT/watch.log"
echo "watching GestureCam on $SERIAL -> $LOG (screens in $OUT/screens), Ctrl-C to stop"
echo "# watch started $(date)" >> "$LOG"
shot_pid=""
trap 'echo; echo "stopped"; exit 0' INT TERM

# -T 1: start at the newest line instead of dumping the whole buffer.
"$ADB" -s "$SERIAL" logcat -v time -T 1 -s GestureCam:I | while IFS= read -r line; do
  line="${line%$'\r'}"
  echo "$line" >> "$LOG"
  case "$line" in
    *phase=COUNTDOWN*)
      kind="$(sed -n 's/.* kind=\([A-Z_]*\).*/\1/p' <<< "$line")"
      by="$(sed -n 's/.* by=\([A-Za-z0-9_-]*\).*/\1/p' <<< "$line")"
      label="${kind:-unknown}-${by:-unknown}"
      if [ -n "$shot_pid" ] && kill -0 "$shot_pid" 2>/dev/null; then
        echo "  (lock $label: screenshot still running, skipped)" | tee -a "$LOG"
      else
        ( f="$(take_shot "$label")" && echo "  SCREEN $f" | tee -a "$LOG" ) &
        shot_pid=$!
        echo "LOCK $label -> capturing screenshot"
      fi
      ;;
    *CAPTURE*|*RECORDING*|*WINDOW*|*ALBUM*|*"Panel placed"*|*PANEL*|*FATAL*|*Exception*) echo "$line" ;;
  esac
done
