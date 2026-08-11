# Roadmap - PAS Project

## Phase 1: Data Pipeline [COMPLETED]
- [x] Create process_session.py script
- [x] Re-encode AV1 video to H.264
- [x] Extract frames from video
- [x] Extract motor states from parquet
- [x] Create frame_metadata.json structure

## Phase 2: Annotation [IN PROGRESS]
- [x] Create annotation tool (annotate_gripper.py)
- [x] Create verification tool (verify_annotations.py)
- [ ] Mark gripper edge pixel on first frame per episode
- [ ] Interpolate/track pixel across all frames
- [ ] Validate pixel annotations

## Phase 3: Model Training
- [ ] Design neural network (pixel → motor)
- [ ] Prepare training data from frame_metadata.json
- [ ] Train model
- [ ] Evaluate on test episodes

## Phase 4: Inference
- [ ] Load trained model
- [ ] Run on test video
- [ ] Visualize predictions

## Session Processing

To process a new recording:
```bash
conda run -n lerobot python ~/Desktop/pas/scripts/process_session.py <dataset_name>
```

Example:
```bash
conda run -n lerobot python ~/Desktop/pas/scripts/process_session.py orange-pick-place_both_cameras_20260803_193834
```

## Current Status
**Working on**: Phase 2 - Annotation
**Next step**: Build annotation tool for gripper pixel marking
