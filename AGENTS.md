# Agent Rules - PAS Project

## Project Context
Train simplified IK model: pixel (x,y) → motor positions (6 DOF) for SO-101 arms.
Based on: https://paszea.github.io/learn-robot/

## Quick Start
```bash
# Process new recording
conda run -n lerobot python ~/Desktop/pas/scripts/process_session.py <dataset_name>

# Start annotation server
cd ~/Desktop/pas && conda run -n lerobot python server.py <session_name>
# Open http://localhost:8080
```

## Directory Structure
- **Cache**: `~/.cache/huggingface/lerobot/makelab/` (LeRobot recordings)
- **Sessions**: `~/Desktop/pas/sessions/{dataset_name}/`
- **Scripts**: `~/Desktop/pas/scripts/`
- **Server**: `~/Desktop/pas/server.py`

## Key Files
- `server.py` - Web annotation tool (main UI)
- `scripts/process_session.py` - Data processing pipeline
- `sessions/*/frame_metadata.json` - Pixel + motor data per frame
- `sessions/*/motor_states.json` - Raw motor positions
- `sessions/*/frames/` - Extracted PNG frames

## Frame Metadata Format
```json
{
  "frame_file": "frame_00001.png",
  "frame_index": 0,
  "episode_index": 0,
  "timestamp": 0.033,
  "motors": {
    "shoulder_pan.pos": 0.123,
    "shoulder_lift.pos": -0.456,
    "elbow_flex.pos": 0.789,
    "wrist_flex.pos": -0.123,
    "wrist_roll.pos": 0.456,
    "gripper.pos": 0.789
  },
  "gripper_pixel": {"x": 320, "y": 240}
}
```

## Conventions
- Use `conda run -n lerobot` for Python commands
- Videos re-encoded to H.264 for compatibility
- Server runs on port 8080 (reuse_address enabled)
- Git commits: descriptive messages, no secrets

## Known Issues
- Template matching loses track on fast movements
- Server dies if port not freed first: `fuser -k 8080/tcp`
- Large JSON responses (4233 frames) - API works fine

## Next Steps
1. Improve tracking: try OpenCSRT/KCF tracker
2. Mark keyframes per episode, interpolate between
3. Design neural network: pixel → motor positions
4. Train on annotated data
5. Test inference on new episodes
