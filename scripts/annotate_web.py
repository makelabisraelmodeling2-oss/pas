#!/usr/bin/env python3
"""
Browser-based Gripper Annotation Tool v2
1. Mark pixel on first frame (or any frame)
2. Click "Track All" to auto-track
3. Verify and fix any errors
"""

import json
import http.server
import socketserver
from pathlib import Path
import sys
import cv2
import numpy as np
from io import BytesIO

PORT = 8080
PAS_DIR = Path.home() / "Desktop" / "pas" / "sessions"

def track_from_point(frames_dir, metadata, start_frame, start_x, start_y, window=50):
    """Track pixel across all frames from a starting point."""
    print(f"Tracking from frame {start_frame} at ({start_x}, {start_y})...")
    
    first_item = metadata[start_frame]
    first_img = cv2.imread(str(frames_dir / first_item["frame_file"]))
    h, w = first_img.shape[:2]
    
    # Extract template
    y1, y2 = max(0, start_y - window), min(h, start_y + window)
    x1, x2 = max(0, start_x - window), min(w, start_x + window)
    template = cv2.cvtColor(first_img[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
    th, tw = template.shape[:2]
    
    current_x, current_y = start_x, start_y
    results = []
    
    for i in range(start_frame, len(metadata)):
        item = metadata[i]
        img = cv2.imread(str(frames_dir / item["frame_file"]))
        
        if img is None:
            results.append({"i": i, "x": current_x, "y": current_y, "ok": False})
            continue
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Search region
        s = window * 2
        sy1, sy2 = max(0, int(current_y) - s), min(h, int(current_y) + s)
        sx1, sx2 = max(0, int(current_x) - s), min(w, int(current_x) + s)
        region = gray[sy1:sy2, sx1:sx2]
        
        if region.shape[0] < th or region.shape[1] < tw:
            results.append({"i": i, "x": current_x, "y": current_y, "ok": False})
            continue
        
        res = cv2.matchTemplate(region, template, cv2.TM_CCOEFF_NORMED)
        _, maxv, _, maxloc = cv2.minMaxLoc(res)
        
        if maxv > 0.3:
            current_x = sx1 + maxloc[0] + tw // 2
            current_y = sy1 + maxloc[1] + th // 2
            results.append({"i": i, "x": int(current_x), "y": int(current_y), "ok": True, "conf": round(maxv, 3)})
        else:
            results.append({"i": i, "x": current_x, "y": current_y, "ok": False, "conf": round(maxv, 3)})
        
        if i % 200 == 0:
            print(f"  {i}/{len(metadata)} conf={maxv:.3f}")
    
    ok = sum(1 for r in results if r["ok"])
    print(f"Tracked: {ok}/{len(metadata)} frames")
    return results


def generate_html(session_name, total):
    return f"""<!DOCTYPE html>
<html>
<head>
<title>Gripper Tracker - {session_name}</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family:monospace; background:#1a1a1a; color:#fff; display:flex; height:100vh; }}
#side {{ width:320px; background:#222; padding:15px; overflow-y:auto; flex-shrink:0; }}
#main {{ flex:1; display:flex; flex-direction:column; }}
canvas {{ cursor:crosshair; display:block; margin:auto; max-width:95vw; max-height:85vh; }}
.btn {{ background:#444; color:#fff; border:1px solid #666; padding:10px 16px; cursor:pointer; font-family:monospace; margin:4px; font-size:13px; }}
.btn:hover {{ background:#555; }}
.btn.green {{ background:#060; }}
.btn.green:hover {{ background:#0a0; }}
.progress {{ margin:15px 0; padding:10px; background:#333; border-radius:5px; }}
.pbar {{ height:22px; background:#444; border-radius:3px; overflow:hidden; margin-top:5px; }}
.pfill {{ height:100%; background:#0a0; transition:width 0.3s; }}
#info {{ padding:10px 15px; background:#333; display:flex; justify-content:space-between; }}
#status {{ margin:10px 0; padding:8px; background:#333; border-radius:4px; font-size:12px; }}
#help {{ margin-top:10px; padding:8px; background:#333; border-radius:4px; font-size:11px; line-height:1.6; }}
kbd {{ background:#555; padding:1px 4px; border-radius:2px; }}
</style>
</head>
<body>
<div id="side">
<h2>Gripper Tracker</h2>
<div class="progress">
  <div>Progress: <span id="ptxt">0/{total}</span></div>
  <div class="pbar"><div id="pfill" class="pfill" style="width:0%"></div></div>
</div>
<div id="status">Ready</div>
<div style="margin:10px 0">
  <div>Window: <input id="win" type="number" value="50" style="width:60px;background:#444;color:#fff;border:1px solid #666;padding:4px;"></div>
</div>
<button class="btn green" onclick="trackAll()" style="width:100%">Track All from Here</button>
<button class="btn" onclick="save()" style="width:100%;margin-top:5px">Save (s)</button>
<div id="ep-btns" style="margin-top:15px;display:flex;flex-wrap:wrap;gap:4px;"></div>
<div id="help">
<b>How to use:</b><br>
1. Click on gripper edge on starting frame<br>
2. Click "Track All from Here"<br>
3. Use arrow keys to verify<br>
4. Click on wrong frames to fix<br>
5. Save
</div>
</div>
<div id="main">
<div id="info">
  <span id="finfo">Frame 0/0</span>
  <span id="cpos"></span>
</div>
<canvas id="cv"></canvas>
</div>
<script>
const cv=document.getElementById('cv'), ctx=cv.getContext('2d');
let meta=[],idx=0,img=null,tracked=false;

async function init() {{
  const r=await fetch('/api/meta');
  meta=(await r.json()).frames;
  const eps=[...new Set(meta.map(f=>f.ep))];
  const eb=document.getElementById('ep-btns');
  eps.forEach(e=>{{
    const b=document.createElement('button');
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
  im.onload=()=>{{ cv.width=im.width; cv.height=im.height; draw(); }};
  im.src='/frame/'+i;
  update();
}}

function draw() {{
  if(!img) return;
  ctx.drawImage(img,0,0);
  const m=meta[idx];
  if(m.px!==null) {{
    ctx.beginPath(); ctx.arc(m.px,m.py,8,0,Math.PI*2);
    ctx.strokeStyle=m.tracked?'#0f0':'#f00'; ctx.lineWidth=2; ctx.stroke();
    ctx.beginPath(); ctx.arc(m.px,m.py,3,0,Math.PI*2);
    ctx.fillStyle=m.tracked?'#0f0':'#f00'; ctx.fill();
  }}
}}

function update() {{
  const m=meta[idx];
  document.getElementById('finfo').textContent=`Frame ${{idx}}/${{meta.length-1}} | Ep ${{m.ep}}`;
  const ann=meta.filter(f=>f.px!==null).length;
  document.getElementById('ptxt').textContent=`${{ann}}/${{meta.length}}`;
  document.getElementById('pfill').style.width=`${{(ann/meta.length*100).toFixed(1)}}%`;
}}

cv.onclick=async(e)=>{{
  const r=cv.getBoundingClientRect();
  const x=Math.round((e.clientX-r.left)*(cv.width/r.width));
  const y=Math.round((e.clientY-r.top)*(cv.height/r.height));
  meta[idx].px=x; meta[idx].py=y;
  meta[idx].tracked=false;
  draw(); update();
}};

async function trackAll() {{
  if(meta[idx].px===null) {{ alert('Click on gripper first!'); return; }}
  const win=parseInt(document.getElementById('win').value)||50;
  document.getElementById('status').textContent='Tracking...';
  
  const r=await fetch('/api/track', {{
    method:'POST',
    headers:{{'Content-Type':'application/json'}},
    body:JSON.stringify({{i:idx, x:meta[idx].px, y:meta[idx].py, win}})
  }});
  const data=await r.json();
  
  data.results.forEach(r=>{{
    meta[r.i].px=r.x; meta[r.i].py=r.y;
    meta[r.i].tracked=r.ok;
  }});
  
  const ok=data.results.filter(r=>r.ok).length;
  document.getElementById('status').textContent=`Tracked: ${{ok}}/${{meta.length}} frames`;
  draw(); update();
}}

async function save() {{
  await fetch('/api/save', {{method:'POST'}});
  document.getElementById('status').textContent='Saved!';
}}

document.onkeydown=(e)=>{{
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
            data = generate_html(self.server.session_name, self.server.total).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(data)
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
                        'py': m.get('gripper_pixel', {}).get('y') if m.get('gripper_pixel') else None,
                        'tracked': True}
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

        if self.path == '/api/track':
            i, x, y, win = body['i'], body['x'], body['y'], body.get('win', 50)
            
            results = track_from_point(
                self.server.session_dir / 'frames',
                self.server.metadata,
                i, x, y, win
            )
            
            # Apply to metadata
            for r in results:
                if r['ok']:
                    self.server.metadata[r['i']]['gripper_pixel'] = {'x': r['x'], 'y': r['y']}
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'results': results}).encode())
        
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

    print(f"\nGripper Tracker - {session_dir.name}")
    print(f"Frames: {len(metadata)}")
    print(f"Open: http://localhost:{PORT}\n")

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        httpd.session_dir = session_dir
        httpd.session_name = session_dir.name
        httpd.metadata = metadata
        httpd.metadata_path = meta_path
        httpd.total = len(metadata)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            with open(meta_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            ann = sum(1 for m in metadata if m.get('gripper_pixel'))
            print(f"\nSaved {ann}/{len(metadata)} annotations")


if __name__ == "__main__":
    main()
