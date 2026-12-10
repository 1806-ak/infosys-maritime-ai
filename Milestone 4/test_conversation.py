import unittest,sqlite3
from types import SimpleNamespace
import member2_conversation as M

class TestConversation(unittest.TestCase):
 def test_schema_variations(self):
  for q in ('what are the table','what are the tables?','List database tables','show tables','which tables are available?'):
   self.assertTrue(M.schema_intent(q),q)
  self.assertFalse(M.schema_intent('what is a table'))
 def test_schema_only_allowlist(self):
  c=sqlite3.connect(':memory:')
  for n in ('users','password_resets','shipments','freight_quotes','alerts'):c.execute('CREATE TABLE '+n+'(id INTEGER)')
  a=M.describe_schema(c)
  self.assertIn('shipments',a);self.assertIn('freight_quotes',a)
  self.assertNotIn('password_resets',a);self.assertNotIn('`users`',a)
 def test_general_routing(self):
  self.assertTrue(M.general_intent('What is photosynthesis?'))
  self.assertTrue(M.general_intent('Explain how a rainbow forms'))
  self.assertFalse(M.general_intent('What is the shipment status?'))
  self.assertFalse(M.general_intent('What is the current quote margin?'))
  self.assertFalse(M.general_intent('what is photosynthesis?',True))
  self.assertFalse(M.general_intent('What is the password?'))
 def test_known_canned(self):
  gpu=SimpleNamespace(llm_ready=lambda:False)
  self.assertIn('Structured Query Language',M.general_answer('What is SQL?',gpu))
 def test_model_failure_is_not_hallucinated(self):
  gpu=SimpleNamespace(llm_ready=lambda:False)
  self.assertIn('not loaded',M.general_answer('What is photosynthesis?',gpu))
 def test_general_generated_label(self):
  gpu=SimpleNamespace(llm_ready=lambda:True,llm_text=lambda *a,**kw:'Photosynthesis converts light energy into chemical energy in plants.')
  self.assertIn('not verified',M.general_answer('What is photosynthesis?',gpu))
if __name__=='__main__':unittest.main()
