"""Offline matching regression tests: python -m unittest test_extension -v"""
import unittest,json,pathlib
from member2_extension import safe_match,INTENTS
class MatchingTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.rows=json.loads((pathlib.Path(__file__).parent/'corpus.json').read_text())
 def test_all_exact(self):
  for r in self.rows: self.assertEqual(safe_match(r['question'],self.rows),r)
 def test_no_generic_keyword_only_match(self):
  for q in ['customs','quote price','copilot','weather specialist','What is the route specialist salary?','What is the current margin specialist salary?','What is the customs specialist favorite movie?','How many quotes need approval today?','How do sequential approval chains not work?']:
   self.assertIsNone(safe_match(q,self.rows),q)
 def test_ambiguity_abstains(self):
  rows=[{'question':'Explain safe cargo release process','keywords':'','answer':'A'},{'question':'Explain safe cargo release procedure','keywords':'','answer':'B'}]
  self.assertIsNone(safe_match('Explain safe cargo release',rows))
 def test_punctuation_normalization(self):
  r=self.rows[0];self.assertEqual(safe_match('  '+r['question'].upper()+'!!! ',self.rows),r)
 def test_intents_are_readonly(self):
  for _,_,sql,_ in INTENTS:
   self.assertTrue(sql.startswith('SELECT '));self.assertNotIn(';',sql)
if __name__=='__main__':unittest.main()
