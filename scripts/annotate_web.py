#!/usr/bin/env python3
"""
Browser-based Gripper Annotation Tool
Run: python annotate_web.py <session_name>
Open: http://localhost:8080
"""

import json
import http.server
import socketserver
from pathlib import Path
import sys

PORT = 8080
PAS_DIR = Path.home() / "Desktop" / "pas" / "sessions"

def generate_html(session_name, total_frames):
    return f"""<!DOCTYPE html>
<html>
<head>
<title>Gripper Annotation - {session_name}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: monospace; background: #1a1a1a; color: #fff; display: flex; height: 100vh; }}
#sidebar {{ width: 300px; background: #222; padding: 15px; overflow-y: auto; flex-shrink: 0; }}
#main {{ flex: 1; display: flex; flex-direction: column; }}
#header {{ padding: 10px 15px; background: #333; }}
canvas {{ cursor: crosshair; display: block; margin: 10px auto; max-width: 95vw; max-height: 85vh; }}
.btn {{ background: #444; color: #fff; border: 1px solid #666; padding: 8px 16px; cursor: pointer; font-family: monospace; margin: 3px; }}
.btn:hover {{ background: #555; }}
.progress {{ margin: 15px 0; padding: 10px; background: #333; border-radius: 5px; }}
.progress-bar {{ height: 20px; background: #444; border-radius: 3px; overflow: hidden; margin-top: 5px; }}
.progress-fill {{ height: 100%; background: #0a0; transition: width 0.3s; }}
.ep-btns {{ display: flex; flex-wrap: wrap; gap: 4px; margin-top: 10px; }}
#help {{ margin-top: 15px; padding: 10px; background: #333; border-radius: 5px; font-size: 11px; line-height: 1.6; }}
kbd {{ background: #555; padding: 1px 5px; border-radius: 3px; }}
#coord {{ color: #0f0; margin-top: 5px; }}
</style>
</head>
<body>
<div id="sidebar">
<h2>Gripper Annotation</h2>
<div class="progress">
  Progress: <span id="prog-text">0/{total_frames}</span>
  <div class="progress-bar"><div id="prog-fill" class="progress-fill" style="width:0%"></div></div>
</div>
<div id="ep-label" style="margin:10px 0;color:#aaa;">Jump to Episode:</div>
<div id="ep-btns" class="ep-btns"></div>
<div id="help">
<h3>Controls</h3>
<div><kbd>Click</kbd> Mark pixel (auto next)</div>
<div><kbd>←</kbd><kbd>→</kbd> Prev/Next frame</div>
<div><kbd>Shift+←→</kbd> Jump 10</div>
<div><kbd>s</kbd> Save</div>
</div>
<button class="btn" onclick="save()" style="margin-top:15px;width:100%">Save (s)</button>
</div>
<div id="main">
<div id="header">
  <span id="info">Loading...</span>
  <span id="coord"></span>
</div>
<canvas id="cv"></canvas>
</div>
<script>
const cv = document.getElementById('cv');
const ctx = cv.getContext('2d');
let meta = [], idx = 0, img = null;

async function init() {{
  const r = await fetch('/api/meta');
  meta = (await r.json()).frames;
  const eps = [...new Set(meta.map(f=>f.ep))];
  const eb = document.getElementById('ep-btns');
  eps.forEach(e => {{
    const b = document.createElement('button');
    b.className='btn'; b.textContent='Ep '+e;
    b.onclick=()=>{{ const i=meta.findIndex(f=>f.ep===e); if(i>=0) load(i); }};
    eb.appendChild(b);
  }});
  load(0);
}}

function load(i) {{
  if(i<0||i>=meta.length) return;
  idx=i;
  const im=new Image();
  im.onload=()=>{{ cv.width=im.width; cv.height=im.height; ctx.drawImage(im,0,0); drawAnn(); }};
  im.src='/frame/'+i;
  update();
}}

function drawAnn() {{
  const m=meta[idx];
  if(m.px!==null) {{
    ctx.beginPath(); ctx.arc(m.px,m.py,8,0,Math.PI*2);
    ctx.strokeStyle='#0f0'; ctx.lineWidth=2; ctx.stroke();
    ctx.beginPath(); ctx.arc(m.px,m.py,2,0,Math.PI*2);
    ctx.fillStyle='#0f0'; ctx.fill();
  }}
}}

function update() {{
  const m=meta[idx];
  document.getElementById('info').textContent=
    `Frame ${{idx}}/${{meta.length-1}} | Ep ${{m.ep}} | ${{m.file}}`;
  document.getElementById('coord').textContent=
    m.px!==null ? `Marked: (${{m.px}},${{m.py}})` : 'Click on gripper edge';
  const ann=meta.filter(f=>f.px!==null).length;
  document.getElementById('prog-text').textContent=`${{ann}}/${{meta.length}}`;
  document.getElementById('prog-fill').style.width=`${{(ann/meta.length*100).toFixed(1)}}%`;
}}

cv.onclick = async (e) => {{
  const r=cv.getBoundingClientRect();
  const x=Math.round((e.clientX-r.left)*(cv.width/r.width));
  const y=Math.round((e.clientY-r.top)*(cv.height/r.height));
  await fetch('/api/mark', {{method:'POST',headers:{{'Content-Type':'application/json'}},
    body:JSON.stringify({{i:idx,x,y}}) }});
  meta[idx].px=x; meta[idx].py=y;
  drawAnn(); update();
  if(idx<meta.length-1) setTimeout(()=>load(idx+1),50);
}};

async function save() {{
  await fetch('/api/save', {{method:'POST'}});
  alert('Saved!');
}}

document.onkeydown = (e) => {{
  if(e.key==='ArrowRight') load(idx+(e.shiftKey?10:1));
  else if(e.key==='ArrowLeft') load(idx-(e.shiftKey?10:1));
  else if(e.key==='s') save();
}};

init();
</script>
</body>
</html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(generate_html(self.server.session_name, self.server.total_frames).encode())
        elif self.path.startswith('/frame/'):
            idx = int(self.path.split('/')[-1])
            item = self.server.metadata[idx]
            fp = self.server.session_dir / 'frames' / item['frame_file']
            data = fp.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'image/png')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == '/api/meta':
            frames = [{'i': i, 'file': m['frame_file'], 'ep': m['episode_index'],
                        'px': m.get('gripper_pixel', {}).get('x') if m.get('gripper_pixel') else None,
                        'py': m.get('gripper_pixel', {}).get('y') if m.get('gripper_pixel') else None}
                       for i, m in enumerate(self.server.metadata)]
            data = json.dumps({'frames': frames}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(length)) if length else {}

        if self.path == '/api/mark':
            i, x, y = body['i'], body['x'], body['y']
            self.server.metadata[i]['gripper_pixel'] = {'x': x, 'y': y}
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
        elif self.path == '/api/save':
            with open(self.server.metadata_path, 'w') as f:
                json.dump(self.server.metadata, f, indent=2)
            ann = sum(1 for m in self.server.metadata if m.get('gripper_pixel'))
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'ok': True, 'saved': ann}).encode())
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        pass


def main():
    sessions = [s for s in PAS_DIR.iterdir() if s.is_dir()]
    if not sessions:
        print("No sessions found."); return

    session_name = sys.argv[1] if len(sys.argv) > 1 else None
    if session_name:
        session_dir = PAS_DIR / session_name
    else:
        for i, s in enumerate(sessions): print(f"  {i+1}. {s.name}")
        choice = input("Session: ").strip()
        session_dir = sessions[int(choice)-1] if choice.isdigit() else PAS_DIR / choice

    meta_path = session_dir / 'frame_metadata.json'
    if not meta_path.exists():
        print("No frame_metadata.json"); return

    with open(meta_path) as f:
        metadata = json.load(f)

    print(f"Session: {session_dir.name}")
    print(f"Frames: {len(metadata)}")
    print(f"Open: http://localhost:{PORT}\n")

    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        httpd.session_dir = session_dir
        httpd.session_name = session_dir.name
        httpd.metadata = metadata
        httpd.metadata_path = meta_path
        httpd.total_frames = len(metadata)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            with open(meta_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            ann = sum(1 for m in metadata if m.get('gripper_pixel'))
            print(f"\nSaved {ann}/{len(metadata)} annotations")


if __name__ == "__main__":
    main()
