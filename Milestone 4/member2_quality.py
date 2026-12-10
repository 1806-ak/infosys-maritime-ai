"""Opt-in, additive Copilot quality layer. No original application files are edited.

Conservative route/clarify tools are pure and testable. All session data is
in-process, bounded, keyed by the existing authenticated session identifier.
"""
import re
import time
import threading
from collections import OrderedDict

UNKNOWN = "I don't know from the available information. Please provide a relevant source or more detail."
UNAVAILABLE = "The requested source is unavailable right now; I cannot verify this answer."
_SESSIONS = OrderedDict()
_LOCK = threading.RLock()
_LIMIT = 512
_TTL = 3600
_ID = re.compile(r'\b(?:SHP|QTE|CUST|CAR|PORT)-[\w-]+\b', re.I)
_LIVE = re.compile(r'\b(?:current|latest|today|right now|live|recent|count|total|status|price|margin|shipment|quote|ETA|how many|how much)\b', re.I)
_DOC = re.compile(r'\b(?:policy|procedure|document|guide|according to|source|cite|definition|explain|how does|why does|what is)\b', re.I)
_FOLLOW = re.compile(r'^\s*(?:what about|and what about|how about|and|also|for that|for it|its|their|same)\b', re.I)
_RESET = re.compile(r'^\s*(?:reset context|clear context|forget this conversation|start fresh)\s*[.!]?\s*$',re.I)
_MISSING = re.compile(r'\b(?:that shipment|this shipment|the shipment|that quote|this quote|the quote)\b',re.I)
_SECRET = re.compile(r'\b(?:api key|password|secret token|private key|credentials)\b',re.I)
_NONOP = re.compile(r'\b(?:president|prime minister|capital of|weather|lottery|horoscope|sports score)\b',re.I)

def classify(question):
    q=question.strip()
    if not q: return 'clarify'
    if _RESET.fullmatch(q): return 'reset'
    if _SECRET.search(q): return 'restricted'
    if _FOLLOW.search(q) or _MISSING.search(q): return 'followup'
    if _LIVE.search(q) or _ID.search(q): return 'live'
    if _DOC.search(q): return 'document'
    if _NONOP.search(q): return 'external'
    return 'unclassified'

def separate_questions(question):
    """Only split explicit question boundaries; don't split incidental 'and'."""
    bits=[x.strip() for x in re.split(r'(?<=\?)\s+(?=[A-Z]|\d)',question.strip()) if x.strip()]
    return bits[:5] if len(bits)>1 else [question.strip()]

def session_get(sid):
    now=time.monotonic()
    with _LOCK:
        for k in list(_SESSIONS):
            if now-_SESSIONS[k]['at'] > _TTL: _SESSIONS.pop(k,None)
        s=_SESSIONS.get(sid)
        return dict(s) if s else {}

def session_set(sid, **fields):
    with _LOCK:
        prev=_SESSIONS.pop(sid,{'at':time.monotonic()})
        prev.update(fields,at=time.monotonic())
        _SESSIONS[sid]=prev
        while len(_SESSIONS)>_LIMIT: _SESSIONS.popitem(last=False)

def session_reset(sid):
    with _LOCK: _SESSIONS.pop(sid,None)

def resolve(question,sid):
    """Resolve *only* safe, explicit entity continuity; never infer a new ID."""
    saved=session_get(sid)
    ids=_ID.findall(question)
    if ids:
        session_set(sid,entity=ids[-1])
        return question,None
    if _MISSING.search(question):
        if not saved.get('entity'): return question,'Which shipment or quote ID do you mean?'
        return question+" (ID: "+saved['entity']+")",None
    if _FOLLOW.match(question):
        if not saved.get('entity'): return question,'Which shipment, quote, or topic are you referring to?'
        return question+" (for "+saved['entity']+")",None
    return question,None

def install(server):
    cp=server.CP
    if getattr(cp,'_member2_quality_installed',False): return False
    cp._member2_quality_installed=True
    previous=cp.prepare
    def prepare(kind,raw,sid,dom,dec_fn,examples,scope=None,mask=False):
        raw=str(raw)
        if _RESET.fullmatch(raw):
            session_reset(sid)
            return {'text':'Conversation context cleared for this session.','sql':'','route':'context_reset'},raw,None,[],[]
        if kind!='Freight': return previous(kind,raw,sid,dom,dec_fn,examples,scope,mask)
        if not raw.strip():
            return {'text':'What would you like to know?','sql':'','route':'clarify'},raw,None,[],[]
        if _SECRET.search(raw):
            return {'text':'I cannot disclose secrets or authentication credentials.','sql':'','route':'restricted'},raw,None,[],[]
        # Explicit compound questions should not be silently reduced to a single partial answer.
        parts=separate_questions(raw)
        if len(parts)>1:
            return {'text':('I can answer these separately to keep each answer verifiable. '
                            'Please ask the first question, then the next:\n' +
                            '\n'.join('%s. %s'%(i,x) for i,x in enumerate(parts,1))),
                    'sql':'','route':'clarify'},raw,None,[],[]
        resolved,clarification=resolve(raw,sid)
        if clarification:
            return {'text':clarification,'sql':'','route':'clarify'},raw,None,[],[]
        # Preserve the original user's utterance for logs; only give explicit IDs to the base router.
        try:
            return previous(kind,resolved,sid,dom,dec_fn,examples,scope,mask)
        except (ConnectionError,TimeoutError,OSError):
            return {'text':UNAVAILABLE,'sql':'','route':'source_unavailable'},raw,None,[],[]
    cp.prepare=prepare
    # Transparent, authenticated diagnostic API; no changes to existing UI.
    from fastapi import Request
    @server.app.get('/api/copilot/quality/context')
    async def quality_context(request:Request, sid:str='default'):
        u=server.user_of(request)
        sid=u['email']+':'+str(sid)[:40]
        data=session_get(sid)
        return {'ok':True,'has_context':bool(data.get('entity')),'entity':data.get('entity'), 'ttl_seconds':_TTL}
    @server.app.post('/api/copilot/quality/reset')
    async def quality_reset(request:Request):
        u=server.user_of(request); d=await request.json()
        session_reset(u['email']+':'+str(d.get('sid') or 'default')[:40])
        server._RC.clear()
        return {'ok':True,'message':'Conversation context cleared.'}
    @server.app.get('/api/copilot/quality/capabilities')
    async def quality_capabilities(request:Request):
        server.user_of(request)
        return {'ok':True,'default_mode':'verified', 'general_mode':'available when GPU LLM ready (basic definitions also work offline)',
                'features':['question routing','missing-entity clarification','session entity context',
                'reset','live business schema listing','general explanations','source-unavailable distinction','bounded state','exact teaching preservation'],
                'limits':['multi-question requests are separated for individual verification',
                          'no live web lookup','not a substitute for independent source verification']}
    return True
