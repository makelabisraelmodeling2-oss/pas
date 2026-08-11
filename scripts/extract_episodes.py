#!/usr/bin/env python3
"""Extract individual episodes from concatenated video."""

import subprocess
import json
from pathlib import Path

# Paths
VIDEO_FILE = Path("/home/makelab/Desktop/pas/videos/front_h264.mp4")
EPISODES_FILE = Path("/home/makelab/.cache/huggingface/lerobot/makelab/orange-pick-place_both_cameras_20260803_193834/meta/episodes/chunk-000/file-000.parquet")
OUTPUT_DIR = Path("/home/makelab/Desktop/pas/videos/episodes")

def extract_episode(video_path, output_path, start_time, duration):
    """Extract a single episode from video."""
    cmd = [
        "ffmpeg",
        "-ss", str(start_time),
        "-i", str(video_path),
        "-t", str(duration),
        "-c:v", "libx264",
        "-crf", "23",
        "-y",
        str(output_path)
    ]
    subprocess.run(cmd, check=True)

def main():
    import pandas as pd
    
    # Load episode metadata
    episodes_df = pd.read_parquet(EPISODES_FILE)
    
    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    fps = 30
    current_time = 0.0
    
    print("Extracting individual episodes...")
    
    for _, ep in episodes_df.iterrows():
        ep_idx = int(ep["episode_index"])
        ep_len = int(ep["length"])
        duration = ep_len / fps
        
        output_file = OUTPUT_DIR / f"episode_{ep_idx:03d}.mp4"
        
        print(f"Episode {ep_idx}: {current_time:.2f}s - {current_time + duration:.2f}s ({ep_len} frames)")
        
        extract_episode(VIDEO_FILE, output_file, current_time, duration)
        
        current_time += duration
    
    print(f"\nDone! Extracted {len(episodes_df)} episodes to: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
