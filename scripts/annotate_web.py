#!/usr/bin/env python3
"""
Browser-based Gripper Annotation Tool
Run this and open http://localhost:8080 in your browser.
"""

import json
import http.server
import socketserver
from pathlib import Path
import sys
import urllib.parse

PORT = 8080
PAS_DIR = Path.home() / "Desktop" / "pas" / "sessions"

class AnnotationHandler(http.server.SimpleHTTPRequestHandler):
    session_dir = None
    metadata = None
    
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        
        if path == "/" or path == "":
            self.send_redirect(f"/sessions/{AnnotationHandler.session_dir.name}/frames/{AnnotationHandler.metadata[0]['frame_file']}")
            return
        
        if path.startswith("/api/"):
            self.handle_api(path)
            return
        
        # Serve static files
        super().do_GET()
    
    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        
        if path == "/api/annotate":
            self.handle_annotate()
            return
        
        if path == "/api/save":
            self.handle_save()
            return
        
        if path == "/api/navigate":
            self.handle_navigate()
            return
    
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def send_redirect(self, url):
        self.send_response(302)
        self.send_header("Location", url)
        self.end_headers()
    
    def read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length)) if length > 0 else {}
    
    def handle_api(self, path):
        if path == "/api/frames":
            frames = [{"index": i, "file": m["frame_file"], 
                       "episode": m["episode_index"],
                       "annotated": m.get("gripper_pixel") is not None}
                      for i, m in enumerate(AnnotationHandler.metadata)]
            self.send_json({"frames": frames, "total": len(frames)})
            return
        
        if path.startswith("/api/frame/"):
            idx = int(path.split("/")[-1])
            item = AnnotationHandler.metadata[idx]
            frame_path = AnnotationHandler.session_dir / "frames" / item["frame_file"]
            
            # Serve image file
            if frame_path.exists():
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.end_headers()
                self.wfile.write(frame_path.read_bytes())
            return
        
        if path == "/api/progress":
            annotated = sum(1 for m in AnnotationHandler.metadata if m.get("gripper_pixel") is not None)
            self.send_json({"annotated": annotated, "total": len(AnnotationHandler.metadata)})
            return
    
    def handle_annotate(self):
        data = self.read_body()
        idx = data["index"]
        x, y = data["x"], data["y"]
        
        AnnotationHandler.metadata[idx]["gripper_pixel"] = {"x": int(x), "y": int(y)}
        self.send_json({"ok": True, "index": idx})
    
    def handle_save(self):
        metadata_file = AnnotationHandler.session_dir / "frame_metadata.json"
        with open(metadata_file, "w") as f:
            json.dump(AnnotationHandler.metadata, f, indent=2)
        
        annotated = sum(1 for m in AnnotationHandler.metadata if m.get("gripper_pixel") is not None)
        self.send_json({"ok": True, "annotated": annotated, "total": len(AnnotationHandler.metadata)})
    
    def handle_navigate(self):
        data = self.read_body()
        idx = data["index"]
        idx = max(0, min(idx, len(AnnotationHandler.metadata) - 1))
        self.send_json({"index": idx, "frame": AnnotationHandler.metadata[idx]["frame_file"]})


def generate_html():
    """Generate the annotation HTML page."""
    return """<!DOCTYPE html>
<html>
<head>
    <title>Gripper Annotation Tool</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: monospace; background: #1a1a1a; color: #fff; }
        #container { display: flex; height: 100vh; }
        #sidebar { width: 300px; background: #222; padding: 15px; overflow-y: auto; }
        #main { flex: 1; display: flex; flex-direction: column; }
        #header { padding: 10px 15px; background: #333; display: flex; justify-content: space-between; }
        #canvas-container { flex: 1; display: flex; align-items: center; justify-content: center; }
        canvas { cursor: crosshair; max-width: 95%; max-height: 95%; }
        .info { margin: 5px 0; font-size: 12px; }
        .btn { background: #444; color: #fff; border: 1px solid #666; padding: 8px 16px; 
               cursor: pointer; font-family: monospace; margin: 3px; }
        .btn:hover { background: #555; }
        .btn.active { background: #0a0; }
        .progress { margin-top: 15px; padding: 10px; background: #333; border-radius: 5px; }
        .progress-bar { height: 20px; background: #444; border-radius: 3px; overflow: hidden; }
        .progress-fill { height: 100%; background: #0a0; transition: width 0.3s; }
        .episode-nav { margin-top: 10px; }
        #keyboard-help { margin-top: 15px; padding: 10px; background: #333; border-radius: 5px; font-size: 11px; }
    </style>
</head>
<body>
    <div id="container">
        <div id="sidebar">
            <h2 style="margin-bottom: 15px;">Gripper Annotation</h2>
            <div id="progress" class="progress">
                <div>Progress: <span id="progress-text">0/0</span></div>
                <div class="progress-bar">
                    <div id="progress-fill" class="progress-fill" style="width: 0%"></div>
                </div>
            </div>
            <div class="episode-nav">
                <h3 style="margin: 10px 0;">Jump to Episode</h3>
                <div id="episode-buttons"></div>
            </div>
            <div id="keyboard-help">
                <h3>Keyboard Shortcuts</h3>
                <div><kbd>←</kbd> / <kbd>→</kbd> Previous/Next frame</div>
                <div><kbd>Shift+←</kbd> / <kbd>Shift+→</kbd> Jump 10 frames</div>
                <div><kbd>e</kbd> Next episode</div>
                <div><kbd>E</kbd> Previous episode</div>
                <div><kbd>s</kbd> Save annotations</div>
                <div><kbd>z</kbd> Undo last annotation</div>
            </div>
            <div style="margin-top: 15px;">
                <button class="btn" onclick="save()">Save (s)</button>
            </div>
        </div>
        <div id="main">
            <div id="header">
                <div id="frame-info">Frame 0/0 | Episode 0</div>
                <div id="coord-info">Click on gripper edge</div>
            </div>
            <div id="canvas-container">
                <canvas id="canvas"></canvas>
            </div>
        </div>
    </div>
    <script>
        const canvas = document.getElementById('canvas');
        const ctx = canvas.getContext('2d');
        let frames = [];
        let currentIndex = 0;
        let currentImg = null;
        let lastAnnotation = null;
        
        async function init() {
            const res = await fetch('/api/frames');
            const data = await res.json();
            frames = data.frames;
            buildEpisodeButtons();
            loadFrame(0);
        }
        
        function buildEpisodeButtons() {
            const episodes = [...new Set(frames.map(f => f.episode))];
            const container = document.getElementById('episode-buttons');
            container.innerHTML = '';
            episodes.forEach(ep => {
                const btn = document.createElement('button');
                btn.className = 'btn';
                btn.textContent = `Ep ${ep}`;
                btn.onclick = () => goToEpisode(ep);
                container.appendChild(btn);
            });
        }
        
        function goToEpisode(ep) {
            const idx = frames.findIndex(f => f.episode === ep);
            if (idx >= 0) loadFrame(idx);
        }
        
        async function loadFrame(idx) {
            if (idx < 0 || idx >= frames.length) return;
            currentIndex = idx;
            
            const res = await fetch(`/api/frame/${idx}`);
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            
            currentImg = new Image();
            currentImg.onload = () => {
                canvas.width = currentImg.width;
                canvas.height = currentImg.height;
                draw();
            };
            currentImg.src = url;
            
            updateInfo();
        }
        
        function draw() {
            if (!currentImg) return;
            ctx.drawImage(currentImg, 0, 0);
            
            const frame = frames[currentIndex];
            if (frame.annotated) {
                loadAnnotation(currentIndex).then(ann => {
                    if (ann) {
                        ctx.beginPath();
                        ctx.arc(ann.x, ann.y, 8, 0, 2 * Math.PI);
                        ctx.strokeStyle = '#00ff00';
                        ctx.lineWidth = 2;
                        ctx.stroke();
                        ctx.beginPath();
                        ctx.arc(ann.x, ann.y, 2, 0, 2 * Math.PI);
                        ctx.fillStyle = '#00ff00';
                        ctx.fill();
                    }
                });
            }
        }
        
        async function loadAnnotation(idx) {
            const res = await fetch(`/api/frame/${idx}`);
            // We'll store annotations locally
            return lastAnnotation;
        }
        
        function updateInfo() {
            const frame = frames[currentIndex];
            document.getElementById('frame-info').textContent = 
                `Frame ${currentIndex}/${frames.length-1} | Episode ${frame.episode} | ${frame.file}`;
            document.getElementById('coord-info').textContent = 
                frame.annotated ? '✓ Annotated' : 'Click on gripper edge';
            
            const annotated = frames.filter(f => f.annotated).length;
            const pct = ((annotated / frames.length) * 100).toFixed(1);
            document.getElementById('progress-text').textContent = `${annotated}/${frames.length}`;
            document.getElementById('progress-fill').style.width = `${pct}%`;
        }
        
        canvas.addEventListener('click', async (e) => {
            const rect = canvas.getBoundingClientRect();
            const scaleX = canvas.width / rect.width;
            const scaleY = canvas.height / rect.height;
            const x = Math.round((e.clientX - rect.left) * scaleX);
            const y = Math.round((e.clientY - rect.top) * scaleY);
            
            lastAnnotation = {x, y};
            
            await fetch('/api/annotate', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({index: currentIndex, x, y})
            });
            
            frames[currentIndex].annotated = true;
            draw();
            updateInfo();
            
            // Auto-advance
            if (currentIndex < frames.length - 1) {
                setTimeout(() => loadFrame(currentIndex + 1), 100);
            }
        });
        
        async function save() {
            await fetch('/api/save', {method: 'POST'});
            alert('Saved!');
        }
        
        document.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowRight') {
                loadFrame(currentIndex + (e.shiftKey ? 10 : 1));
            } else if (e.key === 'ArrowLeft') {
                loadFrame(currentIndex - (e.shiftKey ? 10 : 1));
            } else if (e.key === 's') {
                save();
            } else if (e.key === 'e') {
                const currentEp = frames[currentIndex].episode;
                const idx = frames.findIndex((f, i) => i > currentIndex && f.episode !== currentEp);
                if (idx >= 0) loadFrame(idx);
            } else if (e.key === 'E') {
                const currentEp = frames[currentIndex].episode;
                for (let i = currentIndex - 1; i >= 0; i--) {
                    if (frames[i].episode !== currentEp) {
                        loadFrame(i);
                        break;
                    }
                }
            }
        });
        
        init();
    </script>
</body>
</html>"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "":
            content = generate_html().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(content)
            return
        
        # Route to annotation handler
        AnnotationHandler.do_GET(self)
    
    def do_POST(self):
        AnnotationHandler.do_POST(self)
    
    def log_message(self, format, *args):
        pass  # Suppress logs


def main(session_name=None):
    sessions = list(PAS_DIR.iterdir())
    sessions = [s for s in sessions if s.is_dir()]
    
    if not sessions:
        print("No sessions found. Run process_session.py first.")
        return
    
    if session_name:
        session_dir = PAS_DIR / session_name
    else:
        print("\nAvailable sessions:")
        for i, s in enumerate(sessions):
            print(f"  {i+1}. {s.name}")
        choice = input("\nSelect session: ").strip()
        session_dir = sessions[int(choice) - 1] if choice.isdigit() else PAS_DIR / choice
    
    if not session_dir.exists():
        print(f"Session not found: {session_dir}")
        return
    
    metadata_file = session_dir / "frame_metadata.json"
    if not metadata_file.exists():
        print("No frame_metadata.json found. Run process_session.py first.")
        return
    
    with open(metadata_file) as f:
        AnnotationHandler.metadata = json.load(f)
    AnnotationHandler.session_dir = session_dir
    
    print(f"\nGripper Annotation Tool")
    print(f"Session: {session_dir.name}")
    print(f"Frames: {len(AnnotationHandler.metadata)}")
    print(f"\nOpen in browser: http://localhost:{PORT}")
    print(f"Press Ctrl+C to stop\n")
    
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nSaving...")
            with open(metadata_file, "w") as f:
                json.dump(AnnotationHandler.metadata, f, indent=2)
            annotated = sum(1 for m in AnnotationHandler.metadata if m.get("gripper_pixel") is not None)
            print(f"Saved! {annotated}/{len(AnnotationHandler.metadata)} frames annotated")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        main()
