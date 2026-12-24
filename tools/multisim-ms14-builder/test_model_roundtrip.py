"""Regression checks for SPICE whitespace in Multisim XML attributes."""
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import ms14
import msedit
import build


class ModelWhitespaceTests(unittest.TestCase):
    def test_clean_base_models_and_numbering(self):
        c = msedit.Circuit(ms14.decode(Path(__file__).with_name('base_clean.ms14').read_bytes()))
        for e in c.root.iter():
            for v in e.attrib.values():
                if '.subckt' in v.lower():
                    self.assertIn('\n', v)
        build.rename(c, 'S1', 'S11')
        build.sync_refdes(c)
        entry = next(e for e in c.root.iter('CIRToInfoMapItem')
                     if e.get('CIRKey') == '&ASCS11')
        self.assertEqual(entry.find('RefDesInfo').get('IRNumber'), '11')
        self.assertEqual(entry.find('RefDesInfo/RefDesInfoData').get('Number'), '11')
        c.delete('S11')
        self.assertFalse(any(e.get('CIRKey') == '&ASCS11'
                             for e in c.root.iter('CIRToInfoMapItem')))

    def test_quotes_and_all_whitespace(self):
        for ending in (b"\n", b"\r\n", b"\r"):
            model = ending.join((b'.MODEL TEST d_chip (behaviour=&quot;',
                                 b'+/inputs\tA', b'+/outputs Y', b'&quot;)'))
            raw = b'<root model="' + model + b'"/>'
            actual = ET.fromstring(msedit._attr_ws_refs(raw)).get('model')
            self.assertEqual(actual, model.decode().replace('&quot;', '"'))

    def test_existing_references_and_single_quotes(self):
        raw = b"<root model='a&#10;b\tc\r\nd'/>"
        self.assertEqual(ET.fromstring(msedit._attr_ws_refs(raw)).get('model'),
                         'a\nb\tc\r\nd')


def check_reference(path):
    raw = ms14.decode(Path(path).read_bytes())
    # Independent attribute extractor: do not use the parser under test to
    # establish the expected original model contents.
    pattern = rb'\b(?:String|Value)="([^"<>]*)"'
    def models(xml):
        return [m.group(1) for m in re.finditer(pattern, xml)
                if any(token in m.group(1).lower()
                       for token in (b'.subckt', b'.model', b'%t'))]
    encoded = ms14.encode(msedit.Circuit(raw).tobytes())
    result = ms14.decode(encoded)
    assert models(result) == models(raw), 'Original model bytes changed'
    print('Reference roundtrip: %d model/template attributes unchanged' % len(models(raw)))


if __name__ == '__main__':
    if len(sys.argv) > 1:
        check_reference(sys.argv.pop())
    unittest.main()
