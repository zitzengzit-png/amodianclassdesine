"""fixsim.py [--res] [--stub] [--raw] <in.xml> <out.xml>

Make the imported schematic SPICE-simulatable in Multisim:

  --res   resistor parameter slots: the SPICE importer writes '0' into the
          optional TEMP/TC1/TC2/TNOM slots (native Multisim parts keep 1/27);
          Multisim then expands the resistor template ".model vres%p
          r(%v6?TC1=#7...)" into an empty r() -> "Too many arguments for
          function 'r'", "Expected ')' but instead found ')'".
  --stub  the VCC/VEE supply: the importer made it from 1-pin net-name stubs
          (pin "Dummy_VR_Pin", no symbol, no SPICE template, no parameters);
          Multisim treats them as its built-in VCC/VEE power part and fails
          with "Unknown symbol '+' used in expression" (element 'vvee').
          Give the stubs their parameter value (12.0 / -12.0).
  --raw   write the newlines of the .SUBCKT model texts as raw LF characters:
          Multisim does NOT decode the XML entity &#10;, so the netlist would
          contain the literal "5&#10" and ".SUBCKT is missing .ENDS".
"""
import sys
import xml.etree.ElementTree as ET

args = [a for a in sys.argv[1:] if a.startswith('--')]
pos = [a for a in sys.argv[1:] if not a.startswith('--')]
DO_RES = '--res' in args
DO_STUB = '--stub' in args
DO_RAW = '--raw' in args
src, dst = pos[0], pos[1]
tree = ET.parse(src)
root = tree.getroot()

elems = None
for e in root.iter():
    if e.tag == 'Elements' and any(ch.find('CiComponent') is not None for ch in e):
        elems = e
        break
assert elems is not None


def cname(c):
    return (c.attrib.get('LocalName') or '').replace('&ASC', '').replace('&amp;', '&')


def comps():
    return [ch for ch in elems if ch.find('CiComponent') is not None]


def tpl_of(c):
    for sub in c.find('Attributes'):
        t = sub.find('CiaSpiceTmpltExprt')
        if t is not None:
            return (t.attrib.get('String') or '').replace('&amp;ASC', '&ASC')
    return ''


def plist_of(c):
    for sub in c.find('Attributes'):
        p = sub.find('CiaParamList')
        if p is not None:
            return p
    return None


# ---- 1. resistor optional slots -> native defaults -------------------------
nres = 0
for ch in (comps() if DO_RES else []):
    c = ch.find('CiComponent')
    if 'vres%p' not in tpl_of(c):
        continue
    p = plist_of(c)
    par = p.find('parameters')
    dbl = p.find('doubles')
    if par is None or len(par) < 12:
        continue
    for i, v in ((4, '1'), (5, '27'), (6, '1'), (8, '1'), (10, '1'), (11, '27')):
        if par[i].attrib.get('Value') in ('&ASC0', '&ASC0.0', ''):
            par[i].attrib['Value'] = '&ASC' + v
        if dbl is not None and i < len(dbl):
            if dbl[i].attrib.get('Value') in ('0', '0.0', '0.', ''):
                dbl[i].attrib['Value'] = v
    nres += 1
print('resistors patched:', nres)

# ---- 2. VCC/VEE supply stubs: give them a value ---------------------------
nstub = 0
for ch in (comps() if DO_STUB else []):
    c = ch.find('CiComponent')
    nm = cname(c).lower()
    if nm not in ('vcc', 'vee') or tpl_of(c):
        continue
    attrs = c.find('Attributes')
    slots = list(attrs)
    if len(slots) < 3 or list(slots[2]):
        continue
    pl = ET.Element('CiaParamList', {'Class': 'CiaParamList'})
    ET.SubElement(pl, 'doubles')
    ET.SubElement(pl, 'strings')
    par = ET.SubElement(pl, 'parameters')
    ind = ET.SubElement(pl, 'paramindicators')
    val = '12.0' if nm == 'vcc' else '-12.0'
    ET.SubElement(par, 'Item', {'Value': '&ASC' + val})
    ET.SubElement(ind, 'Item', {'Value': '1'})
    slots[2].append(pl)
    nstub += 1
print('stub values patched:', nstub)

tree.write(dst, encoding='ascii', xml_declaration=True)

# ---- 3. Multisim reads raw newlines inside attribute values; it does NOT
#         decode &#10; (the literal "&#10" ends up in the netlist). -------
txt = open(dst, encoding='latin-1').read()
n10 = txt.count('&#10;')
if DO_RAW:
    txt = txt.replace('&#10;', '\n').replace('&#13;', '')
    open(dst, 'w', encoding='latin-1', newline='').write(txt)
print('raw newlines:', n10, '->', dst)
