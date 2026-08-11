# PAS - Pixel-to-Action System

Recreation of the learn-robot project: https://paszea.github.io/learn-robot/

## Objective

Train a simplified inverse kinematics (IK) model that maps pixel positions in images to robot joint positions for SO-101 arms. This enables zero-shot control by specifying target pixel coordinates.

## Current Status

**Phase**: Data Pipeline + Annotation Tool (tracking needs tuning)
**Last Updated**: 2026-08-11

## What's Built

### 1. Data Processing Pipeline (`scripts/process_session.py`)
Processes LeRobot recordings into working sessions:
- Re-encodes AV1 video to H.264 (double-click playable)
- Extracts all frames as PNGs
- Extracts motor states from parquet (6 DOF per frame)
- Creates `frame_metadata.json` with pixel + motor state per frame

### 2. Web Annotation Tool (`server.py`)
Browser-based tool for marking gripper pixels:
- Click to mark gripper edge on any frame
- "Track All from Here" auto-tracks using template matching
- Arrow keys to navigate, click to fix errors
- Saves to `frame_metadata.json`

### 3. Directory Structure
```
pas/
├── server.py                 # Web annotation server
├── scripts/
│   ├── process_session.py    # Data processing pipeline
│   ├── track_gripper.py      # CLI tracking tool
│   ├── annotate_gripper.py   # OpenCV annotation tool
│   └── verify_annotations.py # Create verification video
├── sessions/
│   └── orange-pick-place_both_cameras_20260803_193834/
│       ├── video_h264.mp4        # Re-encoded video
│       ├── frames/               # 4233 PNG frames
│       ├── motor_states.json     # Motor positions
│       └── frame_metadata.json   # Pixel + motor data
├── logs/
│   └── activity_log.md       # Development history
├── README.md
├── ROADMAP.md
└── AGENTS.md
```

## Key Concepts (from learn-robot blog)

### What we're building
1. **Pixel-to-IK model**: Neural network mapping (x,y) pixel → 6 motor positions
2. **Blind ACT**: ACT model without image input (4x faster training)
3. **Zero-shot control**: Specify pixel, robot moves there

### Motor State (6 DOF)
```json
{
  "shoulder_pan.pos": 0.123,
  "shoulder_lift.pos": -0.456,
  "elbow_flex.pos": 0.789,
  "wrist_flex.pos": -0.123,
  "wrist_roll.pos": 0.456,
  "gripper.pos": 0.789
}
```

### Frame Metadata Format
```json
{
  "frame_file": "frame_00001.png",
  "frame_index": 0,
  "episode_index": 0,
  "timestamp": 0.033,
  "motors": {...},
  "gripper_pixel": {"x": 320, "y": 240}
}
```

## Usage

### Process a new recording
```bash
conda run -n lerobot python ~/Desktop/pas/scripts/process_session.py <dataset_name>
```

### Start annotation server
```bash
cd ~/Desktop/pas && conda run -n lerobot python server.py <session_name>
# Open http://localhost:8080
```

### Workflow
1. Mark gripper pixel on first frame
2. Click "Track All from Here"
3. Navigate with arrows to verify
4. Fix any errors by clicking
5. Save

## Known Issues

### Tracking accuracy
Template matching works but struggles with:
- Large movements between frames
- Occlusion (gripper hidden behind objects)
- Lighting changes
- Similar-looking objects nearby

**Solutions to try**:
- Use CSRT or KCF tracker from OpenCV
- Mark more keyframes (every N frames) and interpolate
- Use feature matching instead of template matching
- Consider optical flow for sub-pixel accuracy

### Next Steps
1. Improve tracking algorithm (try OpenCV CSRT/KCF)
2. Mark keyframes per episode and interpolate
3. Train pixel→motor neural network
4. Test on validation episodes
5. Deploy for zero-shot control

## Dataset Info

Session: `orange-pick-place_both_cameras_20260803_193834`
- 10 episodes, 30fps, 4233 total frames
- Two cameras: front (640x480) and side (640x480)
- Task: "pick the lego cube and place it in the bowl"

## References

- Blog: https://paszea.github.io/learn-robot/
- LeRobot: https://github.com/huggingface/lerobot
- Original paper: http://arxiv.org/abs/2403.19578 (keypoints for robot control)
