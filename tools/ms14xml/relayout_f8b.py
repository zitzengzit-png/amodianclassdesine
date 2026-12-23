"""relayout_f8b.py - tidy layout (1) : filter_8th
main chain in one row; sources on top row; compact wiring (L routes)."""
import sys
import xml.etree.ElementTree as ET

src, dst = sys.argv[1], sys.argv[2]
DRY = len(sys.argv) > 3 and sys.argv[3] == 'dry'
tree = ET.parse(src)
root = tree.getroot()
idmap = {e.attrib.get('ID'): e for e in root.iter() if e.attrib.get('ID')}


def norm(v):
    v = (v or '').replace('&amp;ASC', '').replace('&ASC', '')
    if '&UNI' in v:
        v = v.split('&UNI', 1)[1].split('_uc', 1)[0]
    return v.strip()


# ---------- parse components ----------
conn2cod = {}
for e in root.iter():
    if e.tag == 'Item' and e.attrib.get('Class') == 'CODPinComp':
        inner = e.find('CODPinComp')
        cl = inner.find('ConnectList') if inner is not None else None
        if cl is None:
            continue
        for it in cl.findall('Item'):
            conn2cod[it.attrib.get('ID')] = e

comps = []
for e in root.iter():
    if not (e.tag == 'CiComponent' and e.attrib.get('Class') == 'CiComponent'):
        continue
    nm = norm(e.attrib.get('LocalName'))
    sid = e.attrib.get('SymCompID')
    if not sid or sid == '0':
        continue
    sw = idmap.get(sid)
    if sw is None:
        continue
    inner = sw.find('CIITSymbolComp')
    if inner is None:
        continue
    val = ''
    for c in inner.iter():
        if c.attrib.get('Class') == 'CIITSymTextCompValue' and c.attrib.get('Output'):
            val = norm(c.attrib.get('Output'))
            break
    cods = []
    for it in inner.iter():
        if it.tag == 'Item' and it.attrib.get('Class') == 'CIITPinConnectorComp':
            ced = conn2cod.get(it.attrib.get('ID'))
            if ced is not None:
                cods.append(ced)
    cs = []
    for ce in cods:
        cp = ce.find('CODPinComp')
        cs.append((float(cp.attrib['CenterX']), float(cp.attrib['CenterY'])))
    cx = sum(p[0] for p in cs) / len(cs) if cs else 0
    cy = sum(p[1] for p in cs) / len(cs) if cs else 0
    comps.append(dict(name=nm, val=val, inner=inner, cods=cods, cx=cx, cy=cy, orig=(cx, cy)))

for i, c in enumerate(comps):
    c['key'] = '%s#%d' % (c['name'], i)
name2c = {c['key']: c for c in comps}

# ---------- links & union-find nets ----------
links = []
for e in root.iter():
    if e.attrib.get('Class') == 'CIITLinkComp' and e.tag == 'CIITLinkComp':
        links.append(e)
cod_all = {e.attrib['ID']: e for e in root.iter()
           if e.tag == 'Item' and e.attrib.get('Class') == 'CODPinComp'}
uf = {k: k for k in cod_all}


def find(x):
    while uf[x] != x:
        uf[x] = uf[uf[x]]
        x = uf[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        uf[ra] = rb


for e in links:
    a, b = e.attrib.get('Connect1'), e.attrib.get('Connect2')
    if a in uf and b in uf:
        union(a, b)
for k, e in cod_all.items():
    ci = e.find('CODPinComp')
    cl = ci.find('ConnectList') if ci is not None else None
    if cl is None:
        continue
    for it in cl.findall('Item'):
        t = it.attrib.get('ID')
        if t in uf:
            union(k, t)

root2keys = {}
for c in comps:
    c['roots'] = set(find(ce.attrib['ID']) for ce in c['cods'])
    for r in c['roots']:
        root2keys.setdefault(r, set()).add(c['key'])
adj = {c['key']: set() for c in comps}
for c in comps:
    for r in c['roots']:
        for k in root2keys[r]:
            if k != c['key'] and k in name2c:
                adj[c['key']].add(k)


def nbrs(c, val=None):
    r = [name2c[k] for k in adj[c['key']]]
    if val is not None:
        r = [x for x in r if x['val'] == val]
    return r


def one(lst):
    return lst[0] if lst else None


# ---------- stage assignment for filter_8th ----------
STAGE_IN = ['7.8k', '6.62k', '4.42k', '1.55k']
STAGE_R3 = ['3.9k', '3.31k', '2.21k', '776.3']
STAGE_C2 = ['20.79nF', '28.93nF', '64.8nF', '525.43nF']
STAGE_U = [None] * 4

v3 = one([c for c in comps if c['val'].startswith('1Vpk')])
prev = v3
stages = []
for k in range(4):
    r_in = one(nbrs(prev, STAGE_IN[k]))
    r3 = one(nbrs(r_in, STAGE_R3[k]))
    r_fb = one([x for x in nbrs(r_in, STAGE_IN[k]) if x is not r_in])
    c2 = one(nbrs(r_in, STAGE_C2[k]))
    u = one([x for x in nbrs(r3) if len(x['cods']) == 5])
    c1 = one([x for x in nbrs(u, '10nF') if x is not c2])
    stages.append(dict(r_in=r_in, r3=r3, r_fb=r_fb, c2=c2, u=u, c1=c1))
    print('stage%d: R_in=%s R3=%s R_fb=%s C2=%s U=%s C1=%s' %
          (k + 1, r_in['name'], r3['name'], r_fb['name'], c2['name'], u['name'], c1 and c1['name']))
    prev = u
rl = one(nbrs(stages[3]['u'], '100k'))
print('RL:', rl and rl['name'])
print('sources:', [(c['name'], c['val']) for c in comps if c['val'] in ('12V',) or c['val'].startswith('1Vpk')])
print('grounds:', [c['name'] for c in comps if not c['val']])

# ================= layout =================
YMID, YTOP = 450.0, 110.0
X0, W = 150.0, 560.0
targets = {}
for k, st in enumerate(stages):
    x0 = X0 + k * W
    targets[st['r_in']['key']] = (x0, YMID)
    targets[st['r3']['key']] = (x0 + 130, YMID)
    targets[st['r_fb']['key']] = (x0 + 130, YMID - 180)
    targets[st['c1']['key']] = (x0 + 270, YMID - 180)
    targets[st['c2']['key']] = (x0 + 270, YMID)
    targets[st['u']['key']] = (x0 + 400, YMID)
targets[rl['key']] = (X0 + 4 * W + 90, YMID)
src = {c['val']: c for c in comps if c['val'] in ('12V',)}
v1 = v3 and [c for c in comps if c['val'] == '12V']
targets[v3['key']] = (X0, YTOP)
if len(v1) >= 2:
    targets[v1[0]['key']] = (X0 + 260, YTOP)
    targets[v1[1]['key']] = (X0 + 430, YTOP)
grounds = [c for c in comps if not c['val']]


def move_comp(c, dx, dy):
    """translate a component by (dx,dy) in the XML"""
    inner = c['inner']
    if 'Transformer-M20' in inner.attrib or 'Transformer-M21' in inner.attrib:
        inner.attrib['Transformer-M20'] = '%g' % (float(inner.attrib.get('Transformer-M20', 0)) + dx)
        inner.attrib['Transformer-M21'] = '%g' % (float(inner.attrib.get('Transformer-M21', 0)) + dy)
    else:
        for d in inner.iter():
            if d is inner:
                continue
            if 'Transformer-M20' in d.attrib:
                m20 = float(d.attrib.get('Transformer-M20', 0))
                m21 = float(d.attrib.get('Transformer-M21', 0))
                if abs(m20) < 1e-9 and abs(m21) < 1e-9:
                    continue
                d.attrib['Transformer-M20'] = '%g' % (m20 + dx)
                d.attrib['Transformer-M21'] = '%g' % (m21 + dy)
    for ce in c['cods']:
        cp = ce.find('CODPinComp')
        cp.attrib['CenterX'] = '%g' % (float(cp.attrib['CenterX']) + dx)
        cp.attrib['CenterY'] = '%g' % (float(cp.attrib['CenterY']) + dy)
    c['cx'] += dx
    c['cy'] += dy


for c in comps:
    t = targets.get(c['key'])
    if t is None:
        continue
    dx, dy = t[0] - c['cx'], t[1] - c['cy']
    print('move %-4s by (%7.1f,%7.1f) -> (%g,%g)' % (c['name'], dx, dy, t[0], t[1]))
    if not DRY:
        move_comp(c, dx, dy)

# grounds: put below a neighbour component
for gi, g in enumerate(grounds):
    nb = [name2c[k] for k in adj[g['key']]]
    nb = [x for x in nb if x['val']] or nb
    if not nb:
        continue
    partner = nb[0]
    tx = partner['cx'] + (10 * (gi % 4))
    ty = partner['cy'] + 90
    dx, dy = tx - g['cx'], ty - g['cy']
    if not DRY:
        move_comp(g, dx, dy)
    print('ground -> (%g,%g) near %s' % (tx, ty, partner['name']))

# ================= re-route links =================
cod_center = {}
for k, e in cod_all.items():
    cp = e.find('CODPinComp')
    if cp is None or 'CenterX' not in cp.attrib or 'CenterY' not in cp.attrib:
        continue
    cod_center[k] = (float(cp.attrib['CenterX']), float(cp.attrib['CenterY']))


def fmt(v):
    return '%g' % (round(v, 3) + 0.0)


for e in links:
    a, b = e.attrib.get('Connect1'), e.attrib.get('Connect2')
    pts = e.find('Points')
    if pts is None or a not in cod_center or b not in cod_center:
        continue
    A, B = cod_center[a], cod_center[b]
    if abs(A[0] - B[0]) < 1e-6 or abs(A[1] - B[1]) < 1e-6:
        route = [A, B]
    elif abs(B[0] - A[0]) >= abs(B[1] - A[1]):
        route = [A, (B[0], A[1]), B]
    else:
        route = [A, (A[0], B[1]), B]
    for ch in list(pts):
        pts.remove(ch)
    for (x, y) in route:
        ET.SubElement(pts, 'Item', {'X': fmt(x), 'Y': fmt(y)})

if not DRY:
    tree.write(dst, encoding='ascii', xml_declaration=True)
    print('written', dst)

