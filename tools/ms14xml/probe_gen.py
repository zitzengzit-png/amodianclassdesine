"""probe_gen.py: make a copy of base_clean.ms14 with P1..Pn clones of S1"""
import sys

B = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\mu\multisim-ms14-builder-main'
sys.path.insert(0, B)
import ms14
import msedit
import build

out = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
c = msedit.Circuit(ms14.decode(open(B + r'\base_clean.ms14', 'rb').read()))
for i in range(n):
    p = 'P%d' % (i + 1)
    c.clone('S1', p)
    c.rotate180(p)
    build.place(c, p, 150 + 120 * (i % 6), 300 + 110 * (i // 6))
open(out, 'wb').write(c.tobytes())
print('wrote', out, 'with', n, 'placeholders')
