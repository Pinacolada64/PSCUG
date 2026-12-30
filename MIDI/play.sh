#!/bin/bash
# play.sh -- play midi.prg from an on-screen piano.
#
# Starts VICE with two SID chips and a Datel MIDI cartridge, boots midi.prg,
# opens the virtual keyboard VMPK and connects it to VICE.  Closing VICE also
# closes the VMPK that this script opened.
#
# usage: play.sh [song.mid ...] [program.prg]
#   Songs are sent to VICE once midi.prg is up; play along in VMPK, or press
#   Ctrl-C to quit.  To send one to a VICE that is already running:
#       aplaymidi -p VICE song.mid
#   BOOT_SECS=20 play.sh song.mid   wait longer before the song (default 12)
#   VICE=/path/to/x64sc play.sh     another VICE (it needs MIDI support)
#   SID2_ADDR=0xd420 play.sh        second SID: 0xdf00 (default), 0xd420, 0xd500
#       midi.prg looks at $DF00 first, and with no SID there it now and then
#       takes bus noise for one (half the notes are then silent)
#   KEYBOARD=other-app play.sh      another ALSA MIDI keyboard than vmpk
set -euo pipefail

VICE="${VICE:-x64sc}"
KEYBOARD="${KEYBOARD:-vmpk}"
SID2_ADDR="${SID2_ADDR:-0xdf00}"
# VMPK's settings for this script (its default MIDI output isn't always ALSA,
# and its lowest octave is below midi.prg's keyboard); delete to start over;
# your normal VMPK settings are not touched.
VMPK_CONF="${XDG_CONFIG_HOME:-$HOME/.config}/midi-prg/vmpk.conf"
BOOT_SECS="${BOOT_SECS:-12}"         # midi.prg is ready about 9 s after VICE starts
PRG="$(dirname "$(readlink -f "$0")")/midi.prg"
SONGS=()
for arg in "$@"; do
    case "${arg,,}" in
        *.mid|*.midi) SONGS+=("$arg") ;;
        *)            PRG="$arg" ;;
    esac
done

die() { echo "play.sh: $*" >&2; exit 1; }
[ -f "$PRG" ] || die "no program $PRG"
for song in "${SONGS[@]}"; do [ -f "$song" ] || die "no song $song"; done
command -v aconnect >/dev/null && command -v aplaymidi >/dev/null || die "needs aconnect and aplaymidi (sudo apt install alsa-utils)"
command -v "$VICE" >/dev/null || die "no VICE at '$VICE' (set VICE=/path/to/x64sc)"
command -v "$KEYBOARD" >/dev/null || die "needs $KEYBOARD (for VMPK: sudo apt install vmpk)"
# (a here-string, not a pipe: grep -q closing a pipe early trips pipefail)
grep -q -- '^-miditype' <<<"$("$VICE" -help 2>&1)" ||
    die "$VICE was built without MIDI (configure it with --enable-midi)"

VPID=""; KPID=""; SPID=""
cleanup() {
    [ -z "$SPID" ] || kill "$SPID" 2>/dev/null || true
    [ -z "$KPID" ] || kill "$KPID" 2>/dev/null || true
    [ -z "$VPID" ] || kill "$VPID" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# First ALSA port ("client:port") of a process.  $1: -i for ports that send,
# -o for ports that receive; $2: process id.  Going by process id rather than
# name keeps this right when another VICE is open.
midi_port() {
    aconnect "$1" | awk -v pid="$2" '
        /^client/ { split($2, c, ":"); mine = ($0 ~ ("pid=" pid "[],]")); next }
        mine && !found && $1 ~ /^[0-9]+$/ { print c[1] ":" $1; found = 1 }'
}

# Wait up to 15 s for a process's port; prints it, or fails.
wait_port() {
    local port
    for _ in {1..60}; do
        port=$(midi_port "$1" "$2")
        if [ -n "$port" ]; then echo "$port"; return 0; fi
        kill -0 "$2" 2>/dev/null || return 1
        sleep 0.25
    done
    return 1
}

# +saveres: these settings are for this run only, your saved ones stay as is.
# -autostartprgmode 1 puts the program straight into memory: the other ways need
# a drive 8, and VICE quits if your saved settings have none.
"$VICE" +saveres -midi -miditype 2 -sidextra 1 -sid2address "$SID2_ADDR" \
    -soundoutput 2 -autostartprgmode 1 -autostart "$PRG" >/dev/null 2>&1 &
VPID=$!
VSTART=$SECONDS
VPORT=$(wait_port -o "$VPID") || die "VICE did not open a MIDI port"

KEYBOARD_ARGS=()
if [ "$(basename "$KEYBOARD")" = vmpk ]; then
    if [ ! -f "$VMPK_CONF" ]; then
        mkdir -p "$(dirname "$VMPK_CONF")"
        # base octave 2: VMPK's first key is C2, the first key midi.prg shows
        printf '%s\n' '[Connections]' OutputDriver=ALSA '[Preferences]' BaseOctave=2 > "$VMPK_CONF"
    fi
    KEYBOARD_ARGS=(-f "$VMPK_CONF")
fi
"$KEYBOARD" "${KEYBOARD_ARGS[@]}" >/dev/null 2>&1 &
KPID=$!
if KPORT=$(wait_port -i "$KPID"); then
    # VMPK connects itself to the first MIDI port it finds, maybe another VICE:
    # give it a moment to do so, then keep only the connection to ours
    sleep 1
    for other in $(aconnect -l | awk -v port="$KPORT" '
            /^client/ { split($2, c, ":"); next }
            /Connecting To:/ { if (p == port) { sub(/.*To: */, ""); gsub(/\[[^]]*\]|,/, " "); print }; next }
            $1 ~ /^[0-9]+$/ { p = c[1] ":" $1 }'); do
        [ "$other" = "$VPORT" ] || aconnect -d "$KPORT" "$other" || true
    done
    # aconnect also fails when the two are already connected, which is fine
    aconnect "$KPORT" "$VPORT" 2>/dev/null ||
        grep -q "Connecting To:.* $VPORT" <<<"$(aconnect -l)" ||
        die "could not connect $KEYBOARD ($KPORT) to VICE ($VPORT)"
    echo "$KEYBOARD ($KPORT) -> VICE ($VPORT), SIDs at \$D400 and \$${SID2_ADDR#0x}"
else
    echo "play.sh: $KEYBOARD has no ALSA MIDI output to connect. In VMPK, choose" >&2
    echo "  Edit > MIDI Connections, set the MIDI OUT driver to ALSA and pick VICE" >&2
fi
echo "Play in the $KEYBOARD window; close VICE to quit."

if [ ${#SONGS[@]} -gt 0 ]; then
    left=$(( BOOT_SECS - (SECONDS - VSTART) ))
    if [ "$left" -gt 0 ]; then sleep "$left"; fi
    for song in "${SONGS[@]}"; do
        kill -0 "$VPID" 2>/dev/null || break
        echo "Playing $song"
        aplaymidi -p "$VPORT" "$song" &
        SPID=$!
        wait -n "$SPID" "$VPID" || true      # the song ends, or VICE is closed
        kill "$SPID" 2>/dev/null || true
        SPID=""
    done
    echo "Done playing."
fi

wait "$VPID" || true
VPID=""
