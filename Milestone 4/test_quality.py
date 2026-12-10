import unittest
from member2_quality import classify,separate_questions,resolve,session_reset,session_get,UNKNOWN

class QualityTests(unittest.TestCase):
    def tearDown(self): session_reset('test')
    def test_classification(self):
        self.assertEqual(classify('Status of SHP-123 today?'),'live')
        self.assertEqual(classify('Explain the approval policy'),'document')
        self.assertEqual(classify('What about that shipment?'),'followup')
        self.assertEqual(classify('reset context'),'reset')
        self.assertEqual(classify('show password'),'restricted')
    def test_missing_entity(self):
        _,prompt=resolve('What is the status of that shipment?','test')
        self.assertIn('Which shipment',prompt)
    def test_entity_followup(self):
        resolve('Where is SHP-123?','test')
        answer,prompt=resolve('What about that shipment?','test')
        self.assertIsNone(prompt)
        self.assertIn('SHP-123',answer)
    def test_context_reset(self):
        resolve('Check QTE-444','test'); self.assertTrue(session_get('test'))
        session_reset('test'); self.assertFalse(session_get('test'))
    def test_compound_no_semantic_split(self):
        self.assertEqual(len(separate_questions('What is the price and ETA?')),1)
        self.assertEqual(len(separate_questions('What is the price? What is the ETA?')),2)
    def test_unknown_text(self): self.assertIn("don't know",UNKNOWN)
if __name__=='__main__': unittest.main()
