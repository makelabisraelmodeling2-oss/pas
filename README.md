# PAS - Pixel-to-Action System

Recreation of the learn-robot project: https://paszea.github.io/learn-robot/

## Objective

Train a simplified inverse kinematics (IK) model that maps pixel positions in images to robot joint positions. This enables:
- Zero-shot control by specifying target pixel coordinates
- Gripper tracking across video frames
- Motor state prediction from visual input

## Dataset

Source: `makelab/orange-pick-place_both_cameras_20260803_193834`
- 10 episodes, 30fps, 4233 total frames
- Two cameras: front (640x480) and side (640x480)
- 6 DOF: shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll, gripper

## Directory Structure

```
pas/
├── videos/          # Raw MP4 files (re-encoded to H.264)
├── frames/          # Extracted frames as PNG
├── data/            # Motor states + pixel annotations (JSON/CSV)
├── scripts/         # Processing and training scripts
├── models/          # Trained IK models
└── logs/            # Agent activity logs
```

## Workflow

1. Extract frames from video episodes
2. Annotate gripper edge pixel coordinates on each frame
3. Extract corresponding motor states from parquet data
4. Train neural network: pixel (x,y) → motor positions (6 DOF)
5. Evaluate on test episodes
