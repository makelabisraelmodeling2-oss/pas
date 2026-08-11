#!/usr/bin/env bash
# Re-encode AV1 video to H.264 for compatibility
set -euo pipefail

INPUT="/home/makelab/.cache/huggingface/lerobot/makelab/orange-pick-place_both_cameras_20260803_193834/videos/observation.images.front/chunk-000/file-000.mp4"
OUTPUT="/home/makelab/Desktop/pas/videos/front_h264.mp4"

echo "Re-encoding AV1 to H.264..."
echo "Input: $INPUT"
echo "Output: $OUTPUT"

ffmpeg -i "$INPUT" \
    -c:v libx264 \
    -crf 23 \
    -preset medium \
    -pix_fmt yuv420p \
    -y "$OUTPUT"

echo "Done! Output: $OUTPUT"
ffprobe -v error -show_entries stream=codec_name,duration -of default=noprint_wrappers=1 "$OUTPUT"
