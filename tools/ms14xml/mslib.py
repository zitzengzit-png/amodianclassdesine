"""mslib.py - read/write the decompressed Multisim .ms14 XML (schematic geometry).

Transform convention of the file (verified against the pin positions):
a stored matrix [M00,M01,M10,M11,M20,M21] maps
    x' = M00*x + M10*y + M20
    y' = M01*x + M11*y + M21
(row-vector affine  [x y 1] * [[M00,M01,0],[M10,M11,0],[M20,M21,1]]).
compose(A, B) = "apply A, then B".
"""
import xml.etree.ElementTree as ET

DIAG = ('Project', 'UniqueSheets', 'SheetInfos', 'SheetContainer', 'Sheet',
        'Variable', 'DesignSheet', 'Sheet', 'XMLSubSheet', 'CIITHierDoc',
        'Diagram', 'CIITDiagram')
MATK = ('Transformer-M00', 'Transformer-M01', 'Transformer-M10', 'Transformer-M11',
        'Transformer-M20', 'Transformer-M21')
IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def norm(v):
    v = (v or '').replace('&amp;ASC', '').replace('&ASC', '')
    if '&UNI' in v:
        v = v.split('&UNI', 1)[1].split('_uc', 1)[0]
    return v.strip()


def read_mat(e):
    a = e.attrib
    if 'Transformer-M00' not in a:
        return None
    return (float(a.get('Transformer-M00', 1)), float(a.get('Transformer-M01', 0)),
            float(a.get('Transformer-M10', 0)), float(a.get('Transformer-M11', 1)),
            float(a.get('Transformer-M20', 0)), float(a.get('Transformer-M21', 0)))


def write_mat(e, M):
    def f(v):
        v = round(v, 4)
        if abs(v) < 1e-5:
            return '0'
        if abs(abs(v) - 1) < 1e-5:
            return '1' if v > 0 else '-1'
        return '%g' % v
    e.attrib['Transformer-M00'] = f(M[0])
    e.attrib['Transformer-M01'] = f(M[1])
    e.attrib['Transformer-M10'] = f(M[2])
    e.attrib['Transformer-M11'] = f(M[3])
    e.attrib['Transformer-M20'] = f(M[4])
    e.attrib['Transformer-M21'] = f(M[5])


def compose(A, B):
    """apply A then B"""
    return (B[0] * A[0] + B[2] * A[1], B[1] * A[0] + B[3] * A[1],
            B[0] * A[2] + B[2] * A[3], B[1] * A[2] + B[3] * A[3],
            B[0] * A[4] + B[2] * A[5] + B[4], B[1] * A[4] + B[3] * A[5] + B[5])


def inv_mat(M):
    a, b, c, d, e, f = M
    det = a * d - b * c
    if abs(det) < 1e-9:
        raise ZeroDivisionError('singular matrix')
    return (d / det, -b / det, -c / det, a / det,
            -(e * d - f * c) / det, (e * b - f * a) / det)


def apply_mat(M, x, y):
    return (M[0] * x + M[2] * y + M[4], M[1] * x + M[3] * y + M[5])


def ta(dx, dy):
    return (1.0, 0.0, 0.0, 1.0, dx, dy)


def rot90(about):
    return compose(ta(-about[0], -about[1]), compose((0.0, -1.0, 1.0, 0.0, 0.0, 0.0),
                                                     ta(about[0], about[1])))


def rot90b(about):
    return compose(ta(-about[0], -about[1]), compose((0.0, 1.0, -1.0, 0.0, 0.0, 0.0),
                                                     ta(about[0], about[1])))


def rot180(about):
    return compose(ta(-about[0], -about[1]), compose((-1.0, 0.0, 0.0, -1.0, 0.0, 0.0),
                                                     ta(about[0], about[1])))


# classes that carry the visible artwork inside a symbol
LEAF_CLASSES = ('CODLineComp', 'CODPolygonComp', 'CODMultiLineComp', 'CODRectComp',
                'CIITSymbolBorderRect', 'CIITSymTextCompName', 'CIITSymTextCompValue',
                'CIITSymTextCompLocation', 'CIITPinSymTextCompName',
                'CIITPinSymTextCompNumber', 'CIITPinConnectorComp')



class Ms(object):
    def __init__(self, path):
        self.tree = ET.parse(path)
        self.root = self.tree.getroot()
        node = self.root
        for t in DIAG:
            node = node.find(t)
        self.diag = node
        self.comp_container = node.find('Components').find('CODComposite')
        self.objects = self.comp_container.find('Objects')
        self.refs = self.comp_container.find('ReferencedComponents')
        self.comps = []
        self.links = []
        self.nodes = {}
        self.nettexts = []
        self._load()

    # ------------------------------------------------ loading
    def _load(self):
        for it in self.objects:
            cls = it.attrib.get('Class')
            if cls == 'CIITSymbolComp':
                self._load_comp(it, it.find('CIITSymbolComp'))
            elif cls == 'CIITLinkComp':
                el = it.find('CIITLinkComp')
                pts = [(float(p.attrib['X']), float(p.attrib['Y'])) for p in el.find('Points')]
                net = ''
                eo = el.find('ElectricalObject')
                if eo is not None:
                    for nm in eo.iter('Element'):
                        if nm.attrib.get('NetModifier') and nm.find('Item') is not None:
                            net = norm(nm.find('Item').attrib.get('Value'))
                self.links.append(dict(item=it, el=el, a=el.attrib.get('Connect1'),
                                       b=el.attrib.get('Connect2'), net=net, pts=pts,
                                       node=el.attrib.get('Node'),
                                       nodetext=el.attrib.get('NodeText')))
            elif cls == 'CODNodeTextComp':
                self.nettexts.append(dict(item=it, el=it.find('CODNodeTextComp')))
        for src, kind in ((self.refs, 'end'), (self.objects, 'junc')):
            for it in src:
                if it.attrib.get('Class') != 'CODPinComp':
                    continue
                el = it.find('CODPinComp')
                if el is None or 'CenterX' not in el.attrib:
                    continue
                cl = el.find('ConnectList')
                self.nodes[it.attrib['ID']] = dict(
                    id=it.attrib['ID'], x=float(el.attrib['CenterX']),
                    y=float(el.attrib['CenterY']), el=el, kind=kind,
                    text=norm(el.attrib.get('Text', '')),
                    conns=[c.attrib.get('ID') for c in cl] if cl is not None else [])

    def _load_comp(self, it, inner):
        name = val = ''
        pins = []
        for c in inner.iter():
            cls = c.attrib.get('Class')
            if cls == 'CIITSymTextCompName' and c.attrib.get('Output') and not name:
                name = norm(c.attrib['Output'])
            elif cls == 'CIITSymTextCompValue' and c.attrib.get('Output') and not val:
                val = norm(c.attrib['Output'])
            elif cls == 'CIITPinSymbolComp':
                ps = c.find('CIITPinSymbolComp')
                if ps is None:
                    continue
                pname = norm(ps.attrib.get('PinName', ''))
                for sub in c.iter():
                    if sub.attrib.get('Class') == 'CIITPinConnectorComp':
                        con = sub.find('CIITPinConnectorComp')
                        if con is None:
                            continue
                        cl = con.find('ConnectList')
                        cods = [x.attrib.get('ID') for x in cl] if cl is not None else []
                        pins.append(dict(name=pname, conn=sub.attrib.get('ID'), cods=cods,
                                         el=con, local=(float(con.attrib['ptCenterX']),
                                                        float(con.attrib['ptCenterY']))))
        comp = dict(name=name, val=val, item=it, inner=inner, pins=pins)
        self.comps.append(comp)
        par = {}
        for e in inner.iter():
            for c in e:
                par[c] = e
        comp['_par'] = par
        self._handles(comp)

    def _handles(self, comp):
        """elements that carry the placement transform:
        - if the symbol root has a matrix -> only the root,
        - else (flattened import) -> every matrix element whose ancestors
          below the root have no matrix."""
        inner = comp['inner']
        if read_mat(inner) is not None:
            comp['handles'] = [inner]
            return
        hs = []

        def walk(e, has_mat):
            for c in e:
                if read_mat(c) is not None:
                    if not has_mat:
                        hs.append(c)
                    walk(c, True)
                else:
                    walk(c, has_mat)
        walk(inner, False)
        comp['handles'] = hs

    def anc_mat(self, comp, e):
        """product of the matrices of e's ancestors (nearest parent first)."""
        par = comp['_par']
        A = IDENT
        x = par.get(e)
        while x is not None:
            if x is comp['inner']:
                m = read_mat(x)
                if m:
                    A = compose(A, m)
                break
            m = read_mat(x)
            if m:
                A = compose(A, m)
            x = par.get(x)
        return A

    # ------------------------------------------------ geometry helpers
    def pin_xy(self, comp, pin):
        for cid in pin['cods']:
            n = self.nodes.get(cid)
            if n is not None:
                return n['x'], n['y']
        raise KeyError('pin position unknown: %s' % comp['name'])

    def move_comp(self, comp, dx, dy):
        T = ta(dx, dy)
        for h in comp['handles']:
            write_mat(h, compose(read_mat(h), T))
        for p in comp['pins']:
            for cid in p['cods']:
                n = self.nodes.get(cid)
                if n is None:
                    continue
                n['x'] += dx
                n['y'] += dy
                n['el'].attrib['CenterX'] = '%g' % n['x']
                n['el'].attrib['CenterY'] = '%g' % n['y']

    def rotate_comp(self, comp, R):
        for h in comp['handles']:
            write_mat(h, compose(read_mat(h), R))
        for p in comp['pins']:
            for cid in p['cods']:
                n = self.nodes.get(cid)
                if n is None:
                    continue
                n['x'], n['y'] = apply_mat(R, n['x'], n['y'])
                n['el'].attrib['CenterX'] = '%g' % n['x']
                n['el'].attrib['CenterY'] = '%g' % n['y']

    def place_pin(self, comp, pin, target):
        x, y = self.pin_xy(comp, pin)
        self.move_comp(comp, target[0] - x, target[1] - y)

    def place_comp(self, comp, pin, target, want_dir=None):
        if want_dir is not None and len(comp['pins']) == 2:
            p0, p1 = comp['pins']
            if p0 is not pin:
                p0, p1 = p1, p0
            x0, y0 = self.pin_xy(comp, p0)
            x1, y1 = self.pin_xy(comp, p1)
            tgt = (want_dir[0], want_dir[1])

            def d(vx, vy):
                if abs(vx) > abs(vy):
                    return (1 if vx > 0 else -1, 0)
                return (0, 1 if vy > 0 else -1)

            c = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
            if d(x1 - x0, y1 - y0) != tgt:
                for R in (rot90(c), rot90b(c), rot180(c)):
                    q0 = apply_mat(R, x0, y0)
                    q1 = apply_mat(R, x1, y1)
                    if d(q1[0] - q0[0], q1[1] - q0[1]) == tgt:
                        self.rotate_comp(comp, R)
                        break
                else:
                    raise ValueError('cannot orient %s' % comp['name'])
        self.place_pin(comp, pin, target)

    def set_text(self, comp, kind, pos):
        """put the name/value text of comp at absolute anchor pos (no rotation)"""
        want = ('CIITSymTextCompName' if kind == 'name' else 'CIITSymTextCompValue')
        for e in comp['inner'].iter():
            if e.attrib.get('Class') != want or not e.attrib.get('Output'):
                continue
            # the element that actually owns text output has a transform
            if read_mat(e) is None:
                continue
            A = self.anc_mat(comp, e)
            write_mat(e, compose(ta(pos[0], pos[1]), inv_mat(A)))
            e.attrib['HorizontalAlign'] = '1'
            e.attrib['VerticalAlign'] = '0'
            return True
        return False

    def set_link_points(self, link, pts):
        pts_el = link['el'].find('Points')
        for ch in list(pts_el):
            pts_el.remove(ch)
        for (x, y) in pts:
            ET.SubElement(pts_el, 'Item', {'X': '%g' % x, 'Y': '%g' % y})
        link['pts'] = list(pts)

    def set_node(self, nid, x, y):
        n = self.nodes[nid]
        n['x'], n['y'] = x, y
        n['el'].attrib['CenterX'] = '%g' % x
        n['el'].attrib['CenterY'] = '%g' % y

    def save(self, path):
        self.tree.write(path, encoding='ascii', xml_declaration=True)

