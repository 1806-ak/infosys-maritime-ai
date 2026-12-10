import unittest, os
from unittest.mock import patch, Mock
from member2_persona import social,strip_greeting,choose,BANK,api_generate
from copilot_plus import Memory
class PersonaTests(unittest.TestCase):
 def test_social(self):
  for q in ['Hey','Hey girl','How are you?','Who are you?','Do you have feelings?','Thanks','Good morning']:
   self.assertIsNotNone(social(q))
 def test_not_keyword_hijack(self):
  for q in ['How are your shipments doing?','Hey girl, show my shipment','Thanks, but what is my ETA?','Who are your carriers?']:
   self.assertIsNone(social(q))
 def test_strip(self):self.assertEqual(strip_greeting('Hey girl, how many shipments?'),'how many shipments?')
 def test_no_strip_topic(self):self.assertEqual(strip_greeting('hey freight rates'),'hey freight rates')
 def test_variation(self):
  m=Memory()
  for cat in BANK:
   values=[choose(m,'a',cat) for _ in range(30)]
   self.assertTrue(all(a!=b for a,b in zip(values,values[1:])))
 def test_isolation(self):
  m=Memory();choose(m,'a','hello');self.assertEqual(m.read('b'),{})
 def test_reset(self):
  m=Memory();choose(m,'a','hello');m.reset('a');self.assertEqual(m.read('a'),{})
 def test_identity_honest(self):
  self.assertTrue(all('AI' in x for x in BANK['identity']))
 def test_api_payload(self):
  messages=[{'role':'user','content':'Explain a database'}]
  response=Mock();response.json.return_value={'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':'Example answer'}]}]}
  with patch.dict(os.environ,{'OPENAI_API_KEY':'test-only','COPILOT_OPENAI_MODEL':'configured-model'}),patch('requests.post',return_value=response) as post:
   self.assertEqual(api_generate(messages,250),'Example answer')
   data=post.call_args.kwargs['json'];self.assertFalse(data['store']);self.assertEqual(data['input'],messages);self.assertEqual(data['model'],'configured-model');self.assertNotIn('tools',data)
 def test_api_missing_config(self):
  with patch.dict(os.environ,{'OPENAI_API_KEY':'','COPILOT_OPENAI_MODEL':''}),patch('requests.post') as post:
   with self.assertRaises(RuntimeError):api_generate([],200)
   post.assert_not_called()
 def test_api_failure(self):
  with patch.dict(os.environ,{'OPENAI_API_KEY':'test','COPILOT_OPENAI_MODEL':'test'}),patch('requests.post',side_effect=TimeoutError):
   with self.assertRaises(TimeoutError):api_generate([],200)
 def test_api_incomplete(self):
  response=Mock();response.json.return_value={'status':'incomplete','output':[]}
  with patch.dict(os.environ,{'OPENAI_API_KEY':'test','COPILOT_OPENAI_MODEL':'test'}),patch('requests.post',return_value=response):
   with self.assertRaises(RuntimeError):api_generate([],200)
if __name__=='__main__':unittest.main()
