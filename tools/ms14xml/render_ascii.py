"""render_ascii.py - quick ASCII sketch of the schematic geometry from the
decompressed .xml (so I can 'see' layout without images)."""
import sys
import xml.etree.ElementTree as ET

src = sys.argv[1]
root = ET.parse(src).getroot()
idmap = {e.attrib.get('ID'): e for e in root.iter() if e.attrib.get('ID')}

# wires
segs = []
for e in root.iter():
    if e.attrib.get('Class') == 'CIITLinkComp' and e.tag == 'CIITLinkComp':
        pts = [(float(p.attrib['X']), float(p.attrib['Y'])) for p in e.find('Points')]
        for i in range(len(pts) - 1):
            segs.append((pts[i], pts[i + 1]))

# components (name, pin centers)
comps = []
conn2cod = {}
for e in root.iter():
    if e.tag == 'Item' and e.attrib.get('Class') == 'CODPinComp':
        inner = e.find('CODPinComp')
        cl = inner.find('ConnectList') if inner is not None else None
        if cl is None:
            continue
        for it in cl.findall('Item'):
            conn2cod[it.attrib.get('ID')] = e
for e in root.iter():
    if not (e.tag == 'CiComponent' and e.attrib.get('Class') == 'CiComponent'):
        continue
    nm = (e.attrib.get('LocalName') or '').replace('&ASC', '')
    sid = e.attrib.get('SymCompID')
    if not sid or sid == '0' or sid not in idmap:
        continue
    inner = idmap[sid].find('CIITSymbolComp')
    if inner is None:
        continue
    pts = []
    for it in inner.iter():
        if it.tag == 'Item' and it.attrib.get('Class') == 'CIITPinConnectorComp':
            ced = conn2cod.get(it.attrib.get('ID'))
            if ced is not None:
                cp = ced.find('CODPinComp')
                pts.append((float(cp.attrib['CenterX']), float(cp.attrib['CenterY'])))
    if pts:
        comps.append((nm, pts))

xs = [p[0] for s in segs for p in s] + [p[0] for c in comps for p in c[1]]
ys = [p[1] for s in segs for p in s] + [p[1] for c in comps for p in c[1]]
x0, x1 = min(xs) - 20, max(xs) + 20
y0, y1 = min(ys) - 20, max(ys) + 20
W, H = 160, 46
sx = (x1 - x0) / (W - 1)
sy = (y1 - y0) / (H - 1)
grid = [[' '] * W for _ in range(H)]


def put(x, y, ch, over=False):
    cx = int(round((x - x0) / sx))
    cy = int(round((y - y0) / sy))
    if 0 <= cx < W and 0 <= cy < H:
        if over or grid[cy][cx] == ' ':
            grid[cy][cx] = ch


for (a, b) in segs:
    n = int(max(abs(b[0] - a[0]) / sx, abs(b[1] - a[1]) / sy)) + 1
    for i in range(n + 1):
        t = i / max(n, 1)
        put(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, '.')
for nm, pts in comps:
    cxm = sum(p[0] for p in pts) / len(pts)
    cym = sum(p[1] for p in pts) / len(pts)
    ch = nm[0]
    put(cxm, cym, ch, over=True)

print('bbox x %.0f..%.0f  y %.0f..%.0f  comps=%d segs=%d' % (x0, x1, y0, y1, len(comps), len(segs)))
for row in grid:
    print(''.join(row))
