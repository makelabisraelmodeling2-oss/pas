# Agent Rules - PAS Project

## Project Context
Train a simplified IK model to map pixel positions to robot joint positions for SO-101 arms (blind ACT).

## Workflow
```
Record → Cache → Process → Session → Annotate → Train
```

1. **Record**: LeRobot saves to `~/.cache/huggingface/lerobot/makelab/`
2. **Process**: Run `process_session.py` to create session
3. **Annotate**: Mark gripper pixel in `frame_metadata.json`
4. **Train**: Use annotations to train IK model

## Key Locations
- **LeRobot cache**: `~/.cache/huggingface/lerobot/makelab/`
- **Pas project**: `~/Desktop/pas/`
- **Sessions**: `~/Desktop/pas/sessions/{dataset_name}/`

## Processing a New Session

```bash
# From cache to session
conda run -n lerobot python ~/Desktop/pas/scripts/process_session.py <dataset_name>
```

This creates:
- `video_h264.mp4` - H.264 encoded video (double-click playable)
- `frames/` - Extracted PNG frames
- `motor_states.json` - Motor positions per frame
- `frame_metadata.json` - Combined pixel + motor data

## Annotating Frames

```bash
# Launch annotation tool
python ~/Desktop/pas/scripts/annotate_gripper.py [session_name]

# Verify annotations (create video)
python ~/Desktop/pas/scripts/verify_annotations.py [session_name]
```

Controls in annotation tool:
- Click: Mark gripper edge pixel
- n/p: Next/previous frame
- e: Jump to next episode
- s: Save annotations
- q: Quit

## Naming Conventions
- **Datasets**: `{task}_{date}_{time}` (LeRobot convention)
- **Frames**: `frame_00001.png` to `frame_NNNNN.png`
- **Metadata**: JSON format with pixel coordinates + motor states

## Motor State Format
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

## Frame Metadata Format
```json
{
  "frame_file": "frame_00001.png",
  "frame_index": 0,
  "episode_index": 0,
  "timestamp": 0.033,
  "motors": {...},
  "gripper_pixel": {"x": 320, "y": 240}  // To be annotated
}
```

## Video Processing Rules
- Re-encode AV1 to H.264 for compatibility
- Use `-crf 23` for good quality/size balance
- Extract frames at original resolution (640x480)
