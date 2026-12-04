import tempfile
import unittest
from pathlib import Path

from factory import contracts, discover


class DiscoveryTests(unittest.TestCase):
    def test_rank_and_novelty(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            definitions = ['class ' + name + ':\n    def public(self): pass' for name in ('Context', 'Command', 'Group', 'ParamType')]
            definitions[-1] += '\n    def convert(self): pass'
            (root / 'core.py').write_text('\n'.join(definitions))
            result = discover(root, contracts(42))
            self.assertEqual(result['candidates'][0]['anchor'], 'ParamType')
            self.assertEqual(len(result['selected']), 5)
            (root / 'feature_types.py').touch()
            with self.assertRaisesRegex(ValueError, 'existing feature'):
                discover(root, contracts(42))
