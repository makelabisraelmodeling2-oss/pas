#!/usr/bin/env python3
"""
Gripper Pixel Annotation Tool
Mark the gripper edge pixel on each frame.
"""

import json
import cv2
import numpy as np
from pathlib import Path
import sys

class GripperAnnotator:
    def __init__(self, session_dir):
        self.session_dir = Path(session_dir)
        self.metadata_file = self.session_dir / "frame_metadata.json"
        self.frames_dir = self.session_dir / "frames"
        
        # Load metadata
        with open(self.metadata_file) as f:
            self.metadata = json.load(f)
        
        self.current_idx = 0
        self.window_name = "Gripper Annotation - Click on gripper edge, [n]ext, [p]rev, [s]ave, [q]uit"
        
    def show_frame(self):
        """Display current frame with annotations."""
        item = self.metadata[self.current_idx]
        frame_path = self.frames_dir / item["frame_file"]
        
        img = cv2.imread(str(frame_path))
        if img is None:
            print(f"Error loading: {frame_path}")
            return
        
        # Draw existing annotation
        if item.get("gripper_pixel") is not None:
            x, y = item["gripper_pixel"]["x"], item["gripper_pixel"]["y"]
            cv2.circle(img, (x, y), 8, (0, 255, 0), 2)
            cv2.circle(img, (x, y), 2, (0, 255, 0), -1)
        
        # Add info text
        info = f"Frame {self.current_idx}/{len(self.metadata)-1} | Ep {item['episode_index']} | {item['frame_file']}"
        cv2.putText(img, info, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        motor_info = f"Gripper: {item['motors']['gripper.pos']:.3f}"
        cv2.putText(img, motor_info, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        cv2.imshow(self.window_name, img)
    
    def mouse_callback(self, event, x, y, flags, param):
        """Handle mouse clicks."""
        if event == cv2.EVENT_LBUTTONDOWN:
            self.metadata[self.current_idx]["gripper_pixel"] = {"x": int(x), "y": int(y)}
            print(f"  Marked pixel: ({x}, {y})")
            self.show_frame()
    
    def save(self):
        """Save annotations."""
        with open(self.metadata_file, "w") as f:
            json.dump(self.metadata, f, indent=2)
        
        # Count annotated
        annotated = sum(1 for m in self.metadata if m.get("gripper_pixel") is not None)
        print(f"Saved! {annotated}/{len(self.metadata)} frames annotated")
    
    def run(self):
        """Main annotation loop."""
        print(f"\nGripper Annotation Tool")
        print(f"Session: {self.session_dir}")
        print(f"Frames: {len(self.metadata)}")
        print(f"\nControls:")
        print(f"  Click    - Mark gripper edge pixel")
        print(f"  [n]      - Next frame")
        print(f"  [p]      - Previous frame")
        print(f"  [e]      - Jump to episode start")
        print(f"  [s]      - Save annotations")
        print(f"  [q]      - Quit")
        print()
        
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(self.window_name, self.mouse_callback)
        
        while True:
            self.show_frame()
            key = cv2.waitKey(0) & 0xFF
            
            if key == ord('q'):
                self.save()
                break
            elif key == ord('n'):
                self.current_idx = min(self.current_idx + 1, len(self.metadata) - 1)
            elif key == ord('p'):
                self.current_idx = max(self.current_idx - 1, 0)
            elif key == ord('s'):
                self.save()
            elif key == ord('e'):
                # Jump to next episode
                current_ep = self.metadata[self.current_idx]["episode_index"]
                for i in range(self.current_idx + 1, len(self.metadata)):
                    if self.metadata[i]["episode_index"] != current_ep:
                        self.current_idx = i
                        break
        
        cv2.destroyAllWindows()


def main(session_name=None):
    """Run annotation tool."""
    pas_dir = Path.home() / "Desktop" / "pas" / "sessions"
    
    if session_name:
        session_dir = pas_dir / session_name
    else:
        # List available sessions
        sessions = list(pas_dir.iterdir())
        sessions = [s for s in sessions if s.is_dir()]
        
        if not sessions:
            print("No sessions found. Run process_session.py first.")
            return
        
        print("\nAvailable sessions:")
        for i, s in enumerate(sessions):
            print(f"  {i+1}. {s.name}")
        
        choice = input("\nSelect session (number or name): ").strip()
        
        if choice.isdigit():
            session_dir = sessions[int(choice) - 1]
        else:
            session_dir = pas_dir / choice
    
    if not session_dir.exists():
        print(f"Session not found: {session_dir}")
        return
    
    annotator = GripperAnnotator(session_dir)
    annotator.run()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        main()
