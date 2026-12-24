"""wien_info.py <ms14>: list native components (name, template, params, pins)"""
import sys
import xml.etree.ElementTree as ET

B = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\mu\multisim-ms14-builder-main'
sys.path.insert(0, B)
import ms14

data = open(sys.argv[1], 'rb').read()
xml = ms14.decode(data)
if isinstance(xml, bytes):
    xml = xml.decode('latin-1')
root = ET.fromstring(xml.encode('latin-1'))
elems = None
for e in root.iter():
    if e.tag == 'Elements' and any(ch.find('CiComponent') is not None for ch in e):
        elems = e
        break
print('Elements children:', len(list(elems)))
for ch in elems:
    c = ch.find('CiComponent')
    if c is None:
        continue
    nm = (c.attrib.get('LocalName') or '').replace('&ASC', '')
    ids = [it.attrib.get('CiID') for it in c.find('Ports')]
    # port names
    pnames = []
    for p in elems.findall("Item[@Class='CiPort']"):
        pc = p.find('CiPort')
        if pc is not None and p.attrib.get('CiID') in ids:
            pnames.append(pc.attrib.get('LocalName', '').replace('&ASC', ''))
    tmpl = ''
    params = None
    for sub in c.find('Attributes'):
        t = sub.find('CiaSpiceTmpltExprt')
        if t is not None:
            tmpl = (t.attrib.get('String') or '').replace('&ASC', '')[:70]
        p = sub.find('CiaParamList')
        if p is not None:
            par = p.find('parameters')
            params = [(x.attrib.get('Value') or '').replace('&ASC', '') for x in par][:4] if par is not None else []
    print('%-8s pins=%-2d %-14s tm=%-55s params=%s' % (nm, len(ids), ','.join(pnames), tmpl, params))
