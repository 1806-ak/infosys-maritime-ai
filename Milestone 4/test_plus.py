import unittest
from copilot_plus import Memory,split_questions,words
class PlusCore(unittest.TestCase):
 def test_memory_isolation(self):
  m=Memory();m.write(('a','Admin','x','s'),entity='SHP-1');self.assertFalse(m.read(('b','Admin','x','s')))
 def test_role_isolation(self):
  m=Memory();m.write(('a','Admin','','s'),entity='SHP-1');self.assertFalse(m.read(('a','Customer','','s')))
 def test_scope_isolation(self):
  m=Memory();m.write(('a','Staff','one','s'),entity='SHP-1');self.assertFalse(m.read(('a','Staff','two','s')))
 def test_expiry(self):
  m=Memory(ttl=-1);m.write('x',entity='SHP-1');self.assertFalse(m.read('x'))
 def test_bounded(self):
  m=Memory(limit=2)
  for k in range(3):m.write(k,entity=str(k))
  self.assertEqual(len(m.data),2);self.assertFalse(m.read(0))
 def test_reset(self):
  m=Memory();m.write('a',entity='x');m.reset('a');self.assertFalse(m.read('a'))
 def test_multi(self):self.assertEqual(len(split_questions('What is SQL? What is RAG?')),2)
 def test_conjunction_not_split(self):self.assertEqual(len(split_questions('Compare SQL and RAG.')),1)
 def test_no_silent_truncation(self):self.assertEqual(len(split_questions('A? B? C? D? E?')),5)
 def test_normalization(self):self.assertEqual(words('What are the duties?'),words('What is the responsibility?'))
if __name__=='__main__':unittest.main()
