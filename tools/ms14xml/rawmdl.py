"""rawmdl.py <target.xml> <fresh.xml> <out.xml>

Put the pristine .SUBCKT model texts of the FRESH import back into the target
file, as raw text (real LF characters inside the XML attribute value).

Why: XML attribute normalisation turns raw newlines into spaces, so every
ElementTree round trip silently flattens the model text - and a flattened
text cannot be split again reliably (the "*" comment lines get glued onto the
previous card: ".MODEL MDTH D ... CJO=10F * INPUT STAGE" -> "Invalid
parameter name '*|'", "Invalid expression 'mdth'").  So the model texts are
written back from the untouched original at the very end, after all ET work.
"""
import re
import sys

tgt, fresh, out = sys.argv[1], sys.argv[2], sys.argv[3]
PAT = re.compile(r'"(&amp;ASC\.SUBCKT[^"]*)"')


def read(p):
    return open(p, encoding='latin-1').read()


def models(text):
    d = {}
    for m in PAT.finditer(text):
        body = m.group(1)[len('&amp;ASC'):]
        bits = body.split()
        if len(bits) < 2:
            continue
        d.setdefault(bits[1], m.group(1))
    return d


fresh_map = models(read(fresh))
print('fresh models:', sorted(fresh_map))

base_plain = fresh_map['LM124A']
base_opamp = fresh_map['LM124A__OPAMP__1']
for alt in ('LM324A_2', 'LM324A_2__OPAMP__1', 'LM224_6', 'LM224_6__OPAMP__1'):
    src = base_opamp if alt.endswith('__OPAMP__1') else base_plain
    fresh_map[alt] = src.replace('.SUBCKT LM124A', '.SUBCKT ' + alt, 1)

t = read(tgt)
n = 0


def repl(m):
    global n
    body = m.group(1)[len('&amp;ASC'):]
    bits = body.split()
    if len(bits) < 2:
        return m.group(0)
    name = bits[1]
    if name not in fresh_map:
        print('  !! no pristine text for', name)
        return m.group(0)
    n += 1
    return '"' + fresh_map[name] + '"'


t = PAT.sub(repl, t)
open(out, 'w', encoding='latin-1', newline='').write(t)
print('model texts restored:', n, '->', out)
