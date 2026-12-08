#!/bin/sh
# Run on the Raspberry Pi. Press Enter to shoot; enter q to finish.
set -eu

output_dir=${1:-"$PWD/m6-yolo-photos/pi"}
if ! command -v rpicam-still >/dev/null 2>&1; then
    echo "rpicam-still is unavailable on this Pi." >&2
    exit 2
fi

mkdir -p "$output_dir"
index=1
for existing in "$output_dir"/pi_*.jpg; do
    [ -e "$existing" ] || continue
    name=${existing##*/}
    number=${name#pi_}
    number=${number%.jpg}
    case "$number" in
        ''|*[!0-9]*) continue ;;
    esac
    number=$(printf '%s' "$number" | sed 's/^0*//')
    number=${number:-0}
    if [ "$number" -ge "$index" ]; then
        index=$((number + 1))
    fi
done

temporary=
trap 'if [ -n "$temporary" ]; then rm -f "$temporary"; fi' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

while :; do
    number=$(printf '%02d' "$index")
    photo="$output_dir/pi_${number}.jpg"
    if [ -e "$photo" ]; then
        echo "Photo already exists: $photo" >&2
        exit 1
    fi

    printf 'Arrange scene %s. Press Enter to shoot, or q then Enter to finish: ' "$number"
    IFS= read -r answer || break
    case "$answer" in
        q|Q) break ;;
        '') ;;
        *) echo "Press Enter to shoot, or enter q to finish."; continue ;;
    esac
    temporary=$(mktemp "$output_dir/.pi_${number}.XXXXXX.jpg")
    if ! rpicam-still --nopreview --timeout 1500 --width 1640 --height 1232 \
        --quality 90 --output "$temporary"; then
        echo "Capture failed; no photo saved." >&2
        exit 1
    fi
    if [ ! -s "$temporary" ]; then
        echo "Capture produced an empty file." >&2
        exit 1
    fi
    mv "$temporary" "$photo"
    temporary=
    printf 'Saved: %s\n' "$photo"
    index=$((index + 1))
done

printf 'Photos are in %s\n' "$output_dir"
