"""relayout_f8d.py - filter_8th, textbook style taken from the user's
Wien-bridge drawing: 9-grid alignment, op-amp with IN- on the main line,
feedback row above, C2 + ground below, VCC/VEE rails, orthogonal wires."""
import sys
import xml.etree.ElementTree as ET

src, dst = sys.argv[1], sys.argv[2]
tree = ET.parse(src)
root = tree.getroot()
idmap = {e.attrib.get('ID'): e for e in root.iter() if e.attrib.get('ID')}


def norm(v):
    v = (v or '').replace('&amp;ASC', '').replace('&ASC', '')
    if '&UNI' in v:
        v = v.split('&UNI', 1)[1].split('_uc', 1)[0]
    return v.strip()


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
            val = norm(c.attrib['Output'])
            break
    pins = {}
    cods = []
    for it in inner.iter():
        if it.tag == 'Item' and it.attrib.get('Class') == 'CIITPinSymbolComp':
            ps = it.find('CIITPinSymbolComp')
            pname = norm(ps.attrib.get('PinName', ''))
            for sub in it.iter():
                if sub.tag == 'Item' and sub.attrib.get('Class') == 'CIITPinConnectorComp':
                    ced = conn2cod.get(sub.attrib.get('ID'))
                    if ced is not None:
                        pins.setdefault(pname, ced)
                        cods.append(ced)
    if not cods:
        continue
    cs = []
    for ce in cods:
        cp = ce.find('CODPinComp')
        cs.append((float(cp.attrib['CenterX']), float(cp.attrib['CenterY'])))
    cx = sum(p[0] for p in cs) / len(cs)
    cy = sum(p[1] for p in cs) / len(cs)
    comps.append(dict(name=nm, val=val, inner=inner, pins=pins, cods=cods, cx=cx, cy=cy))

for i, c in enumerate(comps):
    c['key'] = '%s#%d' % (c['name'], i)
name2c = {c['key']: c for c in comps}

# ---- union-find over CODPin ids
links = [e for e in root.iter()
         if e.attrib.get('Class') == 'CIITLinkComp' and e.tag == 'CIITLinkComp']
cod_all = {e.attrib['ID']: e for e in root.iter()
           if e.tag == 'Item' and e.attrib.get('Class') == 'CODPinComp'}
uf = {k: k for k in cod_all}
cod_center = {}
for k, e in cod_all.items():
    cp = e.find('CODPinComp')
    if cp is not None and 'CenterX' in cp.attrib:
        cod_center[k] = [float(cp.attrib['CenterX']), float(cp.attrib['CenterY'])]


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

# cod -> (comp, pinname)
cod2pin = {}
for c in comps:
    for pn, ce in c['pins'].items():
        cod2pin.setdefault(ce.attrib['ID'], (c, pn))
root_of = {k: find(k) for k in cod_all}

# ---------- adjacency by roots ----------
root2keys = {}
for c in comps:
    c['roots'] = {}
    for pn, ce in c['pins'].items():
        r = find(ce.attrib['ID'])
        c['roots'][pn] = r
        root2keys.setdefault(r, set()).add(c['key'])
adj = {c['key']: set() for c in comps}
for c in comps:
    for r in set(c['roots'].values()):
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


grounds = [c for c in comps if not c['val']]
gnd_roots = set()
for g in grounds:
    for ce in g['cods']:
        gnd_roots.add(find(ce.attrib['ID']))
v3 = one([c for c in comps if c['val'].startswith('1Vpk')])
v3_sig = None
for pn, ce in v3['pins'].items():
    if find(ce.attrib['ID']) not in gnd_roots:
        v3_sig = pn
v12 = [c for c in comps if c['val'] == '12V']

# ---------- stage detection ----------
STAGE_IN = ['7.8k', '6.62k', '4.42k', '1.55k']
STAGE_R3 = ['3.9k', '3.31k', '2.21k', '776.3']
STAGE_C2 = ['20.79nF', '28.93nF', '64.8nF', '525.43nF']
prev = v3
stages = []
for k in range(4):
    r_in = one(nbrs(prev, STAGE_IN[k]))
    r3 = one(nbrs(r_in, STAGE_R3[k]))
    r_fb = one([x for x in nbrs(r_in, STAGE_IN[k]) if x is not r_in])
    c2 = one(nbrs(r_in, STAGE_C2[k]))
    u = one([x for x in nbrs(r3) if len(x['pins']) == 5])
    c1 = one([x for x in nbrs(u, '10nF') if x is not c2])
    stages.append(dict(r_in=r_in, r3=r3, r_fb=r_fb, c2=c2, u=u, c1=c1))
    print('stage%d %s %s %s %s %s %s' % (k + 1, r_in['name'], r3['name'], r_fb['name'], c2['name'], u['name'], c1['name']))
    prev = u
rl = one(nbrs(stages[3]['u'], '100k'))

# ---------- orientation / pin geometry helper ----------
def pin_xy(ce):
    cp = ce.find('CODPinComp')
    return float(cp.attrib['CenterX']), float(cp.attrib['CenterY'])


def horiz(c):
    pts = [pin_xy(ce) for ce in c['cods']]
    if len(pts) < 2:
        return True
    return abs(pts[0][0] - pts[1][0]) >= abs(pts[0][1] - pts[1][1])


def move_comp(c, dx, dy):
    inner = c['inner']
    if 'Transformer-M20' in inner.attrib or 'Transformer-M21' in inner.attrib:
        inner.attrib['Transformer-M20'] = '%g' % (float(inner.attrib.get('Transformer-M20', 0)) + dx)
        inner.attrib['Transformer-M21'] = '%g' % (float(inner.attrib.get('Transformer-M21', 0)) + dy)
    else:
        for d in inner.iter():
            if d is inner or 'Transformer-M20' not in d.attrib:
                continue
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


def place(c, pt):
    """move comp so that its first pin sits at pt"""
    x, y = pin_xy(c['cods'][0])
    move_comp(c, pt[0] - x, pt[1] - y)


def place_pin(c, ce, pt):
    x, y = pin_xy(ce)
    move_comp(c, pt[0] - x, pt[1] - y)


def get_mat(d):
    return (float(d.attrib.get('Transformer-M00', 1)), float(d.attrib.get('Transformer-M01', 0)),
            float(d.attrib.get('Transformer-M10', 0)), float(d.attrib.get('Transformer-M11', 1)),
            float(d.attrib.get('Transformer-M20', 0)), float(d.attrib.get('Transformer-M21', 0)))


def clean(v):
    if abs(v) < 1e-5:
        return '0'
    if abs(abs(v) - 1) < 1e-5:
        return '1' if v > 0 else '-1'
    return '%g' % round(v, 3)


def set_mat(d, M):
    d.attrib['Transformer-M00'] = clean(M[0]); d.attrib['Transformer-M01'] = clean(M[1])
    d.attrib['Transformer-M10'] = clean(M[2]); d.attrib['Transformer-M11'] = clean(M[3])
    d.attrib['Transformer-M20'] = '%g' % round(M[4], 3)
    d.attrib['Transformer-M21'] = '%g' % round(M[5], 3)


def rotate_comp(c, rot):
    """left-multiply the whole component geometry by rotation rot=(a,b,c,d)
    about its centroid."""
    a, b, cc, d = rot
    pts = [pin_xy(ce) for ce in c['cods']]
    cen = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

    def newT(m):
        tx, ty = m[4] - cen[0], m[5] - cen[1]
        return (a * tx + b * ty + cen[0], cc * tx + d * ty + cen[1])

    def newM(m):
        return (a * m[0] + b * m[2], a * m[1] + b * m[3],
                cc * m[0] + d * m[2], cc * m[1] + d * m[3])

    inner = c['inner']
    if 'Transformer-M20' in inner.attrib:
        m = get_mat(inner)
        nm = newM(m) + newT(m)
        set_mat(inner, nm)
    else:
        for el in inner.iter():
            if el is inner or 'Transformer-M20' not in el.attrib:
                continue
            m = get_mat(el)
            # skip identity transforms (texts etc.): only rotate their position
            nM = newM(m) if not (abs(m[0] - 1) < 1e-4 and abs(m[3] - 1) < 1e-4 and abs(m[1]) < 1e-4 and abs(m[2]) < 1e-4) else m
            nT = newT(m)
            set_mat(el, nM[:4] + nT)
    for ce in c['cods']:
        cp = ce.find('CODPinComp')
        x, y = float(cp.attrib['CenterX']), float(cp.attrib['CenterY'])
        tx, ty = x - cen[0], y - cen[1]
        cp.attrib['CenterX'] = '%g' % round(a * tx + b * ty + cen[0], 3)
        cp.attrib['CenterY'] = '%g' % round(cc * tx + d * ty + cen[1], 3)
    c['cx'], c['cy'] = cen


for c in comps:
    print('%-5s %-10s horiz=%s pins=%s' % (c['name'], c['val'], horiz(c), [tuple(round(v) for v in pin_xy(ce)) for ce in c['cods']]))

# ============ layout ============
YMID = 360.0
YFB = YMID - 90.0     # feedback resistor row
YC1 = YMID - 54.0     # C1 row
YC2 = YMID + 54.0     # C2 row
YVCC = YMID - 135.0   # 225
YVEE = YMID + 135.0   # 495
A = [180.0 + 180.0 * k for k in range(4)]


def left_pin(c):
    """the pin with the smallest x (after rotation)"""
    return min(c['cods'], key=lambda ce: pin_xy(ce)[0])


def place_left(c, pt):
    """move so that the leftmost pin is at pt (y also forced)"""
    ce = left_pin(c)
    x, y = pin_xy(ce)
    move_comp(c, pt[0] - x, pt[1] - y)


def opamp_pin(c, sub):
    for pn, ce in c['pins'].items():
        if sub in pn:
            return ce
    return None


ROT_CW = (0, 1, -1, 0)


def make_horizontal(c):
    """if the 2-pin part is vertical, rotate it by 90 deg"""
    pts = [pin_xy(ce) for ce in c['cods']]
    if abs(pts[0][0] - pts[1][0]) >= abs(pts[0][1] - pts[1][1]):
        return
    rotate_comp(c, ROT_CW)
    # check: if still vertical (should not happen) rotate again
    pts = [pin_xy(ce) for ce in c['cods']]
    print('   rotated %s -> pins %s' % (c['name'], [tuple(round(v) for v in p) for p in pts]))


for k, st in enumerate(stages):
    x0 = A[k]
    for key, ty in (('r_in', YMID), ('r3', YMID), ('r_fb', YFB), ('c1', YC1), ('c2', YC2)):
        c = st[key]
        make_horizontal(c)

    place_left(st['r_in'], (x0 - 45, YMID))
    place_left(st['r3'], (x0, YMID))
    place_left(st['r_fb'], (x0, YFB))
    place_left(st['c1'], (x0 + 90, YC1))
    place_left(st['c2'], (x0, YC2))
    ce = opamp_pin(st['u'], 'IN-')
    place_pin(st['u'], ce, (x0 + 90, YMID - 18))

# load resistor RL
make_horizontal(rl)
place_left(rl, (A[3] + 180, YMID))

# input source V3
sig = None
for pn, ce in v3['pins'].items():
    if find(ce.attrib['ID']) not in gnd_roots:
        sig = ce
place_pin(v3, sig, (90, YMID))

# supply sources : vcc rail = net of the op-amps VS+ pins, vee = VS-
op0 = stages[0]['u']
vcc_root = find(opamp_pin(op0, 'VS+').attrib['ID'])
vee_root = find(opamp_pin(op0, 'VS-').attrib['ID'])
for s in v12:
    tgt = None
    for pn, ce in s['pins'].items():
        if find(ce.attrib['ID']) not in gnd_roots:
            tgt = ce
    if tgt is None:
        continue
    r = find(tgt.attrib['ID'])
    y = YVCC if r == vcc_root else YVEE
    place_pin(s, tgt, (0, y))

for c in comps:
    print('%-5s val=%-10s pins=%s' % (c['name'], c['val'], [tuple(round(v) for v in pin_xy(ce)) for ce in c['cods']]))

# grounds: put below the pin they are wired to
cod2c = {}
for c in comps:
    for ce in c['cods']:
        cod2c[ce.attrib['ID']] = c
for g in grounds:
    gid = g['cods'][0].attrib['ID']
    part = None
    for e in links:
        if e.attrib.get('Connect1') == gid:
            part = e.attrib.get('Connect2')
        elif e.attrib.get('Connect2') == gid:
            part = e.attrib.get('Connect1')
        if part:
            break
    if part is None or part not in cod_center:
        continue
    # refresh partner position
    pc = cod2c.get(part)
    if pc is not None:
        px, py = pin_xy([ce for ce in pc['cods'] if ce.attrib['ID'] == part][0])
    else:
        continue
    gx, gy = pin_xy(g['cods'][0])
    move_comp(g, px - gx, (py + 27) - gy)
    cod_center[gid] = [px, py + 27]

# ---------- refresh cod positions ----------
cod_center = {}
for k, e in cod_all.items():
    cp = e.find('CODPinComp')
    if cp is not None and 'CenterX' in cp.attrib:
        cod_center[k] = [float(cp.attrib['CenterX']), float(cp.attrib['CenterY'])]

pin_cods = set()
for c in comps:
    for ce in c['cods']:
        pin_cods.add(ce.attrib['ID'])
net_pin_pts = {}
for k in pin_cods:
    r = root_of[k]
    net_pin_pts.setdefault(r, []).append(tuple(cod_center[k]))
anch = {r: (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        for r, pts in net_pin_pts.items()}
for k in cod_all:
    if k in pin_cods or k not in cod_center:
        continue
    r = root_of[k]
    if r in anch:
        cod_center[k] = [anch[r][0], anch[r][1]]
        el = cod_all[k].find('CODPinComp')
        if el is not None and 'CenterX' in el.attrib:
            el.attrib['CenterX'] = '%g' % anch[r][0]
            el.attrib['CenterY'] = '%g' % anch[r][1]


def dedup(pts):
    out = []
    for p in pts:
        if not out or abs(out[-1][0] - p[0]) > 1e-6 or abs(out[-1][1] - p[1]) > 1e-6:
            out.append(p)
    return out


def elbow(A_, B_):
    if abs(A_[0] - B_[0]) < 1e-6 or abs(A_[1] - B_[1]) < 1e-6:
        return [A_, B_]
    if abs(B_[0] - A_[0]) >= abs(B_[1] - A_[1]):
        return [A_, (B_[0], A_[1]), B_]
    return [A_, (A_[0], B_[1]), B_]


def rail(A_, B_, y):
    return dedup([A_, (A_[0], y), (B_[0], y), B_])


def star(A_, B_, an):
    pts = [A_]
    if abs(A_[0] - an[0]) > 1e-6:
        pts.append((an[0], A_[1]))
    pts.append(an)
    if abs(B_[0] - an[0]) > 1e-6:
        pts.append((an[0], B_[1]))
    pts.append(B_)
    return dedup(pts)


def fmt(v):
    return '%g' % (round(v, 3) + 0.0)


tot = 0.0
nb = 0
nlink = 0
for e in links:
    a, b = e.attrib.get('Connect1'), e.attrib.get('Connect2')
    pts = e.find('Points')
    if pts is None or a not in cod_center or b not in cod_center:
        continue
    A_, B_ = tuple(cod_center[a]), tuple(cod_center[b])
    r = root_of[a]
    if r == vcc_root:
        route = rail(A_, B_, YVCC)
    elif r == vee_root:
        route = rail(A_, B_, YVEE)
    elif r in gnd_roots:
        route = elbow(A_, B_)
    elif len(net_pin_pts.get(r, ())) <= 2:
        route = elbow(A_, B_)
    else:
        route = star(A_, B_, anch[r])
    for ch in list(pts):
        pts.remove(ch)
    for (x, y) in route:
        ET.SubElement(pts, 'Item', {'X': fmt(x), 'Y': fmt(y)})
    tot += sum(abs(route[i + 1][0] - route[i][0]) + abs(route[i + 1][1] - route[i][1])
               for i in range(len(route) - 1))
    nb += len(route) - 2
    nlink += 1

print('links %d bends %d length %.0f' % (nlink, nb, tot))
tree.write(dst, encoding='ascii', xml_declaration=True)
print('written', dst)




