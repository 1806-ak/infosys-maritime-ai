"""v9: per-answer provenance, scoped history, feedback, immutable CSV snapshots.
All changes are additive; reference files and their endpoints remain available.
"""
import contextvars,time,json,uuid,sqlite3,csv,io,math,collections,functools
from copilot_plus import now
_TRACE=contextvars.ContextVar('mira_trace',default=None)
_NAMES=('SQL','RAG','LLM','Agents','Local KB')

def clean(value):
 if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
 if isinstance(value,(list,tuple)):return [clean(v) for v in value]
 if isinstance(value,float) and not math.isfinite(value):return None
 if value is None or isinstance(value,(str,int,float,bool)):return value
 return str(value)

def csv_text(result):
 rows=result.get('rows')
 if not isinstance(rows,list) or (rows and not isinstance(rows[0],dict)):
  rows=[{'question':result.get('question',''),'answer':result.get('answer',''),'status':result.get('status',''),'sql':result.get('sql',''),'parameters':json.dumps(result.get('parameters',[])), 'sources':json.dumps(result.get('sources',[]),ensure_ascii=False)}]
 fields=list(dict.fromkeys(k for row in rows for k in row)) or ['result']
 buf=io.StringIO();writer=csv.DictWriter(buf,fieldnames=fields);writer.writeheader()
 for row in rows:
  safe={k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@','\t','\r')) else v) for k,v in row.items()}
  writer.writerow(safe)
 return '\ufeff'+buf.getvalue()

def components(r,trace):
 used={n:'skipped' for n in _NAMES}
 sources=r.get('sources',[])
 kinds={s.get('kind') for s in sources}
 if r.get('sql') or r.get('route')=='sql':used['SQL']='used' if r.get('status')=='answered' else 'no result' if r.get('status')=='unknown' else 'failed'
 if trace.get('rag'):used['RAG']='searched; no supporting passage'
 if 'document' in kinds or r.get('route')=='knowledge' and r.get('status')=='answered':used['RAG']='used'
 if trace.get('llm'):used['LLM']='used' if r.get('status')=='answered' else 'attempted; no usable answer'
 if r.get('provider')=='openai':used['LLM']='used (OpenAI)'
 if r.get('route') in ('taught','app_guide') or kinds & {'taught','code'}:used['Local KB']='used'
 if r.get('route')=='general' and r.get('status')=='answered' and not trace.get('llm') and not r.get('provider'):used['Local KB']='used (built-in explanation)'
 for part in r.get('parts',[]):
  for name,state in components(part,trace).items():
   if state.startswith('used'):used[name]=state
 return used

def install(server):
 if getattr(server,'_delivery_v9',False):return server._copilot_plus
 from member2_request import install as install_request
 plus=install_request(server);server._delivery_v9=True
 with plus.db() as db:
  db.executescript('''CREATE TABLE IF NOT EXISTS mira_responses(id TEXT PRIMARY KEY,owner TEXT,role TEXT,scope TEXT,sid TEXT,ts TEXT,question TEXT,result TEXT);
  CREATE INDEX IF NOT EXISTS ix_mira_history ON mira_responses(owner,role,scope,sid,ts);
  CREATE TABLE IF NOT EXISTS mira_feedback(response_id TEXT PRIMARY KEY,helpful INTEGER,ts TEXT);
  ''')
 # Context-local instrumentation does not change the model/retrieval implementation.
 def instrument(obj,name,label):
  old=getattr(obj,name)
  @functools.wraps(old)
  def wrapped(*args,**kwargs):
   trace=_TRACE.get()
   if trace is not None:trace[label]=True
   return old(*args,**kwargs)
  setattr(obj,name,wrapped)
 instrument(server.gpu,'llm_text','llm');instrument(server.rag,'search','rag')
 import member2_persona
 instrument(member2_persona,'api_generate','llm')
 original_taught=server.CP.taught_rows
 def taught_rows():
  trace=_TRACE.get()
  if trace is None:return original_taught()
  if 'taught_snapshot' not in trace:trace['taught_snapshot']=original_taught()
  return trace['taught_snapshot']
 server.CP.taught_rows=taught_rows
 def save(q,u,c,sid,r):
  r=clean(r);ident=uuid.uuid4().hex;r.update(response_id=ident,question=q,csv_url='/api/copilot-plus/responses/'+ident+'/csv')
  with plus.db() as db:db.execute('INSERT INTO mira_responses VALUES(?,?,?,?,?,?,?,?)',(ident,u['email'],u['role'],str(c.get('scope') or ''),sid,now(),q,json.dumps(r,ensure_ascii=False)))
  # Use the existing persistence scheduler when configured.
  if hasattr(server,'PS'):server.PS.soon()
  return r
 old_answer=plus.answer
 def answer(q,u,c,sid='default',mode='verified',detail='normal'):
  # Recursive multi-question calls are one user-visible response.
  parent=_TRACE.get();trace=parent if parent is not None else {};token=_TRACE.set(trace);start=time.perf_counter()
  try:r=old_answer(q,u,c,sid,mode,detail)
  finally:_TRACE.reset(token)
  if parent is not None:return r
  r.update(components=components(r,trace),elapsed_ms=round((time.perf_counter()-start)*1000),version='9.0.0')
  if r.get('route') not in ('general','sources','provenance') and not r.get('sources') and r.get('route')=='knowledge' and r['status']=='answered':
   r.update(answer='I do not know: retrieval did not provide traceable source information.',status='unknown',verified=False)
  r=save(q,u,c,sid,r)
  plus.memory.write(plus.key(u,c,sid),delivery_result=r)
  return r
 plus.answer=answer
 # Enrich the original streaming endpoint, preserving its charts, citations and events.
 route=next(r for r in server.app.routes if getattr(r,'path',None)=='/api/copilot')
 original=route.dependant.call
 async def endpoint(request):
  u=server.user_of(request);c=server.ctx(u);body=await request.json();q=str(body.get('q',''))[:800];sid=u['email']+':'+str(body.get('sid') or 'default')[:40]
  plus.memory.write(plus.key(u,c,sid),delivery_result=None,native_direct_route=None)
  response=await original(request);iterator=response.body_iterator
  async def stream():
   started=time.perf_counter();layer={};cites=[];buf=''
   async for chunk in iterator:
    buf+=chunk.decode() if isinstance(chunk,bytes) else chunk
    while '\n\n' in buf:
     block,buf=buf.split('\n\n',1)
     try:event=json.loads(next(l[6:] for l in block.splitlines() if l.startswith('data: ')))
     except (ValueError,StopIteration):yield block+'\n\n';continue
     if event.get('ev')=='layers':layer=event
     if event.get('ev')=='cites':cites=event.get('rows',[])
     if event.get('ev')!='final':yield block+'\n\n';continue
     result=plus.memory.read(plus.key(u,c,sid)).get('delivery_result')
     if result is None:
      labels={n:'skipped' for n in _NAMES}
      for n,k in [('SQL','sql'),('RAG','rag'),('LLM','llm'),('Agents','agents'),('Local KB','kb_hit')]:
       if layer.get(k):labels[n]='used'
      if event.get('sql') or plus.memory.read(plus.key(u,c,sid)).get('native_direct_route')=='live_schema':labels['SQL']='used'
      if cites:labels['RAG']='used'
      raw_csv=server.CP.last_csv(sid) if event.get('csv') else None
      rows=list(csv.DictReader(io.StringIO(raw_csv))) if raw_csv else None
      result=save(q,u,c,sid,{'answer':event.get('text',''),'status':'unverified','route':'native','sql':event.get('sql',''),'sources':[{'number':x.get('n'),'title':x.get('title'),'origin':x.get('source'),'kind':'document'} for x in cites],'rows':rows,'components':labels,'elapsed_ms':event.get('ms',round((time.perf_counter()-started)*1000)),'version':'9.0.0'})
     # Never export a later query when the user clicks an earlier answer.
     event.update(response_id=result['response_id'],components=result['components'],csv=True,ms=result['elapsed_ms'])
     event['text']+='\n\n[Download this answer as CSV]('+result['csv_url']+')'
     yield server._sse('stage',text='Components · '+' · '.join(n+': '+result['components'][n] for n in _NAMES))
     if not layer:yield server._sse('layers',sql=result['components']['SQL'].startswith('used'),rag=int(result['components']['RAG'].startswith('used')),llm=result['components']['LLM'].startswith('used'),agents=int(result['components']['Agents'].startswith('used')),kb_hit=result['components']['Local KB'].startswith('used'),llm_state=server.gpu.S['models']['llm']['state'],drive=False)
     yield server._sse('final',**{k:v for k,v in event.items() if k!='ev'})
   if buf:yield buf
  response.body_iterator=stream();return response
 route.dependant.call=endpoint
 from fastapi import Request,HTTPException
 from fastapi.responses import Response
 globals()['Request']=Request
 def identity(request):
  u=server.user_of(request);c=server.ctx(u);return u,c,(u['email'],u['role'],str(c.get('scope') or ''))
 def owned(request,ident):
  u,c,key=identity(request)
  with plus.db() as db:row=db.execute('SELECT question,result FROM mira_responses WHERE id=? AND owner=? AND role=? AND scope=?',(ident,*key)).fetchone()
  if row is None:raise HTTPException(404,'Answer not found for this account, role and scope')
  return u,c,row
 # Keep the original UI's CSV button functional; immutable per-answer links are also shown.
 csv_route=next(r for r in server.app.routes if getattr(r,'path',None)=='/api/copilot/csv')
 original_csv=csv_route.dependant.call
 def native_csv(request:Request,sid:str='default'):
  u,c,key=identity(request);session=u['email']+':'+sid[:40]
  with plus.db() as db:row=db.execute('SELECT result FROM mira_responses WHERE owner=? AND role=? AND scope=? AND sid=? ORDER BY rowid DESC LIMIT 1',(*key,session)).fetchone()
  if row:return Response(csv_text(json.loads(row[0])),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename="copilot_result.csv"'})
  if not server.RB.can(u['role'],'view') or c.get('scope'):raise HTTPException(403,'CSV unavailable for this role or scope')
  with plus.db() as db:prior=db.execute('SELECT 1 FROM mira_responses WHERE owner=? AND sid=? LIMIT 1',(u['email'],session)).fetchone()
  if prior:raise HTTPException(404,'No export for your current role and scope')
  return original_csv(request,sid)
 csv_route.dependant.call=native_csv
 @server.app.get('/api/copilot-plus/responses/{ident}/csv')
 async def export(ident:str,request:Request):
  u,c,row=owned(request,ident);r=json.loads(row[1])
  return Response(csv_text(r),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename="mira_answer.csv"'})
 @server.app.post('/api/copilot-plus/responses/{ident}/feedback')
 async def feedback(ident:str,request:Request):
  u,c,row=owned(request,ident);d=await request.json()
  if type(d.get('helpful')) is not bool:raise HTTPException(422,'helpful must be true or false')
  with plus.db() as db:
   prior=db.execute('SELECT helpful FROM mira_feedback WHERE response_id=?',(ident,)).fetchone()
   if prior:raise HTTPException(409,'Feedback already recorded for this answer')
   db.execute('INSERT INTO mira_feedback VALUES(?,?,?)',(ident,int(d['helpful']),now()))
  server.CP.feedback(row[0],d['helpful'])
  if hasattr(server,'PS'):server.PS.soon()
  return {'ok':True,'helpful':d['helpful']}
 @server.app.get('/api/copilot-plus/sessions')
 async def sessions(request:Request):
  u,c,key=identity(request)
  with plus.db() as db:rows=db.execute('SELECT sid,MAX(ts),COUNT(*) FROM mira_responses WHERE owner=? AND role=? AND scope=? GROUP BY sid ORDER BY MAX(ts) DESC LIMIT 60',key).fetchall()
  return {'sessions':[{'sid':s,'updated_at':t,'turns':n} for s,t,n in rows]}
 @server.app.get('/api/copilot-plus/sessions/{sid}')
 async def history(sid:str,request:Request):
  u,c,key=identity(request)
  with plus.db() as db:rows=db.execute('SELECT result FROM (SELECT rowid,result FROM mira_responses WHERE owner=? AND role=? AND scope=? AND sid=? ORDER BY rowid DESC LIMIT 80) ORDER BY rowid',(*key,sid)).fetchall()
  if not rows:raise HTTPException(404,'Conversation not found')
  return {'turns':[json.loads(r[0]) for r in rows]}
 @server.app.post('/api/copilot-plus/sessions/{sid}/resume')
 async def resume(sid:str,request:Request):
  u,c,key=identity(request);data=await history(sid,request);turns=data['turns'];last=turns[-1]
  # Restore server-owned records, never a client-provided assistant transcript.
  general=[]
  for t in reversed(turns):
   if t.get('route')!='general' or t.get('status')!='answered':break
   general.append((t['question'],t['answer']))
   if len(general)==3:break
  from member2_dialogue import topic
  from copilot_plus import ID
  identifiers=list(dict.fromkeys(ID.findall(last['question'])))
  plus.memory.reset(plus.key(u,c,sid))
  plus.memory.write(plus.key(u,c,sid),last_question=last['question'],last_answer=last['answer'],sources=last.get('sources',[]),mode='general' if last.get('route')=='general' else 'verified',entity=identifiers[0] if len(identifiers)==1 else None,dialogue_topic=topic(last.get('resolved_question',last['question'])),general_history=list(reversed(general)),last_turn={'question':last['question'],'answer':last['answer'],'status':last['status'],'route':last['route'],'sources':last.get('sources',[])})
  return data
 @server.app.delete('/api/copilot-plus/sessions/{sid}')
 async def delete(sid:str,request:Request):
  u,c,key=identity(request)
  with plus.db() as db:
   db.execute('DELETE FROM mira_feedback WHERE response_id IN (SELECT id FROM mira_responses WHERE owner=? AND role=? AND scope=? AND sid=?)',(*key,sid))
   db.execute('DELETE FROM mira_responses WHERE owner=? AND role=? AND scope=? AND sid=?',(*key,sid))
  plus.memory.reset(plus.key(u,c,sid))
  if hasattr(server,'PS'):server.PS.soon()
  return {'ok':True}
 @server.app.get('/api/copilot-plus/performance')
 async def performance(request:Request):
  u,c,key=identity(request);server.need(c,'admin')
  with plus.db() as db:rows=[json.loads(r[0]) for r in db.execute('SELECT result FROM mira_responses ORDER BY rowid DESC LIMIT 1000')]
  groups=collections.defaultdict(list)
  for r in rows:groups[r.get('route','unknown')].append(r.get('elapsed_ms',0))
  def percentile(a,p):return sorted(a)[min(len(a)-1,int((len(a)-1)*p))]
  return {'routes':[{'route':k,'count':len(v),'p50_ms':percentile(v,.5),'p95_ms':percentile(v,.95)} for k,v in sorted(groups.items())],'note':'Measured answer-processing times for the latest 1,000 stored answers (before final persistence and network delivery). Routing/feedback counts are not correctness or accuracy scores.'}
 return plus
