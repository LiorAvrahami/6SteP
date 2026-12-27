#!/bin/bash
# Pictures of the Android app, taken on an emulator: the launcher, the list of courses, every course's launcher and
# explore page, a dance floor, and the course still chosen after a restart. Run by .github/workflows/look.yml with an
# emulator running:  bash tools/look_android.sh APK FOLDER
# Writes 01_….png … and crashes.txt (empty when nothing crashed). Fails when something to tap is not there.
set -eo pipefail
APK=$1; OUT=$2; APP=org.lior.sixstep
mkdir -p "$OUT"

shot() { sleep "${2:-1}"; adb exec-out screencap -p > "$OUT/$1.png"; echo "picture $1"; }

# tap a view by its id ("id:course") or its text ("text:Charleston")
tap() {
  for try in 1 2 3; do
    adb shell uiautomator dump /sdcard/window.xml > /dev/null 2>&1 || true
    adb exec-out cat /sdcard/window.xml > /tmp/window.xml || true
    at=$(python3 - "$1" "$APP" <<'PY' || true
import re, sys, xml.etree.ElementTree as E
kind, what = sys.argv[1].split(':', 1)
for n in E.parse('/tmp/window.xml').iter('node'):
    if (n.get('resource-id') == f'{sys.argv[2]}:id/{what}') if kind == 'id' else (n.get('text') == what):
        a, b, c, d = map(int, re.findall(r'\d+', n.get('bounds'))); print((a + c) // 2, (b + d) // 2); break
PY
)
    if [ -n "$at" ]; then adb shell input tap $at; echo "tapped $1 at $at"; return 0; fi
    sleep 2
  done
  echo "nothing to tap: $1"; adb exec-out screencap -p > "$OUT/99_missing.png"; exit 1
}
# swipe the list up until a text is on the screen
scroll_to() {
  for i in $(seq 1 25); do
    adb shell uiautomator dump /sdcard/window.xml > /dev/null 2>&1 || true
    if adb exec-out cat /sdcard/window.xml | grep -q "text=\"${1#text:}\""; then echo "found ${1#text:}"; sleep 1; return 0; fi
    adb shell input swipe 1300 850 1300 500 500; sleep 0.4
  done
  echo "not in the list: $1"
}
back() { adb shell input keyevent KEYCODE_BACK; sleep 1; }
start() { adb shell am start -W -n $APP/.MainActivity > /dev/null; }

adb install -r "$APK"
adb shell settings put system font_scale 1.1      # as on the user's phone
adb shell settings put secure immersive_mode_confirmations confirmed   # else the system's "Viewing full screen" lies over the dance floor and takes the first back
adb logcat -c || true
start; shot 01_launcher 5
tap id:course; shot 02_courses
tap text:Charleston; shot 03_charleston 2
tap id:explore; shot 04_charleston_explore 3
adb shell input swipe 1300 900 1300 250 400; adb shell input swipe 1300 900 1300 250 400; shot 05_charleston_explore_further 2
back; tap id:gear; shot 05_settings; tap id:lead4; shot 05_settings_four_beats; tap id:lead2; back
tap id:daily; shot 06_charleston_floor 7
# the way into the next part after a swipe (two steps in place, with the part's name over them), three times over: the emulator draws so slowly that
# not every swipe is taken as one (the finger seems to rest before it lifts; seen on 2026-12-26, only the first was)
for k in 1 2 3; do adb shell input swipe 1700 700 700 700 150; for i in 1 2 3; do shot "06_charleston_swipe_${k}_$i" 0.1; done; done
back; tap id:logo; tap "text:Lindy Hop course 2"; shot 07_course_2 2
tap id:explore; shot 08_course_2_explore 3
adb shell am force-stop $APP; start; shot 09_after_a_restart 4
tap id:course; tap "text:Lindy Hop"; tap id:explore; shot 10_lindy_explore 3
scroll_to "text:Building Blocks"; tap "text:Building Blocks"; sleep 1; scroll_to "text:Triple Step"; shot 10_lindy_explore_blocks
# the two hard cases of the explore page: a very large system text, and a narrow phone (640 dp) with the longest version button
adb shell settings put system font_scale 2.0
adb shell am force-stop $APP; start; sleep 3; tap id:course; tap text:Charleston; shot 11_large_text 2
tap id:explore; sleep 2; scroll_to "text:Boogie Back Forward"; shot 12_large_text_explore
adb shell settings put system font_scale 1.0; adb shell wm density 600
adb shell am force-stop $APP; start; shot 13_narrow 4
tap id:explore; sleep 2; scroll_to "text:Kick Throughs"; shot 14_narrow_explore
adb shell wm density reset
adb logcat -d -b crash > "$OUT/crashes.txt" || true
grep -q "$APP" "$OUT/crashes.txt" && { echo "the app crashed:"; grep -m 30 "" "$OUT/crashes.txt"; exit 1; }
echo "no crash"
