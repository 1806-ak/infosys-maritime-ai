"""Add conversational capabilities to the existing Copilot without editing its UI.
The original planner/SQL path remains available; explicit Verified: uses strict Plus.
"""
import contextvars,re
from copilot_plus import install as install_plus
_CONTEXT=contextvars.ContextVar('member2_authenticated_context',default=None)

class Uncached(dict):
    """Legacy cache lacks conversation identity; don't replay replies across contexts."""
    def get(self,*args,**kw):return None
    def __setitem__(self,*args,**kw):pass

def install(server):
    if getattr(server,'_member2_v5',False):return
    plus=install_plus(server);old=server.CP.prepare
    server._member2_v5=True
    import member2_v4 as v4
    def prepare(kind,raw,sid,dom,dec_fn,examples,scope=None,mask=False):
        context=_CONTEXT.get()
        if kind!='Freight' or context is None:return old(kind,raw,sid,dom,dec_fn,examples,scope,mask)
        u,c=context;q=str(raw).strip();mode='verified';detail='normal'
        explicit=re.match(r'^(verified|general)\s*:\s*',q,re.I)
        if explicit:mode=explicit[1].lower();q=q[explicit.end():]
        from member2_persona import social, strip_greeting
        conversational=bool(social(q) or strip_greeting(q)!=q)
        if not explicit and v4.kind(strip_greeting(q))=='general':mode='general'
        state=plus.memory.read(plus.key(u,c,sid))
        from member2_dialogue import native_mode
        dialogue_mode=native_mode(q,state)
        from member2_request import managed as request_managed
        if request_managed(q) and dialogue_mode!='general':dialogue_mode='verified'
        if dialogue_mode is None and (not server.RB.can(u['role'],'view') or c.get('scope')):dialogue_mode='verified'
        if not explicit and dialogue_mode is not None:mode=dialogue_mode
        follow=bool(re.fullmatch(r'(?:explain more|explain in detail|more detail|shorter|make it simpler|show sources|give sources|sources)[?.! ]*',q,re.I))
        compound=len(__import__('copilot_plus').split_questions(q))>1
        managed=bool(dialogue_mode is not None or conversational or mode=='general' or explicit or plus.taught(q) or follow or compound or state.get('pending') or re.search(r'^(?:reset context|clear context|start fresh|forget this conversation)\W*$',q,re.I) or re.search(r'\b(?:my|this|that|the) (?:shipment|quote)\b',q,re.I) or re.match(r'^(?:and |what about |how about )',q,re.I))
        # Standard native interface retains v4 general/schema/capability/planner routes.
        if not managed:
            result=old(kind,raw,sid,dom,dec_fn,examples,scope,mask)
            direct,res=result[0],result[2]
            if direct:plus.memory.write(plus.key(u,c,sid),native_direct_route=direct.get('route'))
            if direct and direct.get('route') in ('general_local','general'):
                plus.memory.write(plus.key(u,c,sid),last_question=q,mode='general',pending=None,entity=None,sources=[{'title':'Local model / built-in general knowledge','kind':'general','origin':'Not verified against project data'}])
            elif res and res.get('sql'):
                ids=server.CP.ID_RE.findall(q)
                plus.memory.write(plus.key(u,c,sid),last_question=q,mode='verified',pending=None,entity=ids[-1] if len(set(ids))==1 else None,sources=[{'title':'Application database','kind':'sql'}])
            return result
        if re.match(r'^(?:clear context|start fresh)\W*$',q,re.I):q='reset context'
        result=plus.answer(q,u,c,sid,mode,detail)
        text=result['answer']
        if result['sources']:
            text+='\n\n**Sources:**\n'+'\n'.join('- '+('Part '+str(x['part'])+' · ' if x.get('part') else '')+('['+str(x['number'])+'] ' if x.get('number') else '')+str(x.get('title','Source'))+' — '+str(x.get('origin',x.get('kind',''))) for x in result['sources'])
        route='unanswered' if result['status'] in ('unknown','unavailable','conflict') else ('taught' if result['route']=='taught' else 'copilot_plus')
        return {'text':text,'sql':result.get('sql',''),'route':route},result.get('resolved_question',q),None,[],[]
    server.CP.prepare=prepare
    server._RC=Uncached()
    # Propagate authenticated context into Starlette's streaming worker thread.
    route=next(r for r in server.app.routes if getattr(r,'path',None)=='/api/copilot')
    original=route.dependant.call
    async def endpoint(request):
        u=server.user_of(request);context=(u,server.ctx(u));token=_CONTEXT.set(context)
        body=await request.json();question=str(body.get('q',''))[:800];session=u['email']+':'+str(body.get('sid') or 'default')[:40]
        try:response=await original(request)
        finally:_CONTEXT.reset(token)
        iterator=response.body_iterator
        async def stream():
            token=_CONTEXT.set(context)
            try:
                async for part in iterator:
                    try:
                        import json
                        for line in (part.decode() if isinstance(part,bytes) else part).splitlines():
                            if not line.startswith('data: '):continue
                            event=json.loads(line[6:])
                            if event.get('ev')=='final':
                                key=plus.key(u,context[1],session);st=plus.memory.read(key)
                                if st.get('owned_question')!=question:
                                    src=[{'title':'Application database','kind':'sql','origin':'Native query shown with answer'}] if event.get('sql') else []
                                    plus.memory.write(key,last_turn={'question':question,'answer':event.get('text',''),'status':'answered' if src else 'unverified','route':'sql' if src else 'native','sources':src})
                    except (ValueError,TypeError,UnicodeError):pass
                    yield part
            finally:_CONTEXT.reset(token)
        response.body_iterator=stream();return response
    route.dependant.call=endpoint
    return plus
