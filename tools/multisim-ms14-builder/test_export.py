import unittest
from unittest.mock import patch
import mcp_server
import simulation

class ExportTests(unittest.TestCase):
    def test_missing_choice_does_not_export(self):
        for name in ('export_image', 'export_figure'):
            with patch('simulation.export') as export:
                result=mcp_server.call(name, {'ms14':'input.ms14','output':'out.png'})
                self.assertEqual(result['status'],'needs_user_choice')
                export.assert_not_called()

    def test_real_sample_statistics(self):
        text=simulation.measured_text({'times':[0,.1,.2], 'values':[4.,4.,4.]})
        self.assertIn('V: 4 V',text)
        self.assertIn('V(p-p): 0 V',text)
        self.assertIn('V(rms): 4 V',text)
        self.assertIn('V(dc): 4 V',text)

    def test_invalid_samples_rejected(self):
        for values in ([],[1.],[float('nan'),1.]):
            with self.assertRaises(ValueError): simulation.measured_text({'times':[0,.1], 'values':values})

    def test_invalid_mode_rejected_before_read(self):
        with self.assertRaises(ValueError): simulation.export('missing.ms14','out.png','wrong')

if __name__=='__main__':unittest.main()
