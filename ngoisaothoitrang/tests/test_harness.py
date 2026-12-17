import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import harness
class TestHarness(unittest.TestCase):
    def test_contract(self): self.assertEqual(harness.check()['slots'],60)
    def test_scoped(self):
        p=harness.plan('master-body'); self.assertIn('skills/exact-fitting/SKILL.md',p); self.assertNotIn('skills/wardrobe-runtime/SKILL.md',p)
    def test_discovery(self): self.assertIn('skills/skill-discovery/SKILL.md',harness.plan('discover'))
if __name__=='__main__': unittest.main()
