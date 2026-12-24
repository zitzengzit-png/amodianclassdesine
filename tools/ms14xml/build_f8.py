"""build_f8.py <out.ms14>: build filter_8th from NATIVE parts of 课程设计仿真.ms14

Clones the author's hand-drawn native R / C / LM324(LM224_6) / VCC / VEE / GND parts,
sets the values of the 4 MFB sections and wires them with the ms14-builder router.
"""
import sys

B = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\mu\multisim-ms14-builder-main'
sys.path.insert(0, B)
import ms14
import msedit
import build

SRC = r'd:\模电课程设计\sim\课程设计仿真.ms14'
out = sys.argv[1]

c = msedit.Circuit(ms14.decode(open(SRC, 'rb').read()))

# ---------------- part tables (same numbers as sim/cir/filter_8th.cir) ----
STAGES = [
    [('R11', '7.8k'), ('R12', '7.8k'), ('R13', '3.9k'), ('C11', '10n'), ('C12', '20.79n')],
    [('R21', '6.62k'), ('R22', '6.62k'), ('R23', '3.31k'), ('C21', '10n'), ('C22', '28.93n')],
    [('R31', '4.42k'), ('R32', '4.42k'), ('R33', '2.21k'), ('C31', '10n'), ('C32', '64.8n')],
    [('R41', '1550'), ('R42', '1550'), ('R43', '776.3'), ('C41', '10n'), ('C42', '525.43n')],
]
RL = ('RL', '100k')
NST = int(sys.argv[2]) if len(sys.argv) > 2 else 4
OPT = sys.argv[3].split(',') if len(sys.argv) > 3 else []
NOSYNC = 'nosync' in OPT          # variant: skip build.sync_refdes()
PLAINV1 = 'plainv1' in OPT        # variant: V1 keeps the resistor template
STAGES = STAGES[:NST]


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
    if value is not None:
        if not set_value(new, value):
            print('  !! no value slot on', new)
    return new


# ---------------- resistors + capacitors ---------------------------------
for k, st in enumerate(STAGES):
    for i, (nm, val) in enumerate(st):
        src = 'R1' if nm.startswith('R') else 'C3'
        clone(src, nm, val)
clone('R1', RL[0], RL[1])

# ---------------- op-amps (U1..U4 already exist in the native file) -------
# keep the four native LM324 symbols as they are; only rename refdes if needed

# ---------------- power rails + input source ------------------------------
# input source: clone a RESISTOR (its class does not force a net name like the
# VCC power part does) and give it a sine-source SPICE template
c.clone('R1', 'V1')
for sub in c.components()['V1'][0].find('Attributes'):
    t = sub.find('CiaSpiceTmpltExprt')
    if t is not None and not PLAINV1:
        t.attrib['String'] = '&ASCv%p %t1 %t2 dc 0 ac 1 sin(0 1 1000 0 0 0)'
    p = sub.find('CiaParamList')
    if p is not None:
        par = p.find('parameters')
        if par is not None and len(par) > 1:
            par[1].attrib['Value'] = '&ASC1'

# grounds: rename the 4 native '0' symbols to GND1..GND4 (one per net later)
gnames = []
for i in range(1, 5):
    gn = 'GND%d' % i
    c.clone('0', gn)
    gnames.append(gn)

# ---------------- delete the parts of the original wien bridge -----------
for nm in ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'C1', 'C2', 'C3', 'C4',
           'D1', 'D2', 'XSC1']:
    if nm in c.components():
        c.delete(nm)
for nm in list(c.components()):
    if nm == '0':
        c.delete('0')
while '0' in c.components():          # there are 4 native grounds, same name
    c.delete('0')
for i in range(NST + 1, 5):           # drop the op-amps / grounds we do not use
    c.delete('U%d' % i)
    c.delete('GND%d' % i)

# ---------------- placement ----------------------------------------------
X0, STEP = 50, 225
for k, st in enumerate(STAGES):
    x = X0 + k * STEP
    build.place(c, 'U%d' % (k + 1), x + 90, 380)
    build.place(c, st[0][0], x + 20, 330)     # R1 (input)
    build.place(c, st[1][0], x + 20, 170)     # R2 (feedback)
    build.place(c, st[2][0], x + 20, 250)     # R3
    build.place(c, st[3][0], x + 120, 200)    # C1 (feedback)
    build.place(c, st[4][0], x + 20, 480)     # C2 (to ground)
build.place(c, RL[0], X0 + NST * 225, 380)
build.place(c, 'V1', 40, 560)
build.place(c, 'VCC', 60, 120)
build.place(c, 'VEE', 60, 600)
for i, gn in enumerate(gnames):
    build.place(c, gn, 60 + i * 40, 660)

# ---------------- nets ----------------------------------------------------
nets = {'in': ['V1.1', 'R11.1']}
gnd = [e[4][0] + '.2' for e in STAGES] + ['V1.2'] + ['RL.2'] + \
      ['U%d.1IN+' % i for i in range(1, NST + 1)] + [gnames[0] + '.1']
for k, st in enumerate(STAGES):
    n = k + 1
    nets['a%d' % n] = [st[0][0] + '.2', st[1][0] + '.2', st[2][0] + '.1', st[4][0] + '.1']
    nets['b%d' % n] = [st[2][0] + '.2', st[3][0] + '.1', 'U%d.1IN-' % n]
    outn = 'o%d' % n
    nets[outn] = [st[3][0] + '.2', st[1][0] + '.1', 'U%d.1OUT' % n]
    if k < NST - 1:
        nets[outn].append(STAGES[k + 1][0][0] + '.1')      # next stage R1
    else:
        nets[outn].append('RL.1')
nets['vcc'] = ['VCC.VCC'] + ['U%d.VS+' % i for i in range(1, NST + 1)]
nets['vee'] = ['VEE.VCC'] + ['U%d.VS-' % i for i in range(1, NST + 1)]
# VEE pin must not be in two nets:
gnd = [x for x in gnd if x != 'VEE.VCC'] + [gnames[1] + '.1']
nets['0'] = gnd

print('components:', sorted(c.components()))
print('nets:', {k: v for k, v in nets.items()})
build.wire_all(c, nets)
if not NOSYNC:
    build.sync_refdes(c)
open(out, 'wb').write(ms14.encode(c.tobytes()))
print('written', out)
