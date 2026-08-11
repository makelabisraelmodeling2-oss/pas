# PAS - Pixel-to-Action System

Recreation of the learn-robot project: https://paszea.github.io/learn-robot/

## Objective

Train a simplified inverse kinematics (IK) model that maps pixel positions in images to robot joint positions. This enables zero-shot control by specifying target pixel coordinates.

## Workflow

```
Record (LeRobot) → Cache (~/.cache/huggingface/lerobot/makelab/) → Process (pas/scripts/) → Session (pas/sessions/)
```

1. Record dataset with LeRobot → saved to cache
2. Run `process_session.py` to extract frames + motor states
3. Annotate gripper edge pixel on each frame
4. Train blind ACT model: pixel (x,y) → motor positions (6 DOF)

## Directory Structure

```
pas/
├── scripts/           # Reusable processing scripts
│   └── process_session.py  # Main pipeline script
├── sessions/          # Working data per recording
│   └── {dataset_name}/
│       ├── video_h264.mp4      # Re-encoded video
│       ├── frames/             # Extracted PNG frames
│       ├── motor_states.json   # Motor positions per frame
│       └── frame_metadata.json # Combined: pixel + motor state
└── models/            # Trained IK models
```

## Key Files

- **Source**: `~/.cache/huggingface/lerobot/makelab/{dataset_name}/`
- **Session**: `~/Desktop/pas/sessions/{dataset_name}/`
- **Metadata**: `frame_metadata.json` - pixel + motor state per frame

## Dataset Naming

LeRobot datasets follow: `{task}_{date}_{time}`
Example: `orange-pick-place_both_cameras_20260803_193834`
