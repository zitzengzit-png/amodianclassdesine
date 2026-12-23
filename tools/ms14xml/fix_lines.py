"""fix_lines.py <in.xml> <out.xml>

Re-insert line breaks into every flattened .SUBCKT model text (both the CiModel
copies and the copies embedded in the component attributes).  See spice_lines.py
for why: Multisim's "check SPICE netlist" reads the one-line body as node names
("Duplicate subckt node name '3'", "Illegal node name found ':'" ...).
"""
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, r'C:\Users\ZZT19\AppData\Local\Temp\ms_work')
import spice_lines

src, dst = sys.argv[1], sys.argv[2]
tree = ET.parse(src)
root = tree.getroot()

n = 0
for e in root.iter():
    for key in ('String', 'Value'):
        v = e.attrib.get(key)
        if not v:
            continue
        raw = v.replace('&amp;ASC', '&ASC')
        body = raw[4:] if raw.startswith('&ASC') else raw
        if not body.upper().startswith('.SUBCKT'):
            continue
        if '\n' in body:
            continue
        new = spice_lines.reformat(body)
        e.attrib[key] = '&ASC' + new
        n += 1
        print('reformatted %s  %-28s lines=%d' % (key, body.split()[1], new.count('\n') + 1))
tree.write(dst, encoding='ascii', xml_declaration=True)
print('texts fixed', n, '->', dst)
