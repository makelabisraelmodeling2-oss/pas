# Agent Rules - PAS Project

## Project Context
This project recreates the learn-robot work: training a simplified IK model to map pixel positions to robot joint positions for SO-101 arms.

## Key Files & Locations
- Dataset: `/home/makelab/.cache/huggingface/lerobot/makelab/orange-pick-place_both_cameras_20260803_193834/`
- Video: `videos/observation.images.front/chunk-000/file-000.mp4` (AV1, 141s, 4233 frames)
- Motor data: `data/chunk-000/file-000.parquet`
- Episode metadata: `meta/episodes/chunk-000/file-000.parquet`

## Dataset Structure
- 10 episodes concatenated into single video
- Episode lengths: [550, 452, 441, 399, 495, 229, 365, 469, 435, 398] frames
- Total: 4233 frames at 30fps
- Motor states: 6 DOF (shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll, gripper)

## Conventions
- Use `conda run -n lerobot` for Python commands
- Re-encode videos to H.264 before processing
- Store frames as PNG in `frames/` directory
- Store annotations as JSON in `data/` directory
- Log all agent activities in `logs/` directory

## Task Tracking
- Update `ROADMAP.md` when starting/completing tasks
- Mark current task as `[IN PROGRESS]`
- Add notes about discoveries or issues

## Video Processing Rules
- Always re-encode AV1 to H.264 before frame extraction
- Use ffmpeg with `-c:v libx264 -crf 23` for good quality/size balance
- Extract frames at original resolution (640x480)
- Name frames as `episode_{ep:03d}_frame_{frame:05d}.png`

## Motor State Extraction
- Read parquet files using pandas
- Motor state keys: `observation.state`
- Episode boundaries defined in episode metadata
