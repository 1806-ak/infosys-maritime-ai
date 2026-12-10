"""Mira v7: dialogue before operational planning; app claims require evidence."""
import re,json,hashlib,os,time
from pathlib import Path
from copilot_plus import ID,PRIVATE,INSTRUCTION,OPERATION

def norm(q):
 t=q.lower().replace('’',"'");t=re.sub(r'[^\w\s]',' ',t)
 t=re.sub(r'\s+',' ',t).strip()
 return re.sub(r'^(?:(?:umm*|hmm*|mm+|uh|well|okay|ok|please)\s+)+','',t)

def capability(q):
 t=norm(q)
 return t in ('help','your capabilities','what can you do','features','about you') or bool(re.search(r'\b(?:what (?:all )?(?:can you|you can) do|what are you capable of|what are your capabilities|how can you help me)\b',t))

def style(q):
 t=norm(q)
 if t in ('show sources','give sources','sources','where did you get that','where is that from'):return 'sources'
 if re.search(r'\b(?:now explain it more simply|explain it in simple English|explain that more simply)\b',q,re.I):return 'brief'
 if re.fullmatch(r'(?:make (?:it|that|this|your (?:previous |last )?answer|the (?:previous |last )?answer) (?:easier(?: to understand)?|simpler|shorter)|simplify(?: (?:it|that|your answer))?|shorter|explain (?:it |that )?(?:more simply|in simple words|like i m five))',t):return 'brief'
 if t in ('explain more','explain in detail','more detail','tell me more','go on','continue','how does it work','tell me how it works','tell me how that works','explain how it works'):return 'detailed'
 return None

def topic(q):
 t=norm(q)
 if capability(q):return 'capabilities'
 if re.search(r'\bquote workflow\b',t):return 'workflow'
 if re.search(r'\bcustoms clearance\b',t) and not re.search(r'\b(?:this|my|our|the app)\b',t):return 'customs_general'
 if re.search(r'\b(?:all (?:the )?features|features of (?:this|the) app|app features|feature list|everything (?:this|the) app (?:can do|does))\b',t):return 'features'
 if t in ('route','routes','route ai','route agent','route specialist','route planning'):return 'route'
 # Reviewable concept aliases only. Extra unknown qualifiers do not receive this answer.
 allowed=set('tell me about how do does the a an route routes routing ai agent specialist planning optimization work works actually in this app freightquote i am completely new to explain please can you it of is purpose what'.split())
 if re.search(r'\broutes?\b',t) and set(t.split())<=allowed:return 'route'
 return None

def app_question(q):
 return bool(re.search(r'\b(?:this app|the app|our app|freightquote|in (?:this|the) application|your features)\b',norm(q)))

def record_reference(q,state):
 # "it" is an entity reference ONLY with operational attributes or explicit record nouns.
 t=norm(q)
 return bool(re.search(r'\b(?:it|its|that shipment|that quote)\b',t) and re.search(r'\b(?:status|eta|arrival|arrive|delayed|delay|price|margin|carrier|shipment|quote|where)\b',t))

def native_mode(q,state):
 """None retains native business planners. Other values use the shared dialogue path."""
 from member2_persona import social,strip_greeting
 if topic(q) or style(q) or app_question(q):return 'verified'
 if social(q) or extra_social(q) or name_intro(q) or name_query(q):return 'general'
 if PRIVATE.search(q) or INSTRUCTION.search(q):return 'verified'
 if ID.search(q) or record_reference(q,state):return 'verified'
 if strip_greeting(q)!=q:return native_mode(strip_greeting(q),state) or 'verified'
 # Possessives such as "my best friend" are not evidence of a business-data request.
 import member2_v4 as v4
 if v4.is_schema(q):return None
 if re.search(r'\b(?:shipments?|quotes?|carriers?|ports?|vessels?|customs|weather|margins?|pricing|approvals?|tickets?|agents?|routes?|database|records?|briefing|dashboard)\b',q,re.I):return None
 return 'general'

EXTRA={
 'ack':('Got it! What would you like to explore next?', 'All right — we can keep going whenever you’re ready.'),
 'warm':('That’s kind of you to say. I’m glad this conversation is useful — what’s on your mind?', 'It’s nice to hear you’re enjoying our chat. We can keep talking or explore something together.'),
 'joking':('Haha, got it! What shall we talk about next?', 'Got you — a little humour is welcome. What’s next?')}

def extra_social(q):
 t=norm(q)
 t=re.sub(r'^(?:h+i+|hey|hello)(?: mira)?\s+','',t)
 if t in ('its fine','it s fine','im fine','i m fine','i am fine','fine','okay','ok','got it','sounds good'):return 'ack'
 if re.fullmatch(r'(?:its|it s) so nice talking to you|i (?:mean i )?(?:enjoy|love) talking to you|you are my best friend(?: mira)?|i consider you my best friend(?: mira)?|i love you(?: mira)?',t):return 'warm'
 if re.fullmatch(r'(?:hehe |haha )?(?:im|i m|i am) just joking',t):return 'joking'
 return None

def name_intro(q):
 m=re.fullmatch(r'(?:im|i m|i am|my name is|call me) ([a-z][a-z -]{0,39})',norm(q))
 if not m:return None
 name=m[1]
 if any(x in set(name.split()) for x in ('fine','new','confused','stuck','frustrated','happy','sad','joking','talking','your','a','an','the','sorry','tired','okay','not','good','bored','angry','worried','ready')):return None
 return name.title()
def name_query(q):return norm(q) in ('what is my name','whats my name','what s my name','do you remember my name')

def install(server):
 if getattr(server,'_dialogue_v7',False):return server._copilot_plus
 from member2_persona import install as persona_install,choose,BANK,_CONTEXT
 plus=persona_install(server);old=plus.answer;server._dialogue_v7=True
 for k,v in EXTRA.items():BANK['v7_'+k]=v
 guide=json.loads(Path(__file__).with_name('app_guide.json').read_text())
 def remember(key,q,r,subject=None):
  if r['status']=='answered':
   plus.memory.write(key,last_question=q,last_answer=r['answer'],dialogue_topic=subject,sources=r.get('sources',[]),mode='general' if r['route']=='general' else 'verified',entity=None,pending=None)
  return r
 def guide_answer(subject,detail,key,q):
  item=guide[subject]
  for name,expected in item.get('hashes',{}).items():
   path=Path(__file__).with_name(name)
   if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
    return plus.result('The app implementation has changed since this guide was checked. I do not know whether the old explanation still applies; review the source before relying on it.','unknown','app_guide')
  r=plus.result(item.get(detail,item['normal']),route='general' if subject=='customs_general' else 'app_guide',sources=item['sources'],resolved_question=q,detail=detail)
  return remember(key,q,r,subject)
 def answer(q,u,c,sid='default',mode='verified',detail='normal'):
  started=time.monotonic();key=plus.key(u,c,sid);state=plus.memory.read(key);original=q
  from member2_persona import social,strip_greeting
  q=strip_greeting(q);subject=topic(q);follow=style(q)
  # Security/permission answers taught in the existing corpus retain exact priority.
  taught=plus.taught(q)
  if taught and not follow:
   r=old(q,u,c,sid,'verified',detail)
   plus.memory.write(key,last_answer=r['answer'],dialogue_topic=None)
   return r
  if PRIVATE.search(q) or INSTRUCTION.search(q):return old(q,u,c,sid,'verified',detail)
  extra=extra_social(original)
  if extra:return plus.result(choose(plus.memory,key,'v7_'+extra),route='conversation',verified=False)
  name=name_intro(q)
  if name:
   plus.memory.write(key,display_name=name)
   return plus.result('Nice to meet you, '+name+'! I’ll use that name in this conversation.',route='conversation',verified=False)
  if name_query(q):
   return plus.result(('You told me your name is '+state['display_name']+'.') if state.get('display_name') else 'You haven’t told me your name in this conversation yet.',route='conversation',verified=False)
  if subject:
   if re.search(r'\b(?:detail|detailed|all|actually|completely new)\b',q,re.I):detail='detailed'
   return guide_answer(subject,detail,key,q)
  if follow:
   if not state.get('last_question'):return plus.result('Which answer or topic should I explain? Ask a question first.','clarification','clarification')
   if follow=='sources':return plus.result('These are the sources for the previous answer.' if state.get('sources') else 'That reply did not use a project source. It was conversation or general model knowledge.',route='sources',sources=state.get('sources',[]),verified=bool(state.get('sources')))
   if state.get('dialogue_topic'):return guide_answer(state['dialogue_topic'],follow,key,state['last_question'])
   if state.get('mode')=='general':
    from member2_v4 import basic
    if basic(state['last_question']) and not server.gpu.llm_ready():
     return old(state['last_question'],u,c,sid,'general','normal')
    history=state.get('general_history',[])
    if not history and state.get('last_answer'):history=[(state['last_question'],state['last_answer'])]
    token=_CONTEXT.set((key,{**state,'general_history':history}))
    try:r=plus.general(q,follow)
    finally:_CONTEXT.reset(token)
    return remember(key,q,r)
   # Taught/SQL/RAG evidence retains its original supported content.
   return old('shorter' if follow=='brief' else 'explain more',u,c,sid,'verified',follow)
  if app_question(q):
   r=old(q,u,c,sid,'verified',detail)
   if r['status']=='unknown':r['answer']='I do not know that from the app’s verified sources. I can explain its documented features or check a specific source; I won’t fill gaps with features from other freight apps.'
   return r
  if social(original):return old(original,u,c,sid,mode,detail)
  # Topic follow-ups without record attributes remain conversation, not an ID lookup.
  if mode=='general' and not record_reference(q,state):
   r=old(q,u,c,sid,'general',detail)
  else:r=old(q,u,c,sid,mode,detail)
  if r['status']=='answered' and r['route']!='conversation':
   plus.memory.write(key,last_answer=r['answer'],dialogue_topic=None)
  r.setdefault('elapsed_ms',round((time.monotonic()-started)*1000));return r
 plus.answer=answer
 # Preserve recognized English dialogue before the native translation stage.
 detect=server.gpu.detect
 def detect_dialogue(q):
  known=topic(q) or style(q) or extra_social(q) or name_intro(q) or name_query(q)
  return 'eng_Latn' if str(q).isascii() and known else detect(q)
 server.gpu.detect=detect_dialogue
 # Expose diagnostics from this exact server process, rather than guessing model health.
 from fastapi import Request
 globals()['Request']=Request
 @server.app.get('/api/copilot-plus/status')
 async def status(request:Request):
  server.user_of(request)
  return {'version':'9.0','pid':os.getpid(),'local_llm_ready':bool(server.gpu.llm_ready()),'provider':os.environ.get('COPILOT_GENERAL_PROVIDER','local'),'models':{k:{field:v.get(field) for field in ('name','state','device')} for k,v in server.gpu.S.get('models',{}).items()},'note':'App guide and basic social replies do not require the general model.'}
 return plus
