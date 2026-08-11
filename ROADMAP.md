# Roadmap - PAS Project

## Phase 1: Data Pipeline ✅ COMPLETED
- [x] Process LeRobot recordings → sessions
- [x] Re-encode AV1 to H.264
- [x] Extract frames (4233 PNGs)
- [x] Extract motor states (6 DOF per frame)
- [x] Create frame_metadata.json structure

## Phase 2: Annotation Tool 🔄 IN PROGRESS
- [x] Web-based annotation UI
- [x] Auto-tracking via template matching
- [x] Manual fix capability (click to correct)
- [ ] Improve tracking accuracy (CSRT/KCF)
- [ ] Keyframe marking + interpolation

## Phase 3: Model Training ⏳ PENDING
- [ ] Design pixel→motor neural network
- [ ] Prepare training data
- [ ] Train model
- [ ] Evaluate on test episodes

## Phase 4: Inference ⏳ PENDING
- [ ] Load trained model
- [ ] Run on test video
- [ ] Visualize predictions
- [ ] Test zero-shot control

## Known Issues
- Template matching loses track on fast movements
- Need to try OpenCV CSRT/KCF trackers
- May need keyframe approach (mark every N frames)

## Next Session Priorities
1. Fix tracking (try CSRT tracker)
2. Test with different episodes
3. Start model architecture design
