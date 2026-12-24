"""build_f8b.py <out.ms14> [nst] [opts]: filter_8th, NATIVE parts, HAND-ROUTED

Layout per stage (textbook MFB with the vertical native symbols):

   in -R1- A -R3- B --+--> LM324 --> out
        |   |          |
        C2  C1         |
        |    \--- R2 --+   (feedback rows above)
       GND

Rows (absolute): input 216, feedback 171, C1 261, A 288, R3 315, main 468,
VCC rail 54, VEE rail 585.  Stage pitch 207.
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
    for nm, val in st:
        clone('R1' if nm.startswith('R') else 'C3', nm, val)
clone('R1', 'RL', '100k')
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


STEP = 207
S0 = 60
ROW_IN, ROW_C1, ROW_A, ROW_B, ROW_MAIN = 216, 261, 288, 315, 468
ROW_VCC, ROW_VEE = 54, 585

for k, st in enumerate(STAGES):
    S = S0 + k * STEP
    place_pin('U%d' % (k + 1), '1IN-', S + 150, ROW_MAIN)
    place_pin(st[0][0], '1', S + 72, ROW_IN)        # R1  input
    place_pin(st[2][0], '1', S + 72, ROW_B)         # R3  main
    place_pin(st[1][0], '1', S + 117, ROW_IN)       # R2  feedback
    place_pin(st[3][0], '1', S + 150, ROW_C1)       # C1  feedback
    c.rotate180(st[4][0])
    place_pin(st[4][0], '1', S + 27, ROW_A)         # C2  to ground (pin1 right)
RL = 'RL'
place_pin(RL, '1', S0 + NST * STEP + 72, ROW_IN)
place_pin('V1', '1', S0 - 45, ROW_IN)
place_pin('VCC', 'VCC', S0 + 186, ROW_VCC)
place_pin('VEE', 'VCC', S0 + 186, ROW_VEE)

gidx = 0
for k, st in enumerate(STAGES):
    p = pins_of(st[4][0])['2']
    place_pin(gnames[gidx], '1', p[0], p[1] + 45)
    gidx += 1
    p = pins_of('U%d' % (k + 1))['1IN+']
    place_pin(gnames[gidx], '1', p[0] - 36, p[1])
    gidx += 1
p = pins_of('V1')['2']
place_pin(gnames[gidx], '1', p[0], p[1] + 45)
gidx += 1
p = pins_of(RL)['2']
place_pin(gnames[gidx], '1', p[0], p[1] + 45)
gidx += 1

# ---------------------------------------------------------------- wires -----
netw = {}


def add(net, *pts):
    netw.setdefault(net, {'links': [], 'junc': []})['links'].append([tuple(p) for p in pts])


def junc(net, pt):
    netw.setdefault(net, {'links': [], 'junc': []})['junc'].append(tuple(pt))


gn = 0
for k, st in enumerate(STAGES):
    pin = {}
    for nm in [st[0][0], st[1][0], st[2][0], st[3][0], st[4][0], 'U%d' % (k + 1)]:
        pin[nm] = pins_of(nm)
    r1, r2, r3, c1, c2 = (pin[x] for x in (st[0][0], st[1][0], st[2][0], st[3][0], st[4][0]))
    u = pin['U%d' % (k + 1)]
    im, ip, ou, vs1, vs2 = u['1IN-'], u['1IN+'], u['1OUT'], u['VS+'], u['VS-']
    n = k + 1

    # node A: R1.2 down to R3.1, R2.2 and C2.1 branch on the horizontal
    jA = (r1['2'][0], c2['1'][1])
    add('a%d' % n, r1['2'], jA)
    add('a%d' % n, jA, r3['1'])
    add('a%d' % n, r2['2'], (r2['2'][0], jA[1]), jA)
    add('a%d' % n, jA, c2['1'])
    junc('a%d' % n, jA)

    # node B: R3.2 down then right into IN-, C1.1 branches up
    jB = (r3['2'][0] + 27, im[1])
    add('b%d' % n, r3['2'], (r3['2'][0], im[1]), jB)
    add('b%d' % n, jB, im)
    add('b%d' % n, jB, (jB[0], c1['1'][1]), c1['1'])
    junc('b%d' % n, jB)

    # output node: OUT - C1.2 - R2.1
    jO = (ou[0], c1['2'][1])
    add('o%d' % n, c1['2'], jO)
    add('o%d' % n, jO, ou)
    add('o%d' % n, jO, (jO[0], r2['1'][1]), r2['1'])
    junc('o%d' % n, jO)
    nxt = pins_of(STAGES[k + 1][0][0])['1'] if k < NST - 1 else pins_of(RL)['1']
    add('o%d' % n, ou, (ou[0] + 18, ou[1]), (ou[0] + 18, nxt[1]), nxt)

    add('0', c2['2'], pins_of(gnames[gn])['1'])
    gn += 1
    add('0', ip, pins_of(gnames[gn])['1'])
    gn += 1

v1 = pins_of('V1')
add('in', v1['1'], pins_of(STAGES[0][0][0])['1'])
add('0', v1['2'], pins_of(gnames[gn])['1'])
gn += 1
rl = pins_of(RL)
add('0', rl['2'], pins_of(gnames[gn])['1'])
gn += 1

vccp = pins_of('VCC')['VCC']
xs = [pins_of('U%d' % (k + 1))['VS+'][0] for k in range(NST)]
add('vcc', vccp, (xs[-1], vccp[1]))
for k in range(NST):
    q = pins_of('U%d' % (k + 1))['VS+']
    add('vcc', q, (q[0], vccp[1]))
    if k:
        junc('vcc', (q[0], vccp[1]))
veep = pins_of('VEE')['VCC']
xs = [pins_of('U%d' % (k + 1))['VS-'][0] for k in range(NST)]
add('vee', veep, (xs[-1], veep[1]))
for k in range(NST):
    q = pins_of('U%d' % (k + 1))['VS-']
    add('vee', q, (q[0], veep[1]))
    if k:
        junc('vee', (q[0], veep[1]))

# ---------------------------------------------------------------- nets ------
nets = {'in': ['V1.1', STAGES[0][0][0] + '.1']}
gnd = []
for k, st in enumerate(STAGES):
    n = k + 1
    nets['a%d' % n] = [st[0][0] + '.2', st[1][0] + '.2', st[2][0] + '.1', st[4][0] + '.1']
    nets['b%d' % n] = [st[2][0] + '.2', st[3][0] + '.1', 'U%d.1IN-' % n]
    nets['o%d' % n] = [st[3][0] + '.2', st[1][0] + '.1', 'U%d.1OUT' % n,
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
    X0, X1, Y0, Y1, SX, SY = 0, 1080, 0, 640, 9, 18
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
    for row in grid[::-1]:
        print('|' + ''.join(row) + '|')
