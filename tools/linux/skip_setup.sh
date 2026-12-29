#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."
KEY="artifacts/portssh_key"
PORT=2223
SSH_OPTS=(-i "$KEY" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -p "$PORT")

iproxy "$PORT" 2222 >/dev/null 2>&1 &
IPID=$!
trap 'kill "$IPID" 2>/dev/null || true' EXIT
sleep 2

TMP="$(mktemp)"
trap 'rm -f "$TMP"; kill "$IPID" 2>/dev/null || true' EXIT

# Pull existing purplebuddy plist if present (to preserve language/region)
ssh "${SSH_OPTS[@]}" root@localhost 'cat /var/mobile/Library/Preferences/com.apple.purplebuddy.plist 2>/dev/null || true' > "$TMP"

python3 - "$TMP" <<'PY'
import plistlib, sys
p = sys.argv[1]
try:
    raw = open(p, 'rb').read()
    d = plistlib.loads(raw) if raw.strip() else {}
except Exception:
    d = {}
d['SetupDone'] = True
d['SetupFinishedAllSteps'] = True
d['UserChoseLanguage'] = True
d['SetupLastExit'] = 'Done'
d['SetupState'] = 'Complete'
with open(p, 'wb') as f:
    plistlib.dump(d, f, fmt=plistlib.FMT_BINARY)
PY

ssh "${SSH_OPTS[@]}" root@localhost '
  /cores/binpack/bin/mkdir -p /var/mobile/Library/Preferences
  cat > /var/mobile/Library/Preferences/com.apple.purplebuddy.plist
  /cores/binpack/usr/sbin/chown 501:501 /var/mobile/Library/Preferences/com.apple.purplebuddy.plist 2>/dev/null || chown 501:501 /var/mobile/Library/Preferences/com.apple.purplebuddy.plist || true
  /cores/binpack/bin/chmod 600 /var/mobile/Library/Preferences/com.apple.purplebuddy.plist 2>/dev/null || chmod 600 /var/mobile/Library/Preferences/com.apple.purplebuddy.plist || true
  /cores/binpack/usr/bin/killall -9 cfprefsd Setup purplebuddy SpringBoard 2>/dev/null || killall -9 cfprefsd Setup purplebuddy SpringBoard 2>/dev/null || true
' < "$TMP"

echo "Done! SpringBoard is restarting to the Home Screen."
