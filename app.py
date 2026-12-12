from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import os, time

KEYS = set(os.environ.get("LAB_KEYS", "LAB-PRO-2026,TEST-KEY-01").split(","))
DEVS = {}
cl = lambda v, a, b: max(a, min(b, int(round(v))))

def calc_profile(q):
    ram = int(q.get("ram", ["4"])[0])
    hz = int(q.get("hz", ["60"])[0])
    dpi = int(q.get("dpi", ["320"])[0])
    gyro = q.get("gyro", ["1"])[0] == "1"
    net = q.get("net", ["WIFI"])[0]
    tier = "ANDROID_FLAGSHIP_PRO" if (ram >= 6 and hz >= 90) else "ANDROID_BALANCED"
    fps = 90 if hz >= 90 else 60
    sc = (320.0 / dpi if dpi > 0 else 1.0) * (1.0 + (hz - 60) / 300.0)
    ng = f"Cam:{cl(102*sc,80,150)} | RD:{cl(53*sc,40,80)} | 2x:{cl(40*sc,30,65)} | 3x:{cl(29*sc,20,50)} | 4x:{cl(22*sc,15,40)} | 6x:{cl(16*sc,10,30)} | 8x:{cl(11*sc,8,22)}"
    gy = f"[HW] Cam:{cl(280+(hz-90)*0.4,240,320)} | RD:{cl(266+(hz-90)*0.4,220,310)} | 2x:238 | 3x:209 | 4x:176 | 6x:114 | 8x:81" if gyro else "NO HW GYRO"
    pk = f"ADS RD:{cl(52*sc,40,80)} | 3x:{cl(29*sc,20,50)} | 4x:{cl(22*sc,15,40)} | Gyro RD:295 | 3x:235 | 4x:195"
    dns = "one.one.one.one" if net == "WIFI" else "dns.google"
    return tier, fps, ng, gy, pk, dns
class CloudLab(BaseHTTPRequestHandler):
    def send_txt(self, code, txt, ctype="text/plain"):
        self.send_response(code); self.send_header("Content-Type", ctype); self.end_headers()
        self.wfile.write(txt.encode())
    def do_GET(self):
        p = urlparse(self.path); q = parse_qs(p.query)
        if p.path == "/health": return self.send_txt(200, "OK")
        if p.path == "/":
            rows = "".join(f"<tr><td>{k}</td><td>{v['game']}</td><td>{v['temp']}C</td><td>{v['tier']}</td><td>{v['net']}</td></tr>" for k, v in DEVS.items()) or "<tr><td colspan=5>Waiting for devices...</td></tr>"
            h = f"<html><body style='font-family:sans-serif;background:#111;color:#0f0;padding:18px'><h2>GAMELAB CLOUD // TRACK 3</h2><table border=1 cellpadding=8 style='border-color:#0f0;color:#fff'><tr><th>Model</th><th>Game</th><th>Temp</th><th>Tier</th><th>Net</th></tr>{rows}</table></body></html>"
            return self.send_txt(200, h, "text/html")
        if q.get("key", [""])[0] not in KEYS: return self.send_txt(403, "STATUS=DENIED\n")
        mdl = q.get("model", ["UNKNOWN"])[0]
        if p.path == "/lab/profile":
            tier, fps, ng, gy, pk, dns = calc_profile(q)
            DEVS[mdl] = {"game": "READY", "temp": "--", "tier": tier, "net": q.get("net", ["WIFI"])[0], "ts": int(time.time())}
            out = f"STATUS=OK\nTIER={tier}\nTARGET_FPS={fps}\nDOWNSCALE=1.0\nTRIM_SIZE=512M\nPTR_SPEED=7\nLPT=110\nMPT=85\nDNS_HOST={dns}\nSENSI_NONGYRO=\"{ng}\"\nSENSI_GYRO=\"{gy}\"\nSENSI_PKG=\"{pk}\"\n"
            return self.send_txt(200, out)
        if p.path == "/lab/report":
            DEVS[mdl] = {"game": q.get("game", ["IDLE"])[0], "temp": q.get("temp", ["--"])[0], "tier": q.get("tier", ["ACTIVE"])[0], "net": q.get("net", ["--"])[0], "ts": int(time.time())}
            return self.send_txt(200, "STATUS=REPORTED\n")
        self.send_txt(404, "NOT_FOUND\n")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8090"))
    HTTPServer(("0.0.0.0", port), CloudLab).serve_forever()
