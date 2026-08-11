# Roadmap - PAS Project

## Phase 1: Data Preparation [IN PROGRESS]
- [x] Set up directory structure
- [x] Understand dataset structure (10 episodes, concatenated video)
- [ ] Re-encode videos to H.264 for compatibility
- [ ] Extract individual episodes from concatenated video
- [ ] Extract frames from each episode
- [ ] Extract motor states from parquet files

## Phase 2: Annotation
- [ ] Create annotation tool/script for pixel marking
- [ ] Mark gripper edge pixel on first frame of each episode
- [ ] Mark gripper edge pixel on all frames (or keyframes)
- [ ] Validate pixel annotations

## Phase 3: Model Training
- [ ] Design neural network architecture (pixel → motor)
- [ ] Prepare training data (pixel coords + motor states)
- [ ] Train model on annotated data
- [ ] Evaluate accuracy on held-out episodes

## Phase 4: Inference & Testing
- [ ] Load trained model
- [ ] Run inference on test videos
- [ ] Visualize predictions vs actual motor positions
- [ ] Test zero-shot control (if hardware available)

## Current Status
**Working on**: Phase 1 - Data Preparation
**Next step**: Re-encode videos and extract frames

## Notes
- Episode lengths vary: 229-550 frames per episode
- Total: 4233 frames across 10 episodes
- Video codec is AV1 (needs re-encoding for compatibility)
