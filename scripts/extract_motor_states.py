#!/usr/bin/env python3
"""Extract motor states from parquet file and map to video frames."""

import pandas as pd
import json
from pathlib import Path

# Paths
DATASET_DIR = Path("/home/makelab/.cache/huggingface/lerobot/makelab/orange-pick-place_both_cameras_20260803_193834")
PARQUET_FILE = DATASET_DIR / "data" / "chunk-000" / "file-000.parquet"
EPISODES_FILE = DATASET_DIR / "meta" / "episodes" / "chunk-000" / "file-000.parquet"
OUTPUT_DIR = Path("/home/makelab/Desktop/pas/data")

def main():
    # Load data
    print("Loading motor states from parquet...")
    df = pd.read_parquet(PARQUET_FILE)
    episodes_df = pd.read_parquet(EPISODES_FILE)
    
    print(f"Total frames: {len(df)}")
    print(f"Total episodes: {len(episodes_df)}")
    
    # Motor state columns
    motor_cols = [
        "shoulder_pan.pos",
        "shoulder_lift.pos", 
        "elbow_flex.pos",
        "wrist_flex.pos",
        "wrist_roll.pos",
        "gripper.pos"
    ]
    
    # Extract motor states for each frame
    motor_states = []
    for idx, row in df.iterrows():
        state = row["observation.state"]
        motor_states.append({
            "frame_index": int(row["frame_index"]),
            "episode_index": int(row["episode_index"]),
            "timestamp": float(row["timestamp"]),
            "motors": {
                col: float(val) for col, val in zip(motor_cols, state)
            }
        })
    
    # Save to JSON
    output_file = OUTPUT_DIR / "motor_states.json"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, "w") as f:
        json.dump(motor_states, f, indent=2)
    
    print(f"Saved motor states to: {output_file}")
    
    # Print episode boundaries
    print("\nEpisode boundaries:")
    for _, ep in episodes_df.iterrows():
        ep_idx = int(ep["episode_index"])
        ep_len = int(ep["length"])
        print(f"  Episode {ep_idx}: {ep_len} frames")
    
    # Create episode mapping (frame ranges)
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
    
    ranges_file = OUTPUT_DIR / "episode_ranges.json"
    with open(ranges_file, "w") as f:
        json.dump(episode_ranges, f, indent=2)
    
    print(f"Saved episode ranges to: {ranges_file}")

if __name__ == "__main__":
    main()
