#!/usr/bin/env python3
"""
Gripper Tracker - Web UI
Run: conda run -n lerobot python server.py <session_name>
Open: http://localhost:8080
"""

import json
import http.server
import socketserver
import sys
import os
from pathlib import Path

PORT = 8080
PAS_DIR = Path.home() / "Desktop" / "pas" / "sessions"

def track_frames(session_dir, metadata, start_frame, start_x, start_y, window=50):
    """Track pixel across frames using OpenCV template matching."""
    import cv2
    import numpy as np

    frames_dir = session_dir / "frames"
    first_item = metadata[start_frame]
    first_img = cv2.imread(str(frames_dir / first_item["frame_file"]))
    h, w = first_img.shape[:2]

    y1, y2 = max(0, start_y - window), min(h, start_y + window)
    x1, x2 = max(0, start_x - window), min(w, start_x + window)
    template = cv2.cvtColor(first_img[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
    th, tw = template.shape[:2]

    cx, cy = float(start_x), float(start_y)
    results = []

    for i in range(start_frame, len(metadata)):
        item = metadata[i]
        img = cv2.imread(str(frames_dir / item["frame_file"]))
        if img is None:
            results.append({"i": i, "x": int(cx), "y": int(cy), "ok": False, "conf": 0})
            continue

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        s = window * 2
        sy1, sy2 = max(0, int(cy) - s), min(h, int(cy) + s)
        sx1, sx2 = max(0, int(cx) - s), min(w, int(cx) + s)
        region = gray[sy1:sy2, sx1:sx2]

        if region.shape[0] < th or region.shape[1] < tw:
            results.append({"i": i, "x": int(cx), "y": int(cy), "ok": False, "conf": 0})
            continue

        res = cv2.matchTemplate(region, template, cv2.TM_CCOEFF_NORMED)
        _, maxv, _, maxloc = cv2.minMaxLoc(res)

        if maxv > 0.3:
            cx = sx1 + maxloc[0] + tw // 2
            cy = sy1 + maxloc[1] + th // 2
            results.append({"i": i, "x": int(cx), "y": int(cy), "ok": True, "conf": round(float(maxv), 3)})
        else:
            results.append({"i": i, "x": int(cx), "y": int(cy), "ok": False, "conf": round(float(maxv), 3)})

    return results


HTML = r"""<!DOCTYPE html>
<html>
<head>
<title>Gripper Tracker</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:monospace;background:#1a1a1a;color:#fff;display:flex;height:100vh}
#side{width:320px;background:#222;padding:15px;overflow-y:auto;flex-shrink:0}
#main{flex:1;display:flex;flex-direction:column}
canvas{cursor:crosshair;display:block;margin:auto;max-width:95vw;max-height:85vh}
.btn{background:#444;color:#fff;border:1px solid #666;padding:10px 16px;cursor:pointer;font-family:monospace;margin:4px;font-size:13px}
.btn:hover{background:#555}
.green{background:#060}.green:hover{background:#0a0}
.progress{margin:15px 0;padding:10px;background:#333;border-radius:5px}
.pbar{height:22px;background:#444;border-radius:3px;overflow:hidden;margin-top:5px}
.pfill{height:100%;background:#0a0;transition:width .3s}
#info{padding:10px 15px;background:#333;display:flex;justify-content:space-between}
#status{margin:10px 0;padding:8px;background:#333;border-radius:4px;font-size:12px}
#help{margin-top:10px;padding:8px;background:#333;border-radius:4px;font-size:11px;line-height:1.6}
kbd{background:#555;padding:1px 4px;border-radius:2px}
</style>
</head>
<body>
<div id="side">
<h2>Gripper Tracker</h2>
<div class="progress">
  Progress: <span id="ptxt">0/0</span>
  <div class="pbar"><div id="pfill" class="pfill" style="width:0%"></div></div>
</div>
<div id="status">Click on gripper edge, then Track</div>
<div style="margin:10px 0">
  Window: <input id="win" type="number" value="50" style="width:60px;background:#444;color:#fff;border:1px solid #666;padding:4px">
</div>
<button class="btn green" onclick="trackAll()" style="width:100%">Track All from Here</button>
<button class="btn" onclick="save()" style="width:100%;margin-top:5px">Save (s)</button>
<div id="ep-btns" style="margin-top:15px;display:flex;flex-wrap:wrap;gap:4px"></div>
<div id="help">
<b>Workflow:</b><br>
1. Click on gripper edge<br>
2. Click "Track All from Here"<br>
3. Arrow keys to review<br>
4. Click wrong frames to fix<br>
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
const cv=document.getElementById('cv'),ctx=cv.getContext('2d');
let meta=[],idx=0,img=null;

async function init(){
  const r=await fetch('/api/meta');
  const d=await r.json();
  meta=d.frames;
  const eps=[...new Set(meta.map(f=>f.ep))];
  const eb=document.getElementById('ep-btns');
  eps.forEach(e=>{
    const b=document.createElement('button');
    b.className='btn';b.textContent='Ep '+e;
    b.onclick=()=>{const i=meta.findIndex(f=>f.ep===e);if(i>=0)load(i)};
    eb.appendChild(b);
  });
  document.getElementById('ptxt').textContent='0/'+meta.length;
  load(0);
}

function load(i){
  if(i<0||i>=meta.length)return;
  idx=i;
  img=new Image();
  img.onload=()=>{cv.width=img.width;cv.height=img.height;draw()};
  img.src='/frame/'+i;
  update();
}

function draw(){
  ctx.fillStyle='#000';ctx.fillRect(0,0,cv.width,cv.height);
  if(!img||!img.complete)return;
  ctx.drawImage(img,0,0);
  const m=meta[idx];
  if(m.px!==null){
    ctx.beginPath();ctx.arc(m.px,m.py,8,0,Math.PI*2);
    ctx.strokeStyle=m.tracked?'#0f0':'#f00';ctx.lineWidth=2;ctx.stroke();
    ctx.beginPath();ctx.arc(m.px,m.py,3,0,Math.PI*2);
    ctx.fillStyle=m.tracked?'#0f0':'#f00';ctx.fill();
  }
}

function update(){
  const m=meta[idx];
  document.getElementById('finfo').textContent='Frame '+idx+'/'+(meta.length-1)+' | Ep '+m.ep;
  document.getElementById('cpos').textContent=m.px!==null?'('+m.px+','+m.py+')':'Click on gripper';
  const ann=meta.filter(f=>f.px!==null).length;
  document.getElementById('ptxt').textContent=ann+'/'+meta.length;
  document.getElementById('pfill').style.width=(ann/meta.length*100).toFixed(1)+'%';
}

cv.onclick=async(e)=>{
  const r=cv.getBoundingClientRect();
  const x=Math.round((e.clientX-r.left)*(cv.width/r.width));
  const y=Math.round((e.clientY-r.top)*(cv.height/r.height));
  meta[idx].px=x;meta[idx].py=y;meta[idx].tracked=false;
  draw();update();
};

async function trackAll(){
  if(meta[idx].px===null){alert('Click on gripper first!');return}
  const win=parseInt(document.getElementById('win').value)||50;
  document.getElementById('status').textContent='Tracking... please wait';
  try{
    const r=await fetch('/api/track',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({i:idx,x:meta[idx].px,y:meta[idx].py,win})});
    const d=await r.json();
    d.results.forEach(r=>{meta[r.i].px=r.x;meta[r.i].py=r.y;meta[r.i].tracked=r.ok});
    const ok=d.results.filter(r=>r.ok).length;
    document.getElementById('status').textContent='Tracked: '+ok+'/'+meta.length+' frames';
    draw();update();
  }catch(e){
    document.getElementById('status').textContent='Error: '+e.message;
  }
}

async function save(){
  await fetch('/api/save',{method:'POST'});
  document.getElementById('status').textContent='Saved!';
}

document.onkeydown=(e)=>{
  if(e.key==='ArrowRight')load(idx+(e.shiftKey?10:1));
  else if(e.key==='ArrowLeft')load(idx-(e.shiftKey?10:1));
  else if(e.key==='s')save();
};

init();
</script>
</body>
</html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    server_ref = None

    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML.encode())
        elif self.path.startswith('/frame/'):
            try:
                idx = int(self.path.split('/')[-1])
                item = self.server_ref['metadata'][idx]
                fp = self.server_ref['session_dir'] / 'frames' / item['frame_file']
                data = fp.read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except Exception as e:
                self.send_error(500, str(e))
        elif self.path == '/api/meta':
            meta = self.server_ref['metadata']
            frames = []
            for i, m in enumerate(meta):
                gp = m.get('gripper_pixel')
                frames.append({
                    'i': i, 'file': m['frame_file'], 'ep': m['episode_index'],
                    'px': gp['x'] if gp else None,
                    'py': gp['y'] if gp else None,
                    'tracked': gp is not None
                })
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
            try:
                results = track_frames(
                    self.server_ref['session_dir'],
                    self.server_ref['metadata'],
                    body['i'], body['x'], body['y'], body.get('win', 50)
                )
                for r in results:
                    if r['ok']:
                        self.server_ref['metadata'][r['i']]['gripper_pixel'] = {'x': r['x'], 'y': r['y']}
                data = json.dumps({'results': results}).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(data)
            except Exception as e:
                self.send_error(500, str(e))
        elif self.path == '/api/save':
            try:
                mp = self.server_ref['meta_path']
                with open(mp, 'w') as f:
                    json.dump(self.server_ref['metadata'], f, indent=2)
                ann = sum(1 for m in self.server_ref['metadata'] if m.get('gripper_pixel'))
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': True, 'saved': ann}).encode())
            except Exception as e:
                self.send_error(500, str(e))
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        sys.stderr.write("[server] %s\n" % (format % args))
        sys.stderr.flush()


def main():
    session_name = sys.argv[1] if len(sys.argv) > 1 else None
    if not session_name:
        sessions = [s for s in PAS_DIR.iterdir() if s.is_dir()]
        for i, s in enumerate(sessions):
            print(f"  {i+1}. {s.name}")
        choice = input("Session: ").strip()
        session_dir = sessions[int(choice)-1]
    else:
        session_dir = PAS_DIR / session_name

    meta_path = session_dir / 'frame_metadata.json'
    if not meta_path.exists():
        print(f"No {meta_path}"); sys.exit(1)

    with open(meta_path) as f:
        metadata = json.load(f)

    server_ref = {
        'session_dir': session_dir,
        'metadata': metadata,
        'meta_path': meta_path
    }
    Handler.server_ref = server_ref

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"Gripper Tracker running at http://localhost:{PORT}", flush=True)
        print(f"Session: {session_dir.name} ({len(metadata)} frames)", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()
