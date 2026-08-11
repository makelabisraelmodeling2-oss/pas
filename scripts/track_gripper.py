#!/usr/bin/env python3
"""
Gripper Pixel Tracker
1. Mark pixel on first frame
2. Auto-track across all frames
3. Verify and fix errors
"""

import json
import cv2
import numpy as np
from pathlib import Path
import sys

class GripperTracker:
    def __init__(self, session_dir):
        self.session_dir = Path(session_dir)
        self.metadata_file = self.session_dir / "frame_metadata.json"
        self.frames_dir = self.session_dir / "frames"
        
        with open(self.metadata_file) as f:
            self.metadata = json.load(f)
        
        self.total_frames = len(self.metadata)
        
    def track_pixel(self, start_frame, start_x, start_y, window_size=50):
        """Track pixel across all frames using template matching."""
        print(f"\nTracking from frame {start_frame}...")
        print(f"Start position: ({start_x}, {start_y})")
        print(f"Window size: {window_size}px")
        
        # Load first frame
        first_item = self.metadata[start_frame]
        first_img = cv2.imread(str(self.frames_dir / first_item["frame_file"]))
        h, w = first_img.shape[:2]
        
        # Extract template around the point
        y1 = max(0, start_y - window_size)
        y2 = min(h, start_y + window_size)
        x1 = max(0, start_x - window_size)
        x2 = min(w, start_x + window_size)
        
        template = first_img[y1:y2, x1:x2]
        template_h, template_w = template.shape[:2]
        
        # Convert to grayscale for matching
        template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
        
        # Track through all frames
        current_x, current_y = start_x, start_y
        results = []
        
        for i in range(start_frame, self.total_frames):
            item = self.metadata[i]
            img = cv2.imread(str(self.frames_dir / item["frame_file"]))
            
            if img is None:
                results.append({"frame": i, "x": current_x, "y": current_y, "ok": False})
                continue
            
            img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Search in a region around current position
            search_size = window_size * 2
            sy1 = max(0, int(current_y) - search_size)
            sy2 = min(h, int(current_y) + search_size)
            sx1 = max(0, int(current_x) - search_size)
            sx2 = min(w, int(current_x) + search_size)
            
            search_region = img_gray[sy1:sy2, sx1:sx2]
            
            if search_region.shape[0] < template_h or search_region.shape[1] < template_w:
                results.append({"frame": i, "x": current_x, "y": current_y, "ok": False})
                continue
            
            # Template matching
            result = cv2.matchTemplate(search_region, template_gray, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(result)
            
            if max_val > 0.3:  # Confidence threshold
                # Update position (relative to search region)
                new_x = sx1 + max_loc[0] + template_w // 2
                new_y = sy1 + max_loc[1] + template_h // 2
                current_x, current_y = new_x, new_y
                results.append({"frame": i, "x": int(current_x), "y": int(current_y), "ok": True, "conf": float(max_val)})
            else:
                results.append({"frame": i, "x": current_x, "y": current_y, "ok": False, "conf": float(max_val)})
            
            if i % 100 == 0:
                print(f"  Frame {i}/{self.total_frames} - confidence: {max_val:.3f}")
        
        print(f"Tracking complete! {sum(1 for r in results if r['ok'])}/{len(results)} frames tracked")
        return results
    
    def apply_tracking(self, results):
        """Apply tracking results to metadata."""
        for r in results:
            if r["ok"]:
                self.metadata[r["frame"]]["gripper_pixel"] = {"x": r["x"], "y": r["y"]}
        
        # Save
        with open(self.metadata_file, "w") as f:
            json.dump(self.metadata, f, indent=2)
        
        annotated = sum(1 for m in self.metadata if m.get("gripper_pixel"))
        print(f"Saved! {annotated}/{self.total_frames} frames have annotations")
    
    def create_preview_video(self, output_path=None):
        """Create video showing tracking results."""
        if output_path is None:
            output_path = self.session_dir / "tracking_preview.mp4"
        
        print(f"\nCreating preview video: {output_path}")
        
        first_frame = cv2.imread(str(self.frames_dir / self.metadata[0]["frame_file"]))
        h, w = first_frame.shape[:2]
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(output_path), fourcc, 30, (w, h))
        
        for i, item in enumerate(self.metadata):
            img = cv2.imread(str(self.frames_dir / item["frame_file"]))
            
            if item.get("gripper_pixel"):
                x, y = item["gripper_pixel"]["x"], item["gripper_pixel"]["y"]
                cv2.circle(img, (x, y), 8, (0, 255, 0), 2)
                cv2.circle(img, (x, y), 2, (0, 255, 0), -1)
            
            info = f"Frame {i}/{self.total_frames-1}"
            cv2.putText(img, info, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            out.write(img)
        
        out.release()
        print(f"Preview saved!")
        return output_path


def main():
    import sys
    
    pas_dir = Path.home() / "Desktop" / "pas" / "sessions"
    
    # Get session
    if len(sys.argv) > 1:
        session_dir = pas_dir / sys.argv[1]
    else:
        sessions = [s for s in pas_dir.iterdir() if s.is_dir()]
        if not sessions:
            print("No sessions found."); return
        print("Sessions:")
        for i, s in enumerate(sessions): print(f"  {i+1}. {s.name}")
        choice = input("Session: ").strip()
        session_dir = sessions[int(choice)-1] if choice.isdigit() else pas_dir / choice
    
    tracker = GripperTracker(session_dir)
    
    print(f"\nGripper Pixel Tracker")
    print(f"Session: {session_dir.name}")
    print(f"Frames: {tracker.total_frames}")
    
    # Get starting point
    print("\nOptions:")
    print("  1. Start fresh - mark pixel on frame 0")
    print("  2. Continue from frame with existing annotation")
    print("  3. Skip to verification (already tracked)")
    
    choice = input("\nChoice (1/2/3): ").strip()
    
    if choice == "1":
        # Get first frame and show it
        first_frame_path = session_dir / "frames" / tracker.metadata[0]["frame_file"]
        img = cv2.imread(str(first_frame_path))
        
        # Show frame and get click
        print("\nClick on the gripper edge in the frame window, then press any key.")
        cv2.namedWindow("Select gripper point", cv2.WINDOW_NORMAL)
        cv2.imshow("Select gripper point", img)
        
        clicked = [None]
        def mouse_cb(event, x, y, flags, param):
            if event == cv2.EVENT_LBUTTONDOWN:
                clicked[0] = (x, y)
                cv2.circle(img, (x, y), 10, (0, 255, 0), 2)
                cv2.imshow("Select gripper point", img)
        
        cv2.setMouseCallback("Select gripper point", mouse_cb)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        
        if clicked[0] is None:
            print("No point selected!"); return
        
        start_x, start_y = clicked[0]
        start_frame = 0
        
    elif choice == "2":
        # Find first frame with annotation
        for i, item in enumerate(tracker.metadata):
            if item.get("gripper_pixel"):
                start_frame = i
                start_x = item["gripper_pixel"]["x"]
                start_y = item["gripper_pixel"]["y"]
                print(f"Starting from frame {i}: ({start_x}, {start_y})")
                break
        else:
            print("No annotated frames found!"); return
    
    elif choice == "3":
        # Just create preview
        tracker.create_preview_video()
        print("Done! Check tracking_preview.mp4")
        return
    
    else:
        print("Invalid choice!"); return
    
    # Track
    window = int(input("\nTracking window size (default 50): ").strip() or "50")
    results = tracker.track_pixel(start_frame, start_x, start_y, window)
    
    # Apply and save
    tracker.apply_tracking(results)
    
    # Create preview
    tracker.create_preview_video()
    
    print("\nDone! Review tracking_preview.mp4")
    print("Fix any errors in frame_metadata.json manually, or re-run tracking.")


if __name__ == "__main__":
    main()
