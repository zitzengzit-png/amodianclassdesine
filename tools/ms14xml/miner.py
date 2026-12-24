"""miner.py <prd>: dump 'Part Miner' records (family / name / ...)"""
import re
import sys

data = open(sys.argv[1], 'rb').read()
out = []
for m in re.finditer(b'Part Miner', data):
    i = m.start()
    seg = data[i - 40:i + 160]
    txt = ''.join(chr(c) if 32 <= c < 127 else '|' for c in seg)
    out.append('%9d %s' % (i, txt))
open('miner_out.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('records', len(out))
