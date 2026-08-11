#!/usr/bin/env python3
"""
Process a LeRobot dataset session.
1. Re-encode video to H.264 (if needed)
2. Extract frames
3. Extract motor states
4. Create frame metadata with pixel + motor state
"""

import subprocess
import json
import os
from pathlib import Path
import pandas as pd

# LeRobot cache base
CACHE_BASE = Path.home() / ".cache" / "huggingface" / "lerobot" / "makelab"
PAS_BASE = Path.home() / "Desktop" / "pas"


def find_dataset(dataset_name):
    """Find dataset in LeRobot cache."""
    dataset_path = CACHE_BASE / dataset_name
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")
    return dataset_path


def reencode_video(input_path, output_path):
    """Re-encode AV1 to H.264."""
    if output_path.exists():
        print(f"  H.264 already exists: {output_path}")
        return
    
    print(f"  Re-encoding to H.264...")
    cmd = [
        "ffmpeg", "-i", str(input_path),
        "-c:v", "libx264", "-crf", "23", "-preset", "medium",
        "-pix_fmt", "yuv420p", "-y", str(output_path)
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def extract_frames(video_path, output_dir):
    """Extract frames from video."""
    frame_files = list(output_dir.glob("frame_*.png"))
    if len(frame_files) > 0:
        print(f"  Frames already extracted ({len(frame_files)} frames)")
        return
    
    print(f"  Extracting frames...")
    cmd = [
        "ffmpeg", "-i", str(video_path),
        "-vsync", "0", "-q:v", "2",
        str(output_dir / "frame_%05d.png")
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def extract_motor_states(cache_dir, output_path):
    """Extract motor states from parquet."""
    if output_path.exists():
        print(f"  Motor states already extracted")
        return
    
    print(f"  Extracting motor states...")
    parquet_file = cache_dir / "data" / "chunk-000" / "file-000.parquet"
    episodes_file = cache_dir / "meta" / "episodes" / "chunk-000" / "file-000.parquet"
    
    df = pd.read_parquet(parquet_file)
    episodes_df = pd.read_parquet(episodes_file)
    
    motor_cols = [
        "shoulder_pan.pos", "shoulder_lift.pos", "elbow_flex.pos",
        "wrist_flex.pos", "wrist_roll.pos", "gripper.pos"
    ]
    
    # Build motor states list
    motor_states = []
    for _, row in df.iterrows():
        state = row["observation.state"]
        motor_states.append({
            "frame_index": int(row["frame_index"]),
            "episode_index": int(row["episode_index"]),
            "timestamp": float(row["timestamp"]),
            "motors": {col: float(val) for col, val in zip(motor_cols, state)}
        })
    
    # Build episode ranges
    episode_ranges = []
    start = 0
    for _, ep in episodes_df.iterrows():
        ep_len = int(ep["length"])
        episode_ranges.append({
            "episode_index": int(ep["episode_index"]),
            "start_frame": start,
            "end_frame": start + ep_len - 1,
            "length": ep_len
        })
        start += ep_len
    
    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump({
            "total_frames": len(motor_states),
            "fps": 30,
            "motor_columns": motor_cols,
            "motor_states": motor_states,
            "episode_ranges": episode_ranges
        }, f, indent=2)


def create_frame_metadata(session_dir):
    """Create frame metadata file with motor state per frame."""
    metadata_file = session_dir / "frame_metadata.json"
    if metadata_file.exists():
        print(f"  Frame metadata already exists")
        return
    
    print(f"  Creating frame metadata...")
    motor_file = session_dir / "motor_states.json"
    with open(motor_file) as f:
        motor_data = json.load(f)
    
    # Create per-frame metadata
    frames_dir = session_dir / "frames"
    frame_files = sorted(frames_dir.glob("frame_*.png"))
    
    frame_metadata = []
    for i, frame_file in enumerate(frame_files):
        if i < len(motor_data["motor_states"]):
            ms = motor_data["motor_states"][i]
            frame_metadata.append({
                "frame_file": frame_file.name,
                "frame_index": ms["frame_index"],
                "episode_index": ms["episode_index"],
                "timestamp": ms["timestamp"],
                "motors": ms["motors"],
                "gripper_pixel": None  # To be annotated
            })
    
    with open(metadata_file, "w") as f:
        json.dump(frame_metadata, f, indent=2)
    
    print(f"  Created metadata for {len(frame_metadata)} frames")


def main(dataset_name):
    """Process a single dataset session."""
    print(f"\n{'='*60}")
    print(f"Processing: {dataset_name}")
    print(f"{'='*60}")
    
    # Find dataset in cache
    cache_dir = find_dataset(dataset_name)
    print(f"Cache: {cache_dir}")
    
    # Create session directory
    session_dir = PAS_BASE / "sessions" / dataset_name
    session_dir.mkdir(parents=True, exist_ok=True)
    print(f"Session: {session_dir}")
    
    # Find video file
    video_file = cache_dir / "videos" / "observation.images.front" / "chunk-000" / "file-000.mp4"
    if not video_file.exists():
        raise FileNotFoundError(f"Video not found: {video_file}")
    
    # Re-encode to H.264
    h264_file = session_dir / "video_h264.mp4"
    reencode_video(video_file, h264_file)
    
    # Extract frames
    frames_dir = session_dir / "frames"
    frames_dir.mkdir(exist_ok=True)
    extract_frames(h264_file, frames_dir)
    
    # Extract motor states
    motor_file = session_dir / "motor_states.json"
    extract_motor_states(cache_dir, motor_file)
    
    # Create frame metadata
    create_frame_metadata(session_dir)
    
    print(f"\nDone! Session ready at: {session_dir}")
    print(f"Next: Annotate gripper pixels in frame_metadata.json")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python process_session.py <dataset_name>")
        print("Example: python process_session.py orange-pick-place_both_cameras_20260803_193834")
        sys.exit(1)
    main(sys.argv[1])
