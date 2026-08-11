#!/usr/bin/env python3
"""
Verify gripper annotations - create a video with marked pixels.
"""

import json
import cv2
from pathlib import Path
import sys

def create_annotation_video(session_dir, output_file=None):
    """Create video showing annotations on frames."""
    session_dir = Path(session_dir)
    
    # Load metadata
    with open(session_dir / "frame_metadata.json") as f:
        metadata = json.load(f)
    
    frames_dir = session_dir / "frames"
    
    if output_file is None:
        output_file = session_dir / "annotated_video.mp4"
    
    # Get first frame for dimensions
    first_frame = cv2.imread(str(frames_dir / metadata[0]["frame_file"]))
    h, w = first_frame.shape[:2]
    
    # Create video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_file), fourcc, 30, (w, h))
    
    print(f"Creating annotated video: {output_file}")
    print(f"Frames: {len(metadata)}")
    
    for i, item in enumerate(metadata):
        frame_path = frames_dir / item["frame_file"]
        img = cv2.imread(str(frame_path))
        
        if img is None:
            continue
        
        # Draw annotation
        if item.get("gripper_pixel") is not None:
            x, y = item["gripper_pixel"]["x"], item["gripper_pixel"]["y"]
            cv2.circle(img, (x, y), 8, (0, 255, 0), 2)
            cv2.circle(img, (x, y), 2, (0, 255, 0), -1)
        
        # Add info
        info = f"Frame {i} | Ep {item['episode_index']}"
        cv2.putText(img, info, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        out.write(img)
        
        if i % 100 == 0:
            print(f"  Processing frame {i}/{len(metadata)}")
    
    out.release()
    print(f"Done! Video saved to: {output_file}")
    return output_file


def main(session_name=None):
    """Verify annotations."""
    pas_dir = Path.home() / "Desktop" / "pas" / "sessions"
    
    if session_name:
        session_dir = pas_dir / session_name
    else:
        # List available sessions
        sessions = list(pas_dir.iterdir())
        sessions = [s for s in sessions if s.is_dir()]
        
        if not sessions:
            print("No sessions found.")
            return
        
        print("\nAvailable sessions:")
        for i, s in enumerate(sessions):
            print(f"  {i+1}. {s.name}")
        
        choice = input("\nSelect session: ").strip()
        
        if choice.isdigit():
            session_dir = sessions[int(choice) - 1]
        else:
            session_dir = pas_dir / choice
    
    if not session_dir.exists():
        print(f"Session not found: {session_dir}")
        return
    
    # Check annotations exist
    metadata_file = session_dir / "frame_metadata.json"
    if not metadata_file.exists():
        print("No frame_metadata.json found. Run annotation first.")
        return
    
    with open(metadata_file) as f:
        metadata = json.load(f)
    
    annotated = sum(1 for m in metadata if m.get("gripper_pixel") is not None)
    print(f"\nAnnotations: {annotated}/{len(metadata)} frames")
    
    if annotated == 0:
        print("No annotations found. Run annotate_gripper.py first.")
        return
    
    # Create video
    create_annotation_video(session_dir)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        main()
