#!/bin/bash
# Wingman regression suite. Usage: tests/run_all.sh <path-to-index.html>
H=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); D=$(cd "$(dirname "$0")" && pwd); O=$(mktemp -d); cd "$D"
run(){ echo "=== $1"; shift; "$@" 2>&1 | grep -E "^(PASS|FAIL)|passed|FAILED" ; }
run "optimizer vs brute force" node unit/optimizer.test.js "$H"
run "Edge trade analyzer: search, scoring, roster cuts" node unit/trade_analyzer.test.js "$H"
run "live injury reentry: forecasts, odds and clock strings" node unit/live_injury.test.js "$H"
run "alerts: injury status never repeats across tabs/reloads; toast HTML stays intact" node unit/alert_repeat.test.js "$H"
run "live audio: background alerts, feed retries and audio recovery" node unit/live_audio.test.js "$H"
run "Pick’em live ESPN scoring and imported Sleeper picks" node unit/pickem_refresh.test.js "$H"
run "Survivor elimination drilldown, who/why, mobile searches" node unit/survivor_eliminations.test.js "$H"
run "Survivor elimination filters, default picks and live-risk disclosure" node unit/survivor_elimination_ui.test.js "$H"
run "authenticated pickem worker final-only disclosure" node unit/pickem_worker.test.js
cp "${WORKER:-$(dirname "$H")/wingman-connect-worker.js}" unit/worker.mjs 2>/dev/null; run "worker OAuth" node unit/worker.test.mjs
run "v38 features + desktop/phone" python3 qa60.py file://$H . $O
run "Lab: rankings, IQ, playoffs" python3 t80.py file://$H $O
run "Survivor eligibility, pools, privacy" python3 t81.py file://$H $O
run "header states, WP history, stable odds" python3 t82.py file://$H $O
run "refresh cadence, backoff, errors, calibration" python3 t83.py file://$H $O
run "scoring, exposure, import matching" python3 t84.py file://$H $O
run "mobile: desktop parity, light, storage, polling, onboarding" python3 t72.py file://$H file://${BASE:-$H} $O
run "mobile Survivor week menu" python3 tab_styles.py file://$H
run "new sheet layouts: Survivor Config/Entries/Picks/Results, Pick'em WM_*" python3 t90.py file://$H $O
run "ideal lineup (secret view)" python3 t91.py file://$H $O
run "touch interactions" python3 t70.py file://$H
run "v42: trade partners, power movement, Edge pickups, Survivor portfolio, Radar pregame, 6 tabs" python3 t92.py file://$H $O
run "v43 mobile: slot pills, full names, Lab strip, one Trades module" python3 t93.py file://$H $O
run "v44: live results, Trades board, Survivor, movable modules, Replay" python3 t94.py file://$H $O
run "v45: trade rows (AVG, per-manager bars, GIVE/GET, warnings)" python3 t95.py file://$H $O
run "v46/v47: trade polish + built-in nicknames with device overrides" python3 t96.py file://$H $O
