"""fixmdl.py <in.xml> <out.xml>   (ET stage)

1. all four LM324-family op-amps use the ONE self-consistent model
   LM124A__OPAMP__1 (pin order 1=IN-, 2=IN+, 3=OUT, 4=V+, 5=V-) with the
   matching instance template; the LM324A_2 / LM224_6 subckts of the importer
   have a different node order ("Duplicate subckt node name '3'").
2. the generic voltage-source template of the importer carries SPICE "+"
   continuation marks inside one line; Multisim feeds that "+" to its
   expression evaluator -> "Unable to interpret '+' in expression".  Rewrite
   the templates without the "+" marks.
3. the VCC/VEE rails are only net-name stubs (1 pin, "Dummy_VR_Pin", no
   symbol).  The two stubs that sit on the rails (x < 100) become real DC
   sources (v%p %t1 0 dc #1); the two stubs on the ground net are dropped.
"""
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, r'C:\Users\ZZT19\AppData\Local\Temp\ms_work')

args = [a for a in sys.argv[1:] if a.startswith('--')]
pos = [a for a in sys.argv[1:] if not a.startswith('--')]
DO_MDL = '--mdl' in args
DO_VT = '--vtmpl' in args
DO_STUB = '--stub' in args
NODROP = '--nodrop' in args
DO_VALSRC = '--valsrc' in args
DO_RTMPL = '--rtmpl' in args
DO_RENNET = '--rennet' in args
DO_VSINE = '--vsine' in args
src, dst = pos[0], pos[1]
tree = ET.parse(src)
root = tree.getroot()

elems = None
for e in root.iter():
    if e.tag == 'Elements' and any(ch.find('CiComponent') is not None for ch in e):
        elems = e
        break
assert elems is not None


def nm_of(c):
    return (c.attrib.get('LocalName') or '').replace('&ASC', '').replace('&amp;', '&')


def attrs_of(c):
    return c.find('Attributes')


def tpl_item(c):
    for sub in attrs_of(c):
        if sub.find('CiaSpiceTmpltExprt') is not None:
            return sub.find('CiaSpiceTmpltExprt')
    return None


def plist(c):
    for sub in attrs_of(c):
        p = sub.find('CiaParamList')
        if p is not None:
            return p
    return None


def set_tmpl(c, slots, text):
    """put a CiaSpiceTmpltExprt with the given template into attribute slot 1"""
    if list(slots[1]):
        e = list(slots[1])[0]
        e.attrib.update({'Class': 'CiaSpiceTmpltExprt', 'String': text})
    else:
        e = ET.SubElement(slots[1], 'CiaSpiceTmpltExprt')
        e.attrib.update({'Class': 'CiaSpiceTmpltExprt', 'String': text})


def rename_pin(root, cid):
    """template %tN is looked up by PORT NAME; the importer left the stub pin
    nameless (PinName 'Dummy_VR_Pin', CiPort LocalName '') -> name it "1"."""
    n = 0
    for e in root.iter():
        if e.attrib.get('PortID') == cid and 'PinName' in e.attrib:
            e.attrib['PinName'] = '&ASC1'
            if 'PinNumber' in e.attrib:
                e.attrib['PinNumber'] = '1'
            n += 1
        cp = e.find('CiPort') if e.tag == 'Item' else None
        if cp is not None and e.attrib.get('CiID') == cid:
            cp.attrib['LocalName'] = '&ASC1'
            n += 1
    return n



# ---- 1. op-amps -> LM124A__OPAMP__1 ---------------------------------------
good_id = None
for it in root.iter('Item'):
    if it.attrib.get('Class') != 'CiModel':
        continue
    ci = it.find('CiModel')
    if (ci.attrib.get('LocalName') or '').replace('&ASC', '') == 'LM124A__OPAMP__1':
        good_id = it.attrib.get('CiID')
        break
print('LM124A__OPAMP__1 CiID', good_id)
GOOD_TMPL = '&ASCx%p_a %t1IN- %t1IN+ %t1OUT %tVS+ %tVS- %m'
nop = 0
for it in (root.iter('Item') if DO_MDL else []):
    if it.attrib.get('Class') != 'CiComponent':
        continue
    c = it.find('CiComponent')
    if c.attrib.get('Model') is None or c.attrib.get('Model') == good_id:
        continue
    if not nm_of(c).startswith('U'):
        continue
    c.attrib['Model'] = good_id
    for e in it.iter():
        for k in ('String', 'Value'):
            v = e.attrib.get(k)
            if v and '%p_a' in v:
                e.attrib[k] = GOOD_TMPL
    nop += 1
print('op-amps unified:', nop)

# ---- 2. source templates without "+" --------------------------------------
V_TMPL_DC = '&ASCv%p %t1 %t2 dc #1 ac #3'
V_TMPL_SIN = '&ASCv%p %t1 %t2 dc #3 ac #13 sin(#3 #1 #5 #7 #9 #11)'
V_TMPL_STUB = '&ASCv%p %t1 0 dc 12'          # literal value: no #N surprises
V_TMPL_STUB_N = '&ASCv%p %t1 0 dc -12'
V_TMPL_SINE_LIT = '&ASCv%p %t1 %t2 dc 0 ac 1 sin(0 1 1000 0 0 0)'
nsrc = 0
for ch in (list(elems) if DO_VT else []):
    c = ch.find('CiComponent')
    if c is None:
        continue
    t = tpl_item(c)
    if t is None:
        continue
    s = t.attrib.get('String') or ''
    if '%p %t1 %t2 dc' not in s:
        continue
    t.attrib['String'] = V_TMPL_SIN if 'sin(' in s else V_TMPL_DC
    nsrc += 1
print('source templates rewritten:', nsrc)

# ---- 3. VCC / VEE rail stubs -> dc sources, ground stubs dropped ----------
nstub = 0
ndrop = 0
for ch in (list(elems) if DO_STUB else []):
    c = ch.find('CiComponent')
    if c is None:
        continue
    nm = nm_of(c).lower()
    if nm not in ('vcc', 'vee'):
        continue
    if tpl_item(c) is not None:      # already converted
        continue
    cid = c.find('Ports/Item').attrib['CiID']
    x = None
    for e in root.iter():
        if e.attrib.get('PortID') == cid and e.attrib.get('Transformer-M20') is not None:
            x = float(e.attrib['Transformer-M20'])
            break
    if x is not None and x < 100:
        slots = list(attrs_of(c))
        val = '12' if nm == 'vcc' else '-12'
        pl = ET.Element('CiaParamList', {'Class': 'CiaParamList'})
        dbl = ET.SubElement(pl, 'doubles')
        ET.SubElement(pl, 'strings')
        par = ET.SubElement(pl, 'parameters')
        ind = ET.SubElement(pl, 'paramindicators')
        for i in range(16):
            v = val if i == 1 else '0'
            ET.SubElement(dbl, 'Item', {'Value': v})
            ET.SubElement(par, 'Item', {'Value': '&ASC' + v})
            ET.SubElement(ind, 'Item', {'Value': '1'})
        set_tmpl(c, slots, V_TMPL_STUB if nm == 'vcc' else V_TMPL_STUB_N)
        slots[2][:] = [pl]
        rename_pin(root, cid)
        nstub += 1
        print('  %s at x=%s -> dc source (%s)' % (nm, x, val))
    else:
        # The other stub sits on the ground net.  It must NOT be netlisted as a
        # source (-> "Parallel voltage sources found: Vcc_1, Vcc"), and simply
        # removing the component makes Multisim unable to open the file.
        # Give it a 1 T-ohm bleeder template instead: electrically invisible.
        slots = list(attrs_of(c))
        rail = 'vcc' if nm == 'vcc' else 'vee'
        set_tmpl(c, slots, '&ASCr%%p %s %%t1 1000000000000' % rail)
        rename_pin(root, cid)
        ndrop += 1
        print('  %s at x=%s neutralised as 1T bleeder (%s)' % (nm, x, rail))
print('stubs -> sources:', nstub, ' neutralised:', ndrop)

# ---- 3a. rail net names: "vcc"/"vee" make Multisim add its own built-in
#          VCC/VEE source -> "Parallel voltage sources found: Vcc_1, Vcc".
#          Rename the nets (CiNode LocalName) so our sources are the only ones.
if DO_RENNET:
    ren = {'vcc': 'p12v', 'vee': 'n12v'}
    nn = 0
    for e in root.iter():
        nd = e.find('CiNode') if e.tag == 'Item' else None
        if nd is None:
            continue
        cur = (nd.attrib.get('LocalName') or '').replace('&ASC', '').lower()
        if cur in ren:
            nd.attrib['LocalName'] = '&ASC' + ren[cur]
            nn += 1
    print('rail nets renamed:', nn)

# ---- 3b. resistors: drop the ".model vres%p r(...)" tail of the template ----
# Multisim's check rejects it ("Too many arguments for function 'r'"), no
# matter what the optional TEMP/TC1/TC2/TNOM slots contain.  A plain
#   r%p %t1 %t2 #1
# netlists to "rr11 a1 a2 3.9k" and is all a filter needs.
if DO_RTMPL:
    n = 0
    for ch in list(elems):
        c = ch.find('CiComponent')
        if c is None:
            continue
        t = tpl_item(c)
        if t is None:
            continue
        s = t.attrib.get('String') or ''
        if 'vres%p' not in s:
            continue
        t.attrib['String'] = '&ASCr%p %t1 %t2 #1'
        n += 1
    print('resistor templates simplified:', n)

# ---- 3c. input source V1 -> sine 1 Vpk / 1 kHz (+ ac 1) --------------------
# V1 was an AC-only source (dc 0 / ac 1): nothing to see in a transient or with
# an oscilloscope.  Take the parameter set + sine template of the VACS source
# V3 (the "1Vpk 1kHz" one) so both transient and AC analysis work.
if DO_VSINE:
    import copy
    srcpl = None
    v1c = None
    for ch in list(elems):
        c = ch.find('CiComponent')
        if c is None:
            continue
        if nm_of(c) == 'V3':
            srcpl = plist(c)
        elif nm_of(c) == 'V1':
            v1c = c
    if srcpl is not None and v1c is not None:
        for sub in attrs_of(v1c):
            p = sub.find('CiaParamList')
            if p is not None:
                sub.remove(p)
                sub.append(copy.deepcopy(srcpl))
                break
        t = tpl_item(v1c)
        if t is not None:
            t.attrib['String'] = V_TMPL_SINE_LIT
        print('  V1 -> sine source (literal 1Vpk/1kHz + ac 1)')

# ---- 4. input source V1: dc 0 / ac 1 (the .cir says "V1 in 0 AC 1") --------
if DO_VALSRC:
    for ch in list(elems):
        c = ch.find('CiComponent')
        if c is None or nm_of(c) != 'V1':
            continue
        p = plist(c)
        if p is None:
            continue
        for tag, idx, v in (('doubles', 1, '0'), ('doubles', 3, '1'),
                            ('parameters', 1, '&ASC0'), ('parameters', 3, '&ASC1')):
            lst = p.find(tag)
            if lst is not None and idx < len(lst):
                a = dict(lst[idx].attrib)
                a['Value'] = v
                lst[idx].attrib.clear()
                lst[idx].attrib.update(a)
        print('  V1 -> dc 0 ac 1')

tree.write(dst, encoding='ascii', xml_declaration=True)
print('written', dst)
