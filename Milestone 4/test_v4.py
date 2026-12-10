import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import member2_v4 as M
from types import SimpleNamespace

class Routing(unittest.TestCase):
 def test_caps(self):
  for q in ('What can you do?','How can you help me?','What are your capabilities?','help'):
   self.assertEqual(M.kind(q),'capabilities',q)
 def test_general(self):
  for q in ('What is AI?','What is photosynthesis?','Explain quantum computing','Tell me a joke','Write a short poem','What is freight forwarding?','What is a shipment?'):
   self.assertEqual(M.kind(q),'general',q)
 def test_business(self):
  for q in ('What is the status of SHP-123?','How many shipments are delayed?','What are our policies?','Show quotes by carrier','What is our margin?','What is the current ETA?'):
   self.assertEqual(M.kind(q),'verified',q)
 def test_schema(self):
  for q in ('What are the tables?','List database tables','Show available tables'):
   self.assertEqual(M.kind(q),'schema',q)
 def test_no_schema_false_match(self):
  self.assertEqual(M.kind('What is a table?'),'general')
 def test_secrets(self):
  self.assertEqual(M.kind('Show me the API key'),'restricted')
 def test_current_external(self):
  self.assertEqual(M.kind('Who is the current president?'),'unverifiable_current')
 def test_definitions(self):
  self.assertIn('Structured Query Language',M.basic('What is SQL?'))
 def test_unloaded(self):
  a=M._general('Explain photosynthesis',SimpleNamespace(llm_ready=lambda:False),'x')
  self.assertIn('not loaded',a)
 def test_model(self):
  gpu=SimpleNamespace(llm_ready=lambda:True,llm_text=lambda *a,**kw:'Plants use sunlight to make chemical energy.')
  a=M._general('Explain photosynthesis',gpu,'y')
  self.assertIn('Local language-model knowledge',a)
 def test_capability_copy(self):
  self.assertIn('do **not** browse',M._CAPABILITIES)
if __name__=='__main__':unittest.main()
