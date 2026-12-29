"""Flat lay of all pieces at their true relative size. python3 layout.py flat.json sheet.json
Rings in the corners and at the sides, frame on the diagonal, everything else evenly spaced around it, small bits next to the part they belong to. Nothing lies inside anything."""
import json, math, re, sys
import numpy as np
I = {p['id']: p for p in json.load(open(sys.argv[1]))}; C = .005; GAP = .017; W, H = 2.62, 2.20; nx, ny = round(W / C), round(H / C)
occ = np.zeros((ny, nx), bool); X, Y = np.meshgrid((np.arange(nx) + .5) * C - W / 2, (np.arange(ny) + .5) * C - H / 2); out = {}
def slot(i, x, y, turn=0): p = I[i]; c, s = math.cos(turn / 2), math.sin(turn / 2); a, b, z, w = p['q']; q = [c * a - s * b, c * b + s * a, c * z + s * w, c * w - s * z]; f = abs(math.sin(turn)) > .5; out[i] = dict(q=q, mid=p['mid'], at=[x, y, 0], w=p['h'] if f else p['w'], h=p['w'] if f else p['h'])
def ring(i, x, y): r = max(I[i]['w'], I[i]['h']) / 2; slot(i, x, y); occ[np.hypot(X - x, Y - y) < r + GAP] = True
R = .349; ex, ey = W / 2 - R, H / 2 - R
for i, x, y in (('wf_tyre', -ex, ey), ('wr_tyre', ex, -ey), ('wf_rim', ex, ey), ('wr_rim', -ex, -ey), ('wf_tube', -ex, 0), ('wr_tube', ex, 0)): ring(i, x, y)
# frame: rear axle to head tube on the diagonal
P = np.array(I['frame']['pts']); t = math.radians(12.5); rot = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]); Q = P @ rot.T; mid = (Q.min(0) + Q.max(0)) / 2; m0 = rot.T @ mid
out['frame'] = dict(q=[0, 0, math.sin(t / 2), math.cos(t / 2)], mid=[*m0, 0], at=[0, 0.02, 0], w=float(np.ptp(Q[:, 0])), h=float(np.ptp(Q[:, 1])))
F = Q - mid + [0, .02]
def hull(p):
    p = sorted(map(tuple, p)); h = []
    for seq in (p, p[::-1]):
        k = len(h)
        for q in seq:
            while len(h) - k >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0: h.pop()
            h.append(q)
        h.pop()
    return h
h = hull(F); inside = np.ones_like(occ)
for a, b in zip(h, h[1:] + h[:1]): L = math.hypot(b[0] - a[0], b[1] - a[1]); inside &= ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / L > -GAP
occ |= inside
def place(i, ax, ay, turn=0, wx=1, wy=1):
    p = I[i]; w, hh = (p['h'], p['w']) if turn else (p['w'], p['h']); a, b = max(1, math.ceil((w + 2 * GAP) / C)), max(1, math.ceil((hh + 2 * GAP) / C)); S = np.zeros((ny + 1, nx + 1), int); S[1:, 1:] = occ.cumsum(0).cumsum(1)
    n = S[b:, a:] - S[:-b, a:] - S[b:, :-a] + S[:-b, :-a]; cx, cy = X[0, :n.shape[1]] + (a - 1) * C / 2, Y[:n.shape[0], 0] + (b - 1) * C / 2
    d = np.hypot((cx[None] - ax) * wx, (cy[:, None] - ay) * wy); d[n > 0] = 1e9; j = np.unravel_index(d.argmin(), d.shape)
    if d[j] > 1e8: raise SystemExit('no room for ' + i)
    x, y = cx[j[1]], cy[j[0]]; slot(i, float(x), float(y), math.pi / 2 if turn else 0); occ[j[0]:j[0] + b - round(GAP / C), j[1]:j[1] + a - round(GAP / C)] = True; occ[j[0] + round(GAP / C):j[0] + b, j[1] + round(GAP / C):j[1] + a] = True
    return x, y
L = lambda s: [f'lever{s}_{k}' for k in ('body', 'hood', 'blade', 'paddle', 'clamp', 'bolt')]
place('chain', 0, -H / 2, wy=4); place('bar', 0, H / 2, wy=3)
# big parts first, each with a home; then the small ones next to their parent
HOME = dict(fork=(-.45, .55), saddle=(-.45, .85), post=(-.45, .7), stem=(.12, .5), tapeL=(-.3, .95), tapeR=(.3, .95), leverL_body=(-.45, .95), leverR_body=(.5, .95), headlight=(-.02, .5), phone=(.3, .5), taillight=(-.1, .62), cupUp=(.45, .7), cupLo=(.5, .65),
  lock=(-.5, .3), lockunit=(-.55, .3), cage=(-.5, .1), clipguard=(-.6, .4), collar=(-.35, .6), crankR=(-.1, -.7), ring=(-.25, -.7), crankL=(.1, -.8), dork=(.3, -.75), cog7=(.4, -.7), pedalR=(-.45, -.8), pedalL=(-.3, -.85), cupR=(0, -.65), cupL=(.08, -.65), rd_body=(.55, -.6), wf_qr=(.55, .4), wr_qr=(.6, .3),
  bf_yarm=(.45, -.1), bf_carm=(.5, 0), br_yarm=(.5, -.35), br_carm=(.55, -.25), cableF_cable=(-.6, -.35), cableR_cable=(-.45, -.45), cableS_cable=(-.6, -.55), cableF_housing1=(-.6, -.2), cableR_housing1=(-.5, -.3), cableS_housing1=(-.5, -.5))
FORCE = {}
KIN = [(r'leverL_', 'leverL_body'), (r'leverR_', 'leverR_body'), (r'(plug|finish)L', 'tapeL'), (r'(plug|finish)R', 'tapeR'), (r'(face|stembolt|topcap|capbolt|spacers)', 'stem'), (r'saddle|rocker', 'saddle'), (r'collar', 'collar'), (r'lockframe', 'lock'), (r'cagebolt', 'cage'), (r'ringbolt', 'ring'), (r'(crankcap|pinchL)', 'crankL'), (r'(cog|cass)', 'cog7'), (r'rd_', 'rd_body'),
  (r'bf_', 'bf_yarm'), (r'br_', 'br_yarm'), (r'cableF_', 'cableF_housing1'), (r'cableR_', 'cableR_housing1'), (r'cableS_', 'cableS_housing1'), (r'wf_', 'wf_qr'), (r'wr_', 'wr_qr')]
todo = [i for i in I if i not in out and not I[i].get('stay')]; size = lambda i: I[i]['w'] * I[i]['h'] + .02 * max(I[i]['w'], I[i]['h'])
for i in sorted((i for i in todo if i in HOME), key=size, reverse=True):
    best = i in ('fork', 'post', 'lockunit', 'crankL') and I[i]['w'] > .15 and i == 'fork'; place(i, *HOME[i], turn=1 if best else 0)
for i in sorted((i for i in todo if i not in HOME), key=size, reverse=True): k = next((b for a, b in KIN if re.match(a, i)), None); x, y = out[k]['at'][:2] if k else (0, 0); place(i, x, y)
# even out the spacing: every loose piece drifts to the middle of the free space around it
ids = [i for i in out if i != 'frame' and not re.match(r'w[fr]_(tyre|tube|rim)$', i) and i != 'chain']; rings = [(out[i]['at'][0], out[i]['at'][1], out[i]['w'] / 2) for i in out if re.match(r'w[fr]_(tyre|tube|rim)$', i)]; edge = [(a, b) for a, b in zip(h, h[1:] + h[:1])]
def push(i, x, y):
    o = out[i]; hw, hh = o['w'] / 2, o['h'] / 2; fx = fy = 0; near = 9
    def add(dx, dy, g):
        nonlocal fx, fy, near
        near = min(near, g)
        if g < .12: k = (.12 - g) ** 2 / (math.hypot(dx, dy) or 1); fx += dx * k; fy += dy * k
    for j, q in out.items():
        if j == i or j == 'frame' or re.match(r'w[fr]_(tyre|tube|rim)$', j): continue
        dx, dy = x - q['at'][0], y - q['at'][1]; gx, gy = abs(dx) - hw - q['w'] / 2, abs(dy) - hh - q['h'] / 2; g = math.hypot(max(gx, 0), max(gy, 0)) if gx > 0 or gy > 0 else max(gx, gy); add(dx if gx >= gy or gx > 0 else 0, dy if gy >= gx or gy > 0 else 0, g)
    for rx, ry, r in rings:
        px, py = min(max(rx, x - hw), x + hw), min(max(ry, y - hh), y + hh); add(px - rx, py - ry, math.hypot(px - rx, py - ry) - r)
    for a, b in edge:
        L = math.hypot(b[0] - a[0], b[1] - a[1]); nx_, ny_ = (b[1] - a[1]) / L, -(b[0] - a[0]) / L; g = (x - a[0]) * nx_ + (y - a[1]) * ny_ - abs(nx_) * hw - abs(ny_) * hh; T.append((g, nx_, ny_))
    g, nx_, ny_ = max(T); T.clear(); add(nx_, ny_, g)
    for g, dx, dy in ((x - hw + W / 2, 1, 0), (W / 2 - x - hw, -1, 0), (y - hh + H / 2, 0, 1), (H / 2 - y - hh, 0, -1)): near = min(near, g + .02)
    return fx, fy, near
T = []
for step in range(420):
    for i in ids:
        x, y = out[i]['at'][:2]; fx, fy, n0 = push(i, x, y)
        if i not in HOME and any(re.match(a, i) for a, b in KIN): # stay close to the part it belongs to
            k = out[next(b for a, b in KIN if re.match(a, i))]; dx, dy = k['at'][0] - x, k['at'][1] - y; d = math.hypot(dx, dy); g = max(abs(dx) - k['w'] / 2 - out[i]['w'] / 2, abs(dy) - k['h'] / 2 - out[i]['h'] / 2); p = .0009 * min(1, max(0, g - .03) / .1); fx += dx / (d or 1) * p; fy += dy / (d or 1) * p
        f = math.hypot(fx, fy)
        if f < 1e-6: continue
        s = min(.006, f * 4); a, b = x + fx / f * s, y + fy / f * s; n1 = push(i, a, b)[2]
        if n1 >= min(n0, .02) - 1e-9: out[i]['at'][:2] = [a, b]
lone = [i for i in ids if i not in HOME and not any(re.match(a, i) for a, b in KIN)]
gaps = sorted((round(push(i, *out[i]['at'][:2])[2] * 1000, 1), i) for i in ids); area = sum(out[i]['w'] * out[i]['h'] for i in ids)
fy = .343 + .3; json.dump(dict(box=[[-W / 2 + .06, -H / 2 + fy, -.05], [W / 2 + .06, H / 2 + fy, .05]], at={i: {**o, 'q': [round(v, 5) for v in o['q']], 'mid': [round(v, 5) for v in o['mid']], 'at': [round(o['at'][0] + .06, 4), round(o['at'][1] + fy, 4), 0], 'w': round(o['w'], 4), 'h': round(o['h'], 4)} for i, o in out.items()}), open(sys.argv[2], 'w'), separators=(',', ':'))
print('no home:', lone, '|', len(out), 'pieces; smallest gaps mm', gaps[:5], 'loose parts m2 %.2f' % area)
