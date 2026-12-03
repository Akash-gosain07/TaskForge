import unittest,ast,tempfile
from pathlib import Path
from factory import contracts,package
from feature_catalog import test_source
class CompilerTests(unittest.TestCase):
    def test_seeds(self):
        for seed in range(100):
            a=list(contracts(seed))
            self.assertEqual(a,list(contracts(seed)))
            self.assertEqual(len({c.slug for c in a}),5)
            self.assertGreaterEqual(len({c.anchor for c in a}),4)
            for c in a:
                ast.parse(c.implementation);ast.parse(test_source(c))
                for m in c.mutations:
                    self.assertNotEqual(c.implementation,c.implementation.replace(*m))
                    ast.parse(c.implementation.replace(*m))
    def test_layout(self):
        with tempfile.TemporaryDirectory() as t:
            for c in contracts(42):
                package(Path(t),c,['tests/test_example.py::test_example'])
                for f in ('instruction.md','task.toml','environment/Dockerfile','solution/reference.patch','solution/solve.sh','tests/test.sh','tests/test_feature.py','tests/fail_to_pass.json','tests/pass_to_pass.json','tests/verify.py'):
                    self.assertTrue((Path(t)/c.slug/f).is_file())
