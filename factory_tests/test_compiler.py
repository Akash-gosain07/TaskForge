import unittest, ast, tempfile
from pathlib import Path
from factory import contracts, source, package
class CompilerTests(unittest.TestCase):
    def test_seeds(self):
        for seed in range(100):
            a=list(contracts(seed))
            self.assertEqual(a,list(contracts(seed)))
            self.assertEqual(len({c[0] for c in a}),5)
            for c in a:
                ast.parse(source(c))
                self.assertNotEqual(source(c),source(c).replace(*c[-1]))
    def test_layout(self):
        with tempfile.TemporaryDirectory() as t:
            for c in contracts(42):
                package(Path(t),c,['tests/test_example.py::test_example'])
                for f in ('instruction.md','task.toml','environment/Dockerfile','solution/reference.patch','solution/solve.sh','tests/test.sh','tests/test_feature.py','tests/fail_to_pass.json','tests/pass_to_pass.json','tests/verify.py'):
                    self.assertTrue((Path(t)/c[0]/f).is_file())
