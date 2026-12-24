"""mkplace.py <out.ms14>: base_clean clones with 1/2/3/5 pins as placeholders"""
import copy
import sys

B = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\mu\multisim-ms14-builder-main'
sys.path.insert(0, B)
import ms14
import msedit

out = sys.argv[1]
c = msedit.Circuit(ms14.decode(open(B + r'\base_clean.ms14', 'rb').read()))

# drop the unused 74LS chips
for n in [n for n in c.components() if n.startswith(('74LS', 'DGND'))]:
    c.delete(n)


def ports(c, name):
    return c.ports_of(c.components()[name])


def set_ports(c, name, n):
    """keep exactly n ports on component `name` (drop extras, clone if few)"""
    comp = c.components()[name]
    ps = ports(c, name)
    plist = comp[0].find('Ports')
    while len(ps) > n:                      # drop last
        p = ps.pop()
        c.elements.remove(p)
        for it in list(plist):
            if it.attrib.get('CiID') == p.attrib['CiID']:
                plist.remove(it)
    while len(ps) < n:                      # duplicate the first port
        p = copy.deepcopy(ps[0])
        newid = str(c.new_id())
        for e in p.iter():
            if e.attrib.get('CiID'):
                e.attrib['CiID'] = newid
        p.attrib['CiID'] = newid
        c.elements.append(p)
        import xml.etree.ElementTree as ET
        ET.SubElement(plist, 'Item', CiID=newid)
        ps.append(p)
    return len(ports(c, name))


# P1: 1-pin (clone GND), P2: 2-pin, P3: 3-pin, P4: 5-pin  (all clones of S1)
c.clone('GND', 'P1')
for nm, n in (('P2', 2), ('P3', 3), ('P4', 5)):
    c.clone('S1', nm)
    c.rotate180(nm)
    c.graphic_of(c.components()[nm])[0].attrib['OrientationFlip'] = '0'
    got = set_ports(c, nm, n)
    print(nm, 'ports ->', got)

# spread them out
x = 200
for nm in ('P1', 'P2', 'P3', 'P4'):
    c.move(nm, x, 400)
    x += 120
open(out, 'wb').write(c.tobytes())
print('wrote', out)
