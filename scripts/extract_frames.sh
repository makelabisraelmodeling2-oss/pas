#!/usr/bin/env bash
# Extract frames from video
set -euo pipefail

VIDEO="/home/makelab/Desktop/pas/videos/front_h264.mp4"
OUTPUT_DIR="/home/makelab/Desktop/pas/frames"

mkdir -p "$OUTPUT_DIR"

echo "Extracting frames from: $VIDEO"
echo "Output directory: $OUTPUT_DIR"

ffmpeg -i "$VIDEO" \
    -vsync 0 \
    -q:v 2 \
    "${OUTPUT_DIR}/frame_%05d.png"

echo "Done! Extracted $(ls -1 $OUTPUT_DIR/*.png 2>/dev/null | wc -l) frames"
