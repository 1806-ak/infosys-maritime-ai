import unittest
from member2_dialogue import capability,topic,style,record_reference,extra_social,native_mode,name_intro,name_query
class DialogueTests(unittest.TestCase):
 def test_capabilities_variants(self):
  for q in ['What can you do?','umm can you tell me what all you can do?','mm....what can you do?','What are you capable of?']:self.assertTrue(capability(q))
 def test_style_variants(self):
  for q in ['make it easier','make your previous answer easier to understand','simplify that','shorter']:self.assertEqual(style(q),'brief')
 def test_topic_followup(self):self.assertEqual(style('hmm tell me how it works'),'detailed')
 def test_no_social_entity(self):
  for q in ['its fine!','hii mira! its so nice talking to you','I think it is interesting','make it easier']:self.assertFalse(record_reference(q,{}))
 def test_true_entity(self):
  for q in ['What is its status?','Where is it?','What is its ETA?']:self.assertTrue(record_reference(q,{}))
 def test_route_aliases(self):
  for q in ['route','tell me about route ai in this app','tell me how routes ai actually work. i am completely new to this app']:self.assertEqual(topic(q),'route')
 def test_no_route_overmatch(self):
  for q in ['What is the route specialist favorite movie?','What is the route salary?','Show route for SHP-0001']:self.assertIsNone(topic(q))
 def test_friend_is_not_operations(self):
  for q in ['you are my best friend mira','i consider you my best friend mira']:self.assertEqual(native_mode(q,{}),'general')
 def test_business_planner_retained(self):self.assertIsNone(native_mode('Quotes with margin below 10%',{}))
 def test_social_variants(self):
  for q in ['its fine!','hii mira! its so nice talking to you','hehe im just joking']:self.assertIsNotNone(extra_social(q))
 def test_app_is_verified(self):self.assertEqual(native_mode('Tell me about route ai in this app',{}),'verified')
 def test_name_not_adjective(self):
  self.assertEqual(name_intro('im ana'),'Ana')
  for q in ['I am tired','I am new','I am not happy']:self.assertIsNone(name_intro(q))
 def test_name_query(self):self.assertTrue(name_query('What is my name?'))
if __name__=='__main__':unittest.main()
