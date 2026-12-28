#!/bin/bash
# Lightweight browser smoke test. Does not connect to any service.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d /tmp/nbv-ff.XXXXXX)
mkdir -p "$work/profile" "$work/home" "$work/run"
chmod 700 "$work/run"
export HOME="$work/home" XDG_CACHE_HOME="$work/home/.cache" XDG_RUNTIME_DIR="$work/run" GSETTINGS_BACKEND=memory
target="${1:-$PWD/figures/replay.png}"
url="${2:-file://$PWD/viewer/index.html}"
size="${3:-1536,960}"
cat > "$work/profile/user.js" <<'END'
user_pref("app.update.auto", false);
user_pref("browser.startup.homepage", "about:blank");
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("datareporting.healthreport.uploadEnabled", false);
user_pref("toolkit.telemetry.enabled", false);
user_pref("toolkit.telemetry.server", "");
user_pref("network.captive-portal-service.enabled", false);
user_pref("network.connectivity-service.enabled", false);
user_pref("browser.discovery.enabled", false);
END
/usr/bin/python3 scripts/browser_capture.py "$work" "$target" "$size" "$url"
if [[ "$work" == /tmp/nbv-ff.* ]]; then /usr/bin/python3 -c 'import shutil,sys;shutil.rmtree(sys.argv[1],ignore_errors=True)' "$work"; fi
