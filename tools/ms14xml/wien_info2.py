"""wien_info2.py <ms14>: models + full param arrays of native parts"""
import sys
import xml.etree.ElementTree as ET

B = r'C:\Users\zzT19\bad'
B = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\mu\multisim-ms14-builder-main'
sys.path.insert(0, B)
import ms14

data = open(sys.argv[1], 'rb').read()
xml = ms14.decode(data)
if isinstance(xml, bytes):
    xml = xml.decode('latin-1')
root = ET.fromstring(xml.encode('latin-1'))

print('--- CiModel items:')
for it in root.iter('Item'):
    if it.attrib.get('Class') != 'CiModel':
        continue
    cm = it.find('CiModel')
    nm = (cm.attrib.get('LocalName') or '').replace('&ASC', '')
    print('   id=%s name=%s attrs=%s' % (it.attrib.get('CiID'), nm, {k: v[:40] for k, v in cm.attrib.items() if k != 'LocalName'}))

elems = None
for e in root.iter():
    if e.tag == 'Elements' and any(ch.find('CiComponent') is not None for ch in e):
        elems = e
        break
for ch in elems:
    c = ch.find('CiComponent')
    if c is None:
        continue
    nm = (c.attrib.get('LocalName') or '').replace('&ASC', '')
    if nm not in ('R1', 'C3', 'U1', 'VCC', 'VEE', '0', 'D1'):
        continue
    print('== %s  Model=%s  (%s)' % (nm, c.attrib.get('Model'), c.attrib.get('InstanceID')))
    for sub in c.find('Attributes'):
        p = sub.find('CiaParamList')
        if p is None:
            continue
        print('   doubles:', [x.attrib.get('Value') for x in p.find('doubles')])
        print('   params :', [(x.attrib.get('Value') or '').replace('&ASC', '') for x in p.find('parameters')])
        print('   inds   :', [x.attrib.get('Value') for x in p.find('paramindicators')])
