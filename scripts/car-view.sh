#!/bin/sh
# Shows the Android Auto screen in a window, using a phone connected over USB or Wi-Fi.
# On the phone first: Android Auto settings > three-dot menu > Start head unit server.
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
ADB="$SDK/platform-tools/adb"
# First ready device that isn't an emulator.
PHONE=$("$ADB" devices | awk '$2 == "device" && $1 !~ /^emulator-/ { print $1; exit }')
if [ -z "$PHONE" ]; then
    echo "No phone found. Connected devices:" >&2
    "$ADB" devices >&2
    exit 1
fi
"$ADB" -s "$PHONE" forward tcp:5277 tcp:5277 || exit 1
# libc++ was unpacked here because it isn't installed system-wide.
export LD_LIBRARY_PATH="$HOME/.local/opt/dhu-libs"
cd "$SDK/extras/google/auto" && exec ./desktop-head-unit "$@"
