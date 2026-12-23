"""relayout_f8f.py - textbook layout for the imported filter_8th schematic
(4 x MFB 2nd-order low-pass stages with LM324, 8th order Butterworth).

usage: python relayout_f8f.py <in.xml> <out.xml>

Only geometry is rewritten (component placement + rotation, wire polylines,
label positions).  The electrical connectivity - link <-> CODPinComp <->
junction ids, pin connectors, CiNode netlist - is not touched.
"""
import sys
import mslib

SRC = sys.argv[1] if len(sys.argv) > 1 else 'v2/f8_fresh.xml'
DST = sys.argv[2] if len(sys.argv) > 2 else 'v2/f8_new.xml'

# ---------------------------------------------------------------- layout numbers
# all values are Multisim drawing units (grid = 9)
PITCH = 207          # distance between two stage origins
AX0 = 108            # x of node "A" of stage 0
XL = 27              # x of the sources (AC source, VCC / VEE batteries)
YM = 288             # main signal line (= op-amp IN- pin y)
YC1 = 198            # feedback capacitor C1 row
YFB = 126            # feedback resistor R_fb row
YVCC = 54            # VCC rail
YVEE = 522           # VEE rail
NSTAGE = 4
OXOFF = 63           # op-amp IN- x = AX + 63
ONOFF = 162          # output node x = AX + 162
# stage geometry (relative to AX = node A):
#   R_in : AX-45 .. AX        (input -> A)
#   R3   : AX .. AX+45        (A -> B, B = AX+45)
#   IN-  : AX+63              (op-amp, OUT at AX+153)
#   C1   : AX+45 .. AX+90 at row YC1   (B -> out)
#   R_fb : AX .. AX+45 at row YFB      (A -> out)
#   C2   : vertical at AX, from YM+18  (A -> gnd)
#   node O = (AX+162, YM-18) = next stage's R_in input pin
#
# reproduce:  python build_cir.py -> Multisim import of sim/cir/filter_8th.cir
#             -> cw.exe d filter_8th.ms14 fresh.xml
#             -> python relayout_f8f.py fresh.xml new.xml
#             -> cw.exe c new.xml filter_8th.ms14

m = mslib.Ms(SRC)
for _i, _c in enumerate(m.comps):
    _c['idx'] = _i

# ---------------------------------------------------------------- nets
uf = {k: k for k in m.nodes}


def find(x):
    while uf[x] != x:
        uf[x] = uf[uf[x]]
        x = uf[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        uf[ra] = rb


for l in m.links:
    if l['a'] in uf and l['b'] in uf:
        union(l['a'], l['b'])
for k, n in m.nodes.items():
    for t in n['conns']:
        if t in uf:
            union(k, t)

cod2pin = {}
for c in m.comps:
    for p in c['pins']:
        for cid in p['cods']:
            cod2pin[cid] = (c, p)

gnd_root = set()
for c in m.comps:
    if len(c['pins']) == 1:
        for cid in c['pins'][0]['cods']:
            gnd_root.add(find(cid))

root_text = {}
for k, n in m.nodes.items():
    if n['kind'] == 'junc' and n['text']:
        root_text.setdefault(find(k), n['text'])

ac = None
for c in m.comps:
    if len(c['pins']) == 2 and 'Vpk' in c['val']:
        ac = c
in_root = None
for p in ac['pins']:
    r = find(p['cods'][0])
    if r not in gnd_root:
        in_root = r


def net_name(root):
    if root in root_text:
        return root_text[root]
    if root in gnd_root:
        return 'gnd'
    if root == in_root:
        return 'in'
    return '?'


def pin_net(p):
    return net_name(find(p['cods'][0]))


def pin_by_net(comp, want):
    for p in comp['pins']:
        if pin_net(p) == want:
            return p
    raise KeyError('comp %s has no pin on net %s (%s)' % (
        comp['name'], want, [pin_net(p) for p in comp['pins']]))

# ---------------------------------------------------------------- classify parts
role = {}
opamp = {}
for c in m.comps:
    n = len(c['pins'])
    nets = [pin_net(p) for p in c['pins']]
    if n == 1:
        role[c['idx']] = ('GND',)
        continue
    if n == 5:
        k = int([x for x in nets if x.startswith('b')][0][1:]) - 1
        opamp[k] = c
        role[c['idx']] = ('U', k)
        continue
    s = set(nets)
    par = {}
    for x in nets:
        if len(x) >= 2 and x[0] in 'abo' and x[1:].isdigit():
            par[x[0]] = int(x[1:]) - 1
    if 'gnd' in s:
        if 'vcc' in s:
            role[c['idx']] = ('SRC_VCC',)
        elif 'vee' in s:
            role[c['idx']] = ('SRC_VEE',)
        elif 'in' in s:
            role[c['idx']] = ('SRC_AC',)
        elif 'o4' in s:
            role[c['idx']] = ('RL',)
        elif 'a' in par:
            role[c['idx']] = ('C2', par['a'])
        else:
            raise ValueError('unclassified gnd part %s %s' % (c['name'], nets))
    elif 'a' in par and 'b' in par and par['a'] == par['b']:
        role[c['idx']] = ('R3', par['a'])
    elif 'a' in par and 'o' in par and par['a'] == par['o']:
        role[c['idx']] = ('Rfb', par['a'])
    elif 'a' in par and 'o' in par and par['o'] == par['a'] - 1:
        role[c['idx']] = ('Rin', par['a'])
    elif 'a' in par and par['a'] == 0 and 'in' in s:
        role[c['idx']] = ('Rin', 0)
    elif 'b' in par and 'o' in par and par['b'] == par['o']:
        role[c['idx']] = ('C1', par['b'])
    else:
        raise ValueError('unclassified part %s %s' % (c['name'], nets))

by_role = {}
for c in m.comps:
    by_role.setdefault(role[c['idx']], []).append(c)
for r, cs in sorted(by_role.items(), key=lambda kv: str(kv[0])):
    print('%-14s %s' % (r, ' '.join('%s(%s)' % (c['name'], c['val']) for c in cs)))


def one(kind, k=None):
    if k is None:
        return by_role[(kind,)][0]
    return by_role[(kind, k)][0]


def stage_ax(k):
    return AX0 + PITCH * k


# ---------------------------------------------------------------- place parts
def place2(comp, net_a, pos_a, net_b, pos_b):
    pa = pin_by_net(comp, net_a)
    pb = pin_by_net(comp, net_b)
    dx = pos_b[0] - pos_a[0]
    dy = pos_b[1] - pos_a[1]
    wd = (1 if dx > 0 else (-1 if dx < 0 else 0), 1 if dy > 0 else (-1 if dy < 0 else 0))
    m.place_comp(comp, pa, pos_a, want_dir=wd)
    got = m.pin_xy(comp, pb)
    if abs(got[0] - pos_b[0]) > 0.01 or abs(got[1] - pos_b[1]) > 0.01:
        raise AssertionError('place2 %s: pin %s at %s want %s' % (
            comp['name'], net_b, got, pos_b))


for k in range(NSTAGE):
    ax = stage_ax(k)
    ox = ax + OXOFF
    u = opamp[k]
    m.place_pin(u, pin_by_net(u, 'b%d' % (k + 1)), (ox, YM))
    place2(one('Rin', k), 'in' if k == 0 else 'o%d' % k, (ax - 45, YM),
           'a%d' % (k + 1), (ax, YM))
    place2(one('R3', k), 'a%d' % (k + 1), (ax, YM), 'b%d' % (k + 1), (ax + 45, YM))
    place2(one('Rfb', k), 'a%d' % (k + 1), (ax, YFB), 'o%d' % (k + 1), (ax + 45, YFB))
    place2(one('C1', k), 'b%d' % (k + 1), (ax + 45, YC1), 'o%d' % (k + 1), (ax + 90, YC1))
    place2(one('C2', k), 'a%d' % (k + 1), (ax, YM + 18), 'gnd', (ax, YM + 63))

# ground symbols: one per component pin
gnd_comps = [c for c in m.comps if role[c['idx']] == ('GND',)]
gnd_targets = {}
for k in range(NSTAGE):
    ax = stage_ax(k)
    ox = ax + OXOFF
    gnd_targets[find(pin_by_net(opamp[k], 'gnd')['cods'][0])] = (ox, YM - 36)
    gnd_targets[find(pin_by_net(one('C2', k), 'gnd')['cods'][0])] = (ax, YM + 90)
ax3 = stage_ax(3)
on3 = (ax3 + ONOFF, YM - 18)
rl_pos = (on3[0] + 45, YM - 18)
gnd_targets[find(pin_by_net(one('RL'), 'gnd')['cods'][0])] = (rl_pos[0], YM + 54)
gnd_targets[find(pin_by_net(one('SRC_VCC'), 'gnd')['cods'][0])] = (XL, 153)
gnd_targets[find(pin_by_net(one('SRC_VEE'), 'gnd')['cods'][0])] = (XL, YVEE + 63)
gnd_targets[find(pin_by_net(one('SRC_AC'), 'gnd')['cods'][0])] = (XL, YM + 81)

for g in gnd_comps:
    p = g['pins'][0]
    m.place_pin(g, p, gnd_targets[find(p['cods'][0])])

place2(one('RL'), 'o4', rl_pos, 'gnd', (rl_pos[0], rl_pos[1] + 45))
place2(one('SRC_VCC'), 'vcc', (XL, 90), 'gnd', (XL, 126))
place2(one('SRC_VEE'), 'vee', (XL, YVEE), 'gnd', (XL, YVEE + 36))
place2(one('SRC_AC'), 'in', (XL, YM), 'gnd', (XL, YM + 54))
print('components placed')


# ---------------------------------------------------------------- wires
netroot = {}
for r, t in root_text.items():
    netroot.setdefault(t, r)
netroot['in'] = in_root

NODE = {}
for k in range(NSTAGE):
    ax = stage_ax(k)
    NODE['a%d' % (k + 1)] = (ax, YM)                  # node A
    NODE['b%d' % (k + 1)] = (ax + 45, YM)             # node B (op-amp inverting input)
    NODE['o%d' % (k + 1)] = (ax + ONOFF, YM - 18)     # stage output
NODE['vcc'] = (XL, YVCC)
NODE['vee'] = (XL, YVEE)

for nid, n in list(m.nodes.items()):
    if n['kind'] != 'junc':
        continue
    nm = net_name(find(nid))
    if nm in NODE:
        m.set_node(nid, NODE[nm][0], NODE[nm][1])
        # keep the point visible (the simulator wants it) - just park its net-name
        # label on top of the node so no stray marker shows up in the drawing
        n['el'].attrib['Transformer-M20'] = '0'
        n['el'].attrib['Transformer-M21'] = '0'
    else:
        print('WARN junction without node point', nid, nm)

for nid, n in list(m.nodes.items()):
    if n['kind'] != 'end' or nid in cod2pin:
        continue
    j = n['conns'][0] if n['conns'] else None
    jn = m.nodes.get(j)
    if jn is not None and jn['kind'] == 'junc':
        m.set_node(nid, jn['x'], jn['y'])
        continue
    nm = net_name(find(nid))
    if nm in NODE:
        m.set_node(nid, NODE[nm][0], NODE[nm][1])
    else:
        print('WARN endpoint without junction', nid, n['conns'], nm)


def dedup(pts):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > 1e-9 or abs(p[1] - out[-1][1]) > 1e-9:
            out.append(p)
    return out


def h_then_v(p0, p1):
    if abs(p0[0] - p1[0]) < 1e-9 or abs(p0[1] - p1[1]) < 1e-9:
        return [p0, p1]
    return [p0, (p1[0], p0[1]), p1]


def v_then_h(p0, p1, y):
    return [p0, (p0[0], y), (p1[0], y), p1]


for l in m.links:
    na, nb = m.nodes[l['a']], m.nodes[l['b']]
    pa, pb = (na['x'], na['y']), (nb['x'], nb['y'])
    nm = net_name(find(l['a']))
    a_pin = l['a'] in cod2pin
    b_pin = l['b'] in cod2pin
    if abs(pa[0] - pb[0]) < 1e-9 and abs(pa[1] - pb[1]) < 1e-9:
        pts = [pa]
    elif nm in ('vcc', 'vee'):
        rail = YVCC if nm == 'vcc' else YVEE
        if a_pin and not b_pin:
            pts = v_then_h(pa, pb, rail)
        elif b_pin and not a_pin:
            pts = list(reversed(v_then_h(pb, pa, rail)))
        else:
            pts = h_then_v(pa, pb)
    else:
        if a_pin:
            pts = h_then_v(pa, pb)
        elif b_pin:
            pts = list(reversed(h_then_v(pb, pa)))
        else:
            pts = h_then_v(pa, pb)
    m.set_link_points(l, dedup(pts))

print('wires routed')

# ---------------------------------------------------------------- labels
def set_labels(comp, name_pos, val_pos):
    m.set_text(comp, 'name', name_pos)
    m.set_text(comp, 'value', val_pos)


for k in range(NSTAGE):
    ax = stage_ax(k)
    ox = ax + OXOFF
    # input resistor: name + value above the body (two lines)
    c = one('Rin', k)
    set_labels(c, (ax - 22, YM - 40), (ax - 22, YM - 23))
    # R3: name + value below the body (two lines)
    c = one('R3', k)
    set_labels(c, (ax + 32, YM + 23), (ax + 32, YM + 40))
    # feedback resistor (above the op-amp)
    c = one('Rfb', k)
    set_labels(c, (ax + 22, YFB - 23), (ax + 22, YFB + 23))
    # feedback capacitor
    c = one('C1', k)
    set_labels(c, (ax + 67, YC1 - 23), (ax + 67, YC1 + 23))
    # C2 (vertical, hanging below node A) - labels on the right, below the ground
    c = one('C2', k)
    set_labels(c, (ax + 54, YM + 102), (ax + 54, YM + 120))
    # op-amp
    u = opamp[k]
    set_labels(u, (ox + 82, YM + 36), (ox + 82, YM + 54))

c = one('RL')
set_labels(c, (rl_pos[0], rl_pos[1] - 38), (rl_pos[0], rl_pos[1] - 18))
c = one('SRC_VCC')
set_labels(c, (XL + 54, 96), (XL + 54, 114))
c = one('SRC_VEE')
set_labels(c, (XL + 54, YVEE + 6), (XL + 54, YVEE + 24))
c = one('SRC_AC')
set_labels(c, (XL, YM - 15), (45, YM + 69))


# net-name labels
LABEL_POS = {}
for k in range(NSTAGE):
    ax = stage_ax(k)
    LABEL_POS['a%d' % (k + 1)] = (ax + 18, 240)
    LABEL_POS['b%d' % (k + 1)] = (ax + 45, 306)
    LABEL_POS['o%d' % (k + 1)] = (ax + 146, 240)
LABEL_POS['vcc'] = (45, 42)
LABEL_POS['vee'] = (45, 510)

for nt in m.nettexts:
    el = nt['el']
    nid = nt['item'].attrib.get('ID')
    nm = None
    for l in m.links:
        if l['nodetext'] == nid:
            nm = net_name(find(l['a']))
            break
    if nm is None or nm not in LABEL_POS:
        continue
    x, y = LABEL_POS[nm]
    mslib.write_mat(el, (1.0, 0.0, 0.0, 1.0, x, y))
    print('net label %-4s -> (%g, %g)' % (nm, x, y))

# the SPICE importer adds tiny "virtual connector" symbols (net ports) for the
# supply nets: move the ones with a connection point onto it, and park the two
# floating (global) ones on top of the local ones (no stray text left behind).
local_text = {}


def conn_name_text(it):
    for e in it.iter():
        if e.attrib.get('Class') == 'CIITSymTextCompName' and e.attrib.get('Output'):
            return e
    return None


def abs_mat(it, e):
    par = {c: p for p in it.iter() for c in p}
    chain = []
    x = e
    while x is not None:
        chain.append(x)
        x = par.get(x)
    A = mslib.IDENT
    for y in reversed(chain):
        M = mslib.read_mat(y)
        if M:
            A = mslib.compose(A, M)
    return A


floating = []
for it in m.objects:
    if it.attrib.get('Class') != 'CVirtualConnector':
        continue
    root = it.find('CVirtualConnector')
    conn_ids = set(e.attrib['ID'] for e in it.iter()
                   if e.tag == 'Item' and e.attrib.get('Class') == 'CIITPinConnectorComp')
    node = None
    for nid, n in m.nodes.items():
        if set(n['conns']) & conn_ids:
            node = n
            break
    target = None
    for e in it.iter():
        if e.attrib.get('Class') == 'CIITPinConnectorComp' and 'ptCenterX' in e.attrib:
            target = e
            break
    te = conn_name_text(it)
    if node is not None and target is not None:
        A = abs_mat(it, target)
        px, py = mslib.apply_mat(A, float(target.attrib['ptCenterX']),
                                 float(target.attrib['ptCenterY']))
        dx, dy = node['x'] - px, node['y'] - py
        M = mslib.read_mat(root)
        if M is not None:
            mslib.write_mat(root, mslib.compose(M, mslib.ta(dx, dy)))
        if te is not None:
            At = abs_mat(it, te)
            local_text[mslib.norm(te.attrib['Output'])] = (At[4], At[5])
        print('moved virtual connector %s by (%g, %g)' % (it.attrib.get('ID'), dx, dy))
    else:
        floating.append(it)

def shift_item(it, dx, dy):
    """translate a raw object: the root matrix if it has one, else every
    top-level matrix element (the importer writes flattened symbols)."""
    root = it.find('CVirtualConnector')
    T = mslib.ta(dx, dy)
    if mslib.read_mat(root) is not None:
        mslib.write_mat(root, mslib.compose(mslib.read_mat(root), T))
        return
    hits = []

    def walk(e, has_mat):
        for c in e:
            if mslib.read_mat(c) is not None:
                if not has_mat:
                    hits.append(c)
                walk(c, True)
            else:
                walk(c, has_mat)
    walk(root, False)
    for h in hits:
        mslib.write_mat(h, mslib.compose(mslib.read_mat(h), T))


for it in floating:
    te = conn_name_text(it)
    tgt = local_text.get(mslib.norm(te.attrib['Output'])) if te is not None else None
    if tgt is None:
        print('floating connector left in place', it.attrib.get('ID'))
        continue
    At = abs_mat(it, te)
    dx, dy = tgt[0] - At[4], tgt[1] - At[5]
    shift_item(it, dx, dy)
    print('parked floating connector %s on the local one (%g, %g)' % (it.attrib.get('ID'), dx, dy))

m.save(DST)
print('written', DST)
