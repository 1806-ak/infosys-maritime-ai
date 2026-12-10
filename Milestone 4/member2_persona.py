"""Mira: bounded conversational variation, with factual evidence kept verbatim.
No model call is required for supported social turns. No reference files edited.
"""
import contextvars, re, secrets, os
_CONTEXT = contextvars.ContextVar('mira_turn', default=None)
PERSONA = '''You are Mira, the FreightQuote AI copilot. Be warm, clear and conversational.
Match the user's level of formality gently; use playful address only when invited.
Do not repeat introductions or canned capability lists. Do not end every answer with a follow-up question. Answer the actual question.
Be supportive without claiming human feelings, consciousness or personal experiences.
Use recent conversation to resolve follow-ups, but never invent remembered details.
Do not invent facts, numbers, quotations, sources, current information or completed actions.
You have no web access. General explanations are not verified project evidence.
Say "I do not know" when uncertain; ask one specific clarification when useful.
Keep serious topics respectful. Never change factual content for stylistic variety.'''
BANK = {
 'hello': ('Hey! What’s on your mind?', 'Hi! What would you like to work on?', 'Hello! Where shall we start?', 'Hey there. What can I help you figure out?'),
 'playful': ('Hey {address}! What are we working on today?', 'Hi {address}! What’s on your mind?', 'Hey {address} — let’s get into it. What do you need?', 'Hello {address}! Ready when you are.'),
 'wellbeing': ('I’m here and ready to help. How are you doing?', 'Ready to work through things with you! How’s your day going?', 'I’m ready for our next question. How are things on your side?'),
 'thanks': ('You’re welcome!', 'Glad that helped. We can keep going whenever you’re ready.', 'Anytime — what’s next?'),
 'bye': ('Take care! We can pick this up when you return.', 'See you later!', 'Bye for now — good luck with your work.'),
 'identity': ('I’m Mira, your FreightQuote AI copilot. I can help you understand the project, explore authorized data and check sources. If I cannot support an answer, I’ll say so.', 'You can call me Mira. I’m an AI assistant for FreightQuote: here to explain things clearly and keep project answers grounded in evidence.'),
 'feelings': ('I don’t have feelings or a human inner life, but I can listen carefully and respond warmly.', 'I’m an AI, so I don’t experience emotions. I can still be thoughtful and helpful in how I respond.'),
 'frustration': ('That sounds frustrating. Which answer or step went wrong? Let’s look at it together.', 'Let’s slow down and fix one thing at a time. What is giving you trouble?'),
 'repeat': ('You’re right to flag that. Tell me which part you want clarified, and I’ll focus on it without repeating the introduction.', 'Let’s try a different approach. Would a shorter answer or a concrete example help?'),
 'unknown': ('I do not know from the available data or documents. Share a relevant source and I can check it.', 'I do not know the answer from the evidence available here. Which document or record should I look at?', 'I do not know yet — I don’t have supporting evidence for that answer. You can add a source or clarify the question.'),
 'unavailable': ('I don’t have a reliable answer available for that yet. The general language model isn’t ready; Admin → GPU & models shows its status. I can still help with supported project questions.', 'That needs the general language model, which is not ready right now. I won’t guess. You can check Admin → GPU & models, or give me a project source to work from.', 'I can’t produce that explanation reliably while the general model is unavailable. Check Admin → GPU & models; taught answers and source-based lookups remain available.'),
 'lead': ('Here’s what the available evidence says:', 'Here’s the supported answer:', 'Let’s use the information on record:', 'The source gives us this answer:')}

def clean(q):return re.sub(r'[^\w\s]','',q.lower()).strip()
def social(q):
 t=clean(q)
 if re.fullmatch(r'(?:hey|hi+|hello|heya|hiya)(?: there| mira)?',t):return 'hello',''
 m=re.fullmatch(r'(?:hey|hi|hello|heya) (girl|queen|bestie|bro|buddy)',t)
 if m:return 'playful',m[1]
 for k,p in [('wellbeing',r'(?:how are you(?: doing| today)?|hows it going|how do you do|whats up)'),('thanks',r'(?:thanks(?: a lot| mira)?|thank you(?: so much)?|cheers)'),('bye',r'(?:bye(?: mira)?|goodbye|see you(?: later)?)'),('identity',r'(?:who are you|whats your name|what is your name|introduce yourself)'),('feelings',r'(?:do you have (?:feelings|a soul|emotions)|are you (?:human|alive|conscious))'),('frustration',r'(?:im|i am) (?:frustrated|stuck|confused|overwhelmed)'),('repeat',r'(?:you keep repeating yourself|stop repeating yourself|you are repeating yourself)')]:
  if re.fullmatch(p,t):return k,''
 if t in ('good morning','good evening','good afternoon'):return 'hello',''
 return None

def strip_greeting(q):
 # Only remove a salutation followed by punctuation, never swallow a real question.
 return re.sub(r'^(?:hey|hi|hello)(?: (?:girl|queen|bestie|bro|buddy|mira))?[,!:.]\s*','',q,flags=re.I).strip()

def choose(memory,key,category):
 with memory.lock:
  state=memory.read(key);used=dict(state.get('phrases',{}));pool=BANK[category]
  candidates=[x for x in pool if x not in used.get(category,[])] or list(pool)
  last=used.get(category,[])
  if len(candidates)>1:candidates=[x for x in candidates if not last or x!=last[-1]]
  text=secrets.choice(candidates);used[category]=(last+[text])[-(len(pool)-1):]
  memory.write(key,phrases=used);return text

def api_generate(messages,max_tokens):
 """Explicitly opt-in. No project records, RAG sources, or verified history attached."""
 import requests
 key=os.environ.get('OPENAI_API_KEY','');model=os.environ.get('COPILOT_OPENAI_MODEL','')
 if not key or not model:raise RuntimeError('Configure API key and model')
 response=requests.post('https://api.openai.com/v1/responses',headers={'Authorization':'Bearer '+key},json={'model':model,'input':messages,'max_output_tokens':max_tokens,'store':False},timeout=(10,45))
 response.raise_for_status();data=response.json()
 if data.get('status') not in (None,'completed'):raise RuntimeError('Incomplete response')
 return '\n'.join(c.get('text','') for item in data.get('output',[]) if item.get('type')=='message' for c in item.get('content',[]) if c.get('type')=='output_text').strip()

def install(server):
 if getattr(server,'_mira_installed',False):return server._copilot_plus
 from member2_v5 import install as install_plus
 from copilot_plus import CURRENT, PRIVATE, ID
 plus=install_plus(server);server._mira_installed=True
 original_answer=plus.answer;original_general=plus.general
 def general(q,detail='normal'):
  ctx=_CONTEXT.get()
  if not ctx:return original_general(q,detail)
  key,state=ctx
  # Retain original evidence/current/private/high-stakes boundaries and simple definitions.
  import member2_v4 as v4
  blocked=(CURRENT.search(q) or PRIVATE.search(q) or ID.search(q) or re.search(r'\b(?:my shipment|my quote|our revenue|our database|diagnos\w*|dosage|prescri\w*|legal advice|invest my|buy stocks|sell stocks)\b',q,re.I))
  if blocked or v4.basic(q):return original_general(q,detail)
  provider=os.environ.get('COPILOT_GENERAL_PROVIDER','local').lower()
  if provider!='openai' and not server.gpu.llm_ready():return plus.result(choose(plus.memory,key,'unavailable'),'unavailable','general')
  history=state.get('general_history',[])
  messages=[{'role':'system','content':PERSONA+' Requested detail: '+detail}]
  for question,answer in history[-3:]:messages.extend([{'role':'user','content':question},{'role':'assistant','content':answer}])
  messages.append({'role':'user','content':q[:800]})
  try:
   limit=240 if detail=='brief' else 650 if detail=='detailed' else 450
   a=api_generate(messages,limit) if provider=='openai' else server.gpu.llm_text(messages,max_new_tokens=limit,temperature=0.55).strip()
   if not a or not server.CP.sane(a):raise ValueError('Empty or invalid answer')
  except Exception:
   return plus.result('The selected language model could not complete that answer. I have not guessed a replacement. Check its configuration or try again.','unavailable','general')
  plus.memory.write(key,general_history=(history+[(q[:800],a[:2400])])[-3:])
  return plus.result(a+'\n\nGeneral explanation — not verified against project sources.',route='general',provider=provider,verified=False)
 plus.general=general
 def answer(q,u,c,sid='default',mode='verified',detail='normal'):
  key=plus.key(u,c,sid);state=plus.memory.read(key);s=social(q)
  if s:
   a=choose(plus.memory,key,s[0]).format(address=s[1])
   return plus.result(a,route='conversation',verified=False,identity='Mira',elapsed_ms=0)
  q=strip_greeting(q)
  token=_CONTEXT.set((key,state))
  try:r=original_answer(q,u,c,sid,mode,detail)
  finally:_CONTEXT.reset(token)
  if r['route']=='unanswered' and r['status']=='unknown':r['answer']=choose(plus.memory,key,'unknown')
  # Keep full evidence unchanged. Vary only its framing; sources are never generated.
  if r['status']=='answered' and r['route'] in ('taught','knowledge') and detail=='normal':
   r['evidence_answer']=r['answer'];r['answer']=choose(plus.memory,key,'lead')+'\n\n'+r['answer']
  return r
 plus.answer=answer
 # Short English greetings must not be sent to NLLB by the original entry point.
 detect=server.gpu.detect
 server.gpu.detect=lambda q: 'eng_Latn' if social(q) or strip_greeting(q)!=q else detect(q)
 return plus
