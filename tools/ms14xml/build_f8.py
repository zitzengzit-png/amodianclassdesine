"""build_f8c.py <out.ms14> [nst] [opts]: filter_8th, native parts, OLD textbook layout

Same geometry as the earlier relayout_f8f (the drawing style used before):
  PITCH 207, AX0 108, YM 288 (main line), YC1 198, YFB 126, YVCC 54, YVEE 522,
  op-amp IN- at AX+63, output node at AX+162 / y=270.

Stage (AX = 108 + 207k), all horizontal symbols taken from the author's file:
  R_in : (AX-54,288) -> (AX-9,288)      R3   : (AX+9,288) -> (AX+54,288)
  R_fb : (AX,126)    -> (AX+45,126)     C1   : (AX+45,198) -> (AX+90,198)
  C2   : (AX,306)    -> (AX,351) vert   op-amp: IN-(AX+63,288) OUT(AX+153,270)
"""
import sys

B = r'd:\模电课程设计\tools\multisim-ms14-builder'
sys.path.insert(0, B)
import ms14
import msedit
import build

SRC = r'd:\模电课程设计\sim\课程设计仿真.ms14'
out = sys.argv[1]
NST = int(sys.argv[2]) if len(sys.argv) > 2 else 4
OPTS = sys.argv[3].split(',') if len(sys.argv) > 3 else []

c = msedit.Circuit(ms14.decode(open(SRC, 'rb').read()))

STAGES = [
    [('R11', '7.8k'), ('R12', '7.8k'), ('R13', '3.9k'), ('C11', '10n'), ('C12', '20.79n')],
    [('R21', '6.62k'), ('R22', '6.62k'), ('R23', '3.31k'), ('C21', '10n'), ('C22', '28.93n')],
    [('R31', '4.42k'), ('R32', '4.42k'), ('R33', '2.21k'), ('C31', '10n'), ('C32', '64.8n')],
    [('R41', '1550'), ('R42', '1550'), ('R43', '776.3'), ('C41', '10n'), ('C42', '525.43n')],
]
STAGES = STAGES[:NST]
NGND = 2 * NST + 2


def set_value(name, val):
    comp = c.components()[name]
    for sub in comp[0].find('Attributes'):
        p = sub.find('CiaParamList')
        if p is None:
            continue
        par = p.find('parameters')
        if par is not None and len(par) > 1:
            par[1].attrib['Value'] = '&ASC' + val
            return True
    return False


def clone(src, new, value=None):
    c.clone(src, new)
    if value is not None and not set_value(new, value):
        print('  !! no value slot on', new)
    return new


for k, st in enumerate(STAGES):
    for i, (nm, val) in enumerate(st):
        src = 'R2' if nm.startswith('R') else ('C3' if i == 3 else 'C1')
        clone(src, nm, val)          # R horizontal, C1 horizontal, C2 vertical
clone('R1', 'RL', '100k')            # vertical load resistor
c.clone('R1', 'V1')
for sub in c.components()['V1'][0].find('Attributes'):
    t = sub.find('CiaSpiceTmpltExprt')
    if t is not None:
        t.attrib['String'] = '&ASCv%p %t1 %t2 dc 0 ac 1 sin(0 1 1000 0 0 0)'
    p = sub.find('CiaParamList')
    if p is not None and p.find('parameters') is not None and len(p.find('parameters')) > 1:
        p.find('parameters')[1].attrib['Value'] = '&ASC1'
gnames = []
for i in range(1, NGND + 1):
    c.clone('0', 'GND%d' % i)
    gnames.append('GND%d' % i)
for nm in ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'C1', 'C2', 'C3', 'C4',
           'D1', 'D2', 'XSC1']:
    if nm in c.components():
        c.delete(nm)
while '0' in c.components():
    c.delete('0')
for i in range(NST + 1, 5):
    c.delete('U%d' % i)

# ---------------------------------------------------------------- placement --
_cache = {}


def geo():
    _cache.clear()
    _cache.update(build.geometry(c))
    return _cache


def pins_of(name):
    return {k: (v[2], v[3]) for k, v in geo()[name][0].items()}


def place_pin(name, pin, tx, ty):
    build.place(c, name, 0, 0)
    p = pins_of(name)[pin]
    build.place(c, name, tx - p[0], ty - p[1])
    q = pins_of(name)[pin]
    print('  place %-5s %-5s -> (%s, %s) want (%s, %s)' % (name, pin, q[0], q[1], tx, ty))
    return q


PITCH = 207
AX0 = 108
YM, YC1, YFB, YVCC, YVEE = 288, 198, 126, 54, 522
LASTX = AX0 + NST * PITCH


def ax_of(k):
    return AX0 + PITCH * k


for k, st in enumerate(STAGES):
    ax = ax_of(k)
    place_pin('U%d' % (k + 1), '1IN-', ax + 63, YM)
    place_pin(st[0][0], '1', ax - 54, YM)      # R_in
    place_pin(st[2][0], '1', ax + 9, YM)       # R3
    place_pin(st[1][0], '1', ax, YFB)          # R_fb
    place_pin(st[3][0], '1', ax + 45, YC1)     # C1
    place_pin(st[4][0], '1', ax, YM + 18)      # C2 (vertical)
place_pin('RL', '1', LASTX, YM - 18)
place_pin('V1', '1', 27, YM)
place_pin('VCC', 'VCC', 27, YVCC)
place_pin('VEE', 'VCC', 27, YVEE)

gi = 0
for k in range(NST):
    ax = ax_of(k)
    place_pin(gnames[gi], '1', ax, YM + 90)        # C2 ground
    gi += 1
    place_pin(gnames[gi], '1', ax + 36, YM - 54)   # 1IN+ ground
    gi += 1
place_pin(gnames[gi], '1', 27, YM + 72)            # V1 ground
gi += 1
place_pin(gnames[gi], '1', LASTX, YM + 54)         # RL ground
gi += 1

# ---------------------------------------------------------------- wires -----
netw = {}


def add(net, *pts):
    netw.setdefault(net, {'links': [], 'junc': []})['links'].append([tuple(p) for p in pts])


def junc(net, pt):
    netw.setdefault(net, {'links': [], 'junc': []})['junc'].append(tuple(pt))


gi = 0
for k, st in enumerate(STAGES):
    ax = ax_of(k)
    n = k + 1
    pin = {}
    for nm in [st[0][0], st[1][0], st[2][0], st[3][0], st[4][0], 'U%d' % n]:
        pin[nm] = pins_of(nm)
    r1, r2, r3, c1, c2 = (pin[x] for x in (st[0][0], st[1][0], st[2][0], st[3][0], st[4][0]))
    u = pin['U%d' % n]
    im, ip, ou = u['1IN-'], u['1IN+'], u['1OUT']

    # node A at (ax, YM): R_in.2 - R3.1, R_fb.1 up, C2.1 down
    jA = (ax, YM)
    add('a%d' % n, r1['2'], jA)
    add('a%d' % n, jA, r3['1'])
    add('a%d' % n, jA, r2['1'])
    add('a%d' % n, jA, c2['1'])
    junc('a%d' % n, jA)

    # node B: R3.2 -> IN-, C1.1 drops in from the C1 row
    add('b%d' % n, c1['1'], (r3['2'][0], c1['1'][1]), r3['2'])
    add('b%d' % n, r3['2'], im)

    # output node O at (ax+162, YM-18): C1.2 and R_fb.2 come over on their rows
    j1 = (ax + 162, YC1)
    jo = (ax + 162, YM - 18)
    add('o%d' % n, r2['2'], (j1[0], r2['2'][1]), j1)
    add('o%d' % n, c1['2'], j1)
    add('o%d' % n, j1, jo)
    add('o%d' % n, ou, jo)
    junc('o%d' % n, j1)
    junc('o%d' % n, jo)
    if k < NST - 1:
        nxt = pins_of(STAGES[k + 1][0][0])['1']
        add('o%d' % n, jo, (jo[0], nxt[1]), nxt)
    else:
        add('o%d' % n, jo, pins_of('RL')['1'])

    add('0', c2['2'], pins_of(gnames[gi])['1'])
    gi += 1
    add('0', ip, (ip[0], pins_of(gnames[gi])['1'][1]), pins_of(gnames[gi])['1'])
    gi += 1

v1 = pins_of('V1')
add('in', v1['1'], pins_of(STAGES[0][0][0])['1'])
add('0', v1['2'], pins_of(gnames[gi])['1'])
gi += 1
rl = pins_of('RL')
add('0', rl['2'], pins_of(gnames[gi])['1'])
gi += 1

vccp = pins_of('VCC')['VCC']
add('vcc', vccp, (pins_of('U%d' % NST)['VS+'][0], vccp[1]))
for k in range(NST):
    q = pins_of('U%d' % (k + 1))['VS+']
    add('vcc', q, (q[0], vccp[1]))
    if q[0] != vccp[0]:
        junc('vcc', (q[0], vccp[1]))
veep = pins_of('VEE')['VCC']
add('vee', veep, (pins_of('U%d' % NST)['VS-'][0], veep[1]))
for k in range(NST):
    q = pins_of('U%d' % (k + 1))['VS-']
    add('vee', q, (q[0], veep[1]))
    if q[0] != veep[0]:
        junc('vee', (q[0], veep[1]))

# ---------------------------------------------------------------- nets ------
nets = {'in': ['V1.1', STAGES[0][0][0] + '.1']}
gnd = []
for k, st in enumerate(STAGES):
    n = k + 1
    nets['a%d' % n] = [st[0][0] + '.2', st[1][0] + '.1', st[2][0] + '.1', st[4][0] + '.1']
    nets['b%d' % n] = [st[2][0] + '.2', st[3][0] + '.1', 'U%d.1IN-' % n]
    nets['o%d' % n] = [st[3][0] + '.2', st[1][0] + '.2', 'U%d.1OUT' % n,
                       STAGES[k + 1][0][0] + '.1' if k < NST - 1 else 'RL.1']
    gnd += [st[4][0] + '.2', 'U%d.1IN+' % n]
nets['vcc'] = ['VCC.VCC'] + ['U%d.VS+' % i for i in range(1, NST + 1)]
nets['vee'] = ['VEE.VCC'] + ['U%d.VS-' % i for i in range(1, NST + 1)]
nets['0'] = gnd + ['V1.2', 'RL.2'] + [g + '.1' for g in gnames]

geoall = geo()
for net, refs in nets.items():
    pins = {}
    for ref in refs:
        comp, pin = ref.split('.', 1)
        pid, conn, x, y = geoall[comp][0][pin]
        pins[(x, y)] = (pid, conn)
    w = netw[net]
    stops = set(pins) | set(w['junc'])
    bad = [pt for lk in w['links'] for pt in (lk[0], lk[-1]) if tuple(pt) not in stops]
    if bad:
        print('!! net', net, 'dangling endpoints', bad)
        sys.exit(1)
    c.wire_net(net, pins, w['links'], w['junc'])

if 'sync' in OPTS:
    build.sync_refdes(c)
open(out, 'wb').write(ms14.encode(c.tobytes()))
print('written', out)

if 'ascii' in OPTS:
    X0, X1, Y0, Y1, SX, SY = 0, 1080, 0, 600, 9, 18
    W, H = (X1 - X0) // SX + 2, (Y1 - Y0) // SY + 2
    grid = [[' '] * W for _ in range(H)]

    def put(x, y, ch, over=False):
        cx, cy = int(round((x - X0) / SX)), int(round((y - Y0) / SY))
        if 0 <= cx < W and 0 <= cy < H and (over or grid[cy][cx] == ' '):
            grid[cy][cx] = ch

    for net, w in netw.items():
        for lk in w['links']:
            for a, b in zip(lk, lk[1:]):
                n = int(max(abs(b[0] - a[0]) / SX, abs(b[1] - a[1]) / SY)) + 1
                for i in range(n + 1):
                    t = i / n
                    put(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, '.')
        for j in w['junc']:
            put(j[0], j[1], '+', True)
    for net, refs in nets.items():
        for ref in refs:
            comp, pin = ref.split('.', 1)
            pid, conn, x, y = geoall[comp][0][pin]
            put(x, y, '#', True)
    for nm, (pp, rect) in geoall.items():
        put((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, nm[0], True)
    for row in grid:
        print('|' + ''.join(row) + '|')
