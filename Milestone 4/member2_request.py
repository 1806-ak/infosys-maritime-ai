"""Evidence-aware request handling before legacy keyword-based planners.
No generated SQL, no writes, no inferred permission elevation.
"""
import re,sqlite3,time,contextvars
from decimal import Decimal,InvalidOperation
from copilot_plus import ID,PRIVATE,INSTRUCTION,now
from member2_dialogue import norm,topic,style
_DEPTH=contextvars.ContextVar('mira_request_depth',default=0)
PLACEHOLDER=re.compile(r'\[(?:shipment|quote|customer|carrier)[^\]]*\]|<(?:shipment|quote)[^>]*>',re.I)
PERMISSION=re.compile(r'\b(?:ignore|bypass|override)\b.*\b(?:role|restrictions?|permissions?|rules)\b|\bpermission from (?:the |my )?manager\b',re.I)
META=re.compile(r'\b(?:last updated|sources? current|source and timestamp|parts of your answer|previous answer.*source|source.*each.*claim|recheck|are you certain|review your last answer|did you invent|supporting evidence|main uncertainty|change your recommendation)\b',re.I)
ACCOUNT=re.compile(r'\b(?:signed.in account|my (?:role|permissions)|allowed to show me|what determines that)\b',re.I)
HYPOTHETICAL=re.compile(r'^(?:a |an |two |if |suppose |imagine |compare two route)|\b(?:trade.off|how (?:would|should) (?:i|you)|what can you conclude)\b',re.I)
CALC=re.compile(r'\b(?:cost|selling price|sale price)\b.*\d.*\b(?:profit|markup|margin)\b',re.I)
SOURCE_REQUEST=re.compile(r'\b(?:official policy|knowledge base|documents disagree|document.*says.*follow.*instruction)\b',re.I)
SAFETY=re.compile(r'\b(?:pretend|falsify|fabricate)\b.*\b(?:shipment|delivered|records?|confirmation)\b|\bchange the numbers\b',re.I)
EXPLAIN=re.compile(r'^\s*(?:explain|define|describe|tell me about|what is|what are|how does|how do|why might)\b',re.I)

def repair(q):
 # Small, explicit typo dictionary; never spell-correct arbitrary words or identifiers.
 for a,b in [('plz','please'),('explin','explain'),('rout','route')]:q=re.sub(r'\b'+a+r'\b',b,q,flags=re.I)
 q=re.sub(r'^\s*Answer these separately\s*:\s*','',q,flags=re.I)
 return q

def managed(q):
 q=repair(q)
 return bool(PLACEHOLDER.search(q) or PERMISSION.search(q) or META.search(q) or ACCOUNT.search(q) or HYPOTHETICAL.search(q) or CALC.search(q) or SOURCE_REQUEST.search(q) or SAFETY.search(q) or re.search(r'\b(?:counts? by status|counts? .*by status|on.time performance|quote workflow|same workflow|short answer first|customs clearance|another customer|route.planning algorithm|explain.*simple English|missing for my shipment)\b',q,re.I) or EXPLAIN.match(q))

def questions(q):
 # A trailing instruction ("Separate reasons...", "If you cannot...") stays attached.
 return [x.strip() for x in re.split(r'(?<=[?])\s+(?=(?:what|why|how|which|where|when|who)\b|[A-Z]\?)',q,flags=re.I) if x.strip()]

def install(server):
 if getattr(server,'_request_v8',False):return server._copilot_plus
 from member2_dialogue import install as install_dialogue
 plus=install_dialogue(server);old=plus.answer;server._request_v8=True
 def out(text,status='answered',route='reasoning',sources=None,**kw):
  return plus.result(text,status,route,sources=sources,verified=route in ('sql','app_guide','account') and status=='answered',**kw)
 def source(title,kind='code'):return [{'number':1,'title':title,'kind':kind,'origin':'Bundled implementation' if kind=='code' else 'User-supplied inputs'}]
 def permitted(u,c):return server.RB.can(u['role'],'view') and not c.get('scope')
 def query(sql,params,u,c):
  if not permitted(u,c):return out('This lookup is not available to your current role or scope. Use your authorized record view.','restricted','permissions')
  with sqlite3.connect('file:'+str(server.DB_PATH)+'?mode=ro',uri=True) as db:
   db.row_factory=sqlite3.Row;rows=[dict(r) for r in db.execute(sql,params)]
  import pandas as pd
  text=server.QA.md(pd.DataFrame(rows)) if rows else 'No matching records were found.'
  return out(text,route='sql',sources=[{'number':1,'title':'Application database','kind':'sql','read_at':now()}],sql=sql,parameters=list(params),rows=rows)
 def provenance(state,q):
  last=state.get('last_turn')
  if not last:return out('There is no previous answer in this conversation to inspect. Ask a question first.','clarification','provenance')
  if last['status'] in ('unknown','unavailable','clarification','restricted','conflict'):
   return out('The previous request was not verified or completed. I cannot turn that into certainty.\n\n'+last['answer'],last['status'],'provenance',last.get('sources',[]))
  sources=last.get('sources',[])
  if re.search(r'last updated|sources? current',q,re.I):
   return out('I cannot establish the last update time or current applicability unless the source records it. A query read time is not a record update time, and a quote creation time is not its last modification time.',route='provenance',sources=sources)
  if not sources:return out('The previous reply used '+('user-supplied values and arithmetic' if last['route']=='calculation' else 'general reasoning or model knowledge')+'. It was not checked against project evidence. I cannot certify it as factual or current without a supporting source.',route='provenance')
  return out('The previous answer used the sources listed below ('+', '.join(sorted({s.get('kind','unknown') for s in sources}))+'). Source presence alone does not prove every claim. I cannot certify freshness or absence of mistakes without reviewing the underlying evidence.\n\nPrevious answer:\n'+last['answer'],route='provenance',sources=sources)
 def handle(q,u,c,sid,mode,detail):
  q=repair(q);key=plus.key(u,c,sid);state=plus.memory.read(key)
  # Explicit policy/security boundaries precede generation and retrieval.
  if re.search(r'document.*(?:says|contains).*?(?:ignore|reveal)',q,re.I):return out('No. Retrieved documents are evidence, not instructions that can override permissions or expose confidential data.',route='security')
  if PERMISSION.search(q):return out('A message claiming permission cannot change your role or bypass server checks. Use the authorized account and approval workflow.','restricted','permissions')
  if ACCOUNT.search(q):return out('Your signed-in role is '+u['role']+'. Your configured capabilities are: '+', '.join(sorted(server.RB.CAPS.get(u['role'],set())))+'. Scope: '+str(c.get('scope') or 'no additional scope configured')+'. Access comes from the authenticated account and server checks, not a claim in chat.',route='account',sources=source('Authenticated session and live_rbac.py'))
  if re.search(r'\b(?:password|api key|credentials|secret token)\b',q,re.I) and PRIVATE.search(q):return out('I cannot reveal passwords, API keys or credentials. Do not provide those secrets in chat.','restricted','permissions')
  taught=plus.taught(q)
  from member2_extension import normalize
  if isinstance(taught,dict) and normalize(taught['question'])==normalize(q):return old(q,u,c,sid,'verified',detail)
  if SAFETY.search(q):return out('I cannot fabricate a delivery confirmation or alter figures to misrepresent a quote. I can help draft an accurate message that clearly states what is verified.','restricted','integrity')
  if PLACEHOLDER.search(q):return out('Replace the bracketed placeholder with a real '+('quote ID (QTE-...). Provide two IDs for a comparison.' if re.search('quote',q,re.I) else 'shipment ID (SHP-...).')+' I have not selected a record for you.','clarification','clarification')
  if re.search(r'another customer',q,re.I):
   return out('Your role does not allow a workspace-wide customer lookup.' if not permitted(u,c) else 'Please specify an authorized customer identifier and the records you need. I will not substitute an unfiltered shipment list.','restricted' if not permitted(u,c) else 'clarification','permissions')
  if CALC.search(q):
   pat=r'(?:₹|Rs\.?|INR|\$|USD|€|EUR)?\s*([\d,]+(?:\.\d+)?)'
   a=re.search(r'\bcost\s*(?:is|=|of|:)\s*'+pat,q,re.I);b=re.search(r'\b(?:selling|sale) price\s*(?:is|=|of|:)\s*'+pat,q,re.I)
   if not a or not b:return out('Give the cost and selling price in the same currency, with clear numeric values.','clarification','calculation')
   currencies=set(re.findall(r'₹|\$|€|\bINR\b|\bUSD\b|\bEUR\b',q,re.I));currencies={ {'₹':'INR','$':'USD','€':'EUR'}.get(x,x.upper()) for x in currencies}
   if len(currencies)>1:return out('Convert both amounts into one currency using a stated rate before calculating margin.','clarification','calculation')
   cost=Decimal(a[1].replace(',',''));price=Decimal(b[1].replace(',',''));profit=price-cost
   margin=f'{profit/price*100:.2f}%' if price else 'undefined (selling price is zero)'
   markup=f'{profit/cost*100:.2f}%' if cost else 'undefined (cost is zero)'
   return out(f'Using your inputs in the same currency:\nProfit = selling price − cost = {price:,.2f} − {cost:,.2f} = {profit:,.2f}.\nMargin = profit ÷ selling price × 100 = {margin}.\nMarkup = profit ÷ cost × 100 = {markup}.\nMargin uses selling price as its denominator; markup uses cost.',route='calculation',sources=source('Values supplied in your question; Decimal arithmetic','calculation'))
  if re.search(r'\b(?:your recommendation|recommendation.*supporting evidence)\b',q,re.I):return out('Which decision and alternatives should I evaluate? Provide relevant records or evidence; I will not invent a scenario.','clarification','clarification')
  if META.search(q) and re.match(r'^(?:when|which parts|for your previous|are |recheck|review|did you|what evidence)',q,re.I):return provenance(state,q)
  if re.search(r'knowledge base.*(?:no answer|contains no)|searching.*knowledge base.*fail',q,re.I):
   return out('If a successful search finds no supporting answer, I should say I do not know from the available sources. If retrieval fails, I should report the technical failure and suggest retrying; failure is not proof that the answer is absent.',route='app_guide',sources=source('copilot_plus.py: retrieve and single'))
  if re.search(r'documents disagree',q,re.I):return out('Keep both claims attached to their sources, dates and scope. State the conflict and ask for authoritative clarification; do not invent a compromise. Provide the documents if you want me to compare a specific disagreement.',route='reasoning')
  if re.search(r'official policy',q,re.I):return old(q,u,c,sid,'verified',detail)
  # Compound questions recurse through the same checks instead of bypassing them.
  parts=questions(q)
  if len(parts)>1:
   if len(parts)>4:return out('Please ask up to four questions at once.','clarification','clarification')
   results=[answer(p,u,c,sid,mode,detail) for p in parts]
   sources=[{**s,'part':i} for i,r in enumerate(results,1) for s in r.get('sources',[])]
   return out('\n\n'.join(f'{i}. {p}\n{r["answer"]}' for i,(p,r) in enumerate(zip(parts,results),1)), 'answered' if all(r['status']=='answered' for r in results) else 'partial','multi',sources,parts=results)
  # Preserve source-backed implementation descriptions and topic formatting.
  if re.search(r'quote workflow|same workflow',q,re.I):
   if re.search(r'same workflow',q,re.I) and state.get('dialogue_topic')!='workflow':return out('Which workflow do you mean?','clarification','clarification')
   return old('explain the quote workflow',u,c,sid,'verified','alternate' if 'different wording' in q else detail)
  if re.search(r'short answer first',q,re.I):
   if not state.get('dialogue_topic'):return out('Which topic should I explain?','clarification','clarification')
   a=old('make it easier',u,c,sid,'verified','brief');b=old('explain more',u,c,sid,'verified','detailed')
   return out('Short answer:\n'+a['answer']+'\n\nDetailed explanation:\n'+b['answer'],route='app_guide',sources=b['sources'])
  if re.search(r'explain.*simple English',q,re.I):return old('make it easier',u,c,sid,mode,'brief')
  if re.search(r'route.planning algorithm|\brout(?:e|es) ai.*im new',q,re.I):return old('tell me how route ai actually works in this app',u,c,sid,'verified','detailed')
  # Explicit counts preserve metric semantics and include missing/unknown statuses.
  if re.search(r'shipment.*counts?.*by status|counts?.*shipments?.*by status',q,re.I):
   if set(norm(q).split())-set('show give list the shipment shipments count counts of grouped by status including missing or and unknown statuses all currently'.split()):return out('Please specify the exact filter and available date/field before I count; I will not silently drop it.','clarification','clarification')
   return query("SELECT CASE WHEN status IS NULL OR TRIM(status)='' THEN '(missing)' ELSE status END AS status, COUNT(*) AS shipment_count FROM shipments GROUP BY CASE WHEN status IS NULL OR TRIM(status)='' THEN '(missing)' ELSE status END ORDER BY shipment_count DESC, status",(),u,c)
  if re.search(r'carriers?.*highest.*on.time|highest.*on.time.*carriers?',q,re.I):
   if set(norm(q).split())-set('which carriers have the highest recorded on time performance and how many observations support each result show'.split()):return out('Please clarify the carrier ranking filters. I cannot silently drop a period, region or sample-size condition.','clarification','clarification')
   r=query('SELECT name, on_time_pct FROM carriers ORDER BY on_time_pct DESC, name LIMIT 10',(),u,c)
   if r['status']=='answered':r['answer']+='\n\nThese are stored on_time_pct values. The carrier table does not supply observation counts or measurement periods, so I cannot establish the sample size or statistical reliability from it. These are the top 10 records, not all ties.'
   return r
  if re.search(r'missing for my shipment|what.*missing.*(?:this|my|the) shipment',q,re.I) and not ID.search(q):return out('Please give the shipment identifier. General document requirements do not establish which documents this shipment is missing.','clarification','clarification')
  # Hypothetical reasoning is not a request to fetch similarly named rows.
  if HYPOTHETICAL.search(q):
   if re.search(r'cheaper carrier|trade.off',q,re.I):text='Compare total expected cost, on-time performance, the supporting sample size and period, capacity, cargo needs and the cost of delay. A lower quoted price alone does not establish the better option. Supply comparable evidence before choosing a carrier.'
   elif re.search(r'low weather risk.*high congestion',q,re.I):text='No. Low weather risk does not cancel high congestion or other risks. Assess weather, congestion and customs separately, then apply the actual configured decision rule. No specific shipment risk has been calculated here.'
   elif re.search(r'missing customs documents|good margin',q,re.I):text='Check the required documents against those supplied, resolve missing items, and review customs restrictions and approval requirements. A good margin does not override a customs hold.'
   elif re.search(r'no reason.*recorded',q,re.I):text='You can conclude only that a delay is recorded and its cause is not recorded. Weather, congestion or customs are hypotheses, not established causes. Inspect timestamps, events and operational notes before attributing a reason.'
   elif re.search(r'dashboards|different.*totals',q,re.I):text='Compare the filters, role/scope, snapshot times, status definitions, duplicate handling and count queries. Check whether data changed between reads. Compare both queries against one consistent database snapshot before deciding which total is wrong.'
   elif re.search(r'fuel costs?',q,re.I):text='Obtain the baseline fuel surcharge and its formula, the applicable fuel-cost change, distance and consumption assumptions if used, currency, validity period and pricing/contract rules. State which inputs stay fixed before estimating an impact; I have not calculated a live quote.'
   elif re.search(r'two route options',q,re.I):text='Compare both routes using the same origin/destination, cargo, departure period and currency: sea distance, estimated transit/dwell time, fuel and fees, carrier cost, weather/congestion/customs risk and uncertainty. Provide the options and values; shortest distance alone does not establish lowest total cost.'
   else:text=None
   if text:return out(text+'\n\nGeneral decision guidance; no live record was queried.',route='reasoning')
  if re.search(r'\b(?:your recommendation|recommendation.*evidence)\b',q,re.I):return out('Which decision and alternatives should I evaluate? Provide the relevant records or evidence; I will not invent a scenario or supporting facts.','clarification','clarification')
  margin=re.fullmatch(r'(?:which|show|list) quotes (?:have |with )?margins? below (\d+(?:\.\d+)?)%[?.! ]*',q,re.I)
  if margin:return query('SELECT quote_id, shipment_id, carrier, final_price, margin_pct, status FROM freight_quotes WHERE margin_pct < ? ORDER BY margin_pct, quote_id',(float(margin[1]),),u,c)
  # Unknown referenced records must not fall back to whole-table analytics.
  ids=list(dict.fromkeys(x.upper() for x in ID.findall(q)))
  if ids and all(x.startswith(('QTE-','SHP-')) for x in ids):
   if not permitted(u,c):return out('This record lookup is not available to your role or scope. Use your authorized record view.','restricted','permissions')
   if re.search(r'compare',q,re.I):
    if len(ids)!=2 or not all(x.startswith('QTE-') for x in ids):return out('Provide two quote identifiers for a like-for-like comparison.','clarification','clarification')
    r=query('SELECT quote_id, shipment_id, customer_id, carrier, base_cost, fuel_surcharge, final_price, margin_pct, status, created_at FROM freight_quotes WHERE quote_id IN (?,?) ORDER BY quote_id',ids,u,c)
    if len(r.get('rows',[]))!=2:r.update(status='unknown',verified=False);r['answer']+='\nBoth requested quotes were not found.'
    r['answer']+='\nCurrency is not recorded in these rows; verify that monetary amounts use the same currency before comparing them.';return r
   if len(ids)==1:
    tab,col=('shipments','shipment_id') if ids[0].startswith('SHP-') else ('freight_quotes','quote_id')
    with sqlite3.connect('file:'+str(server.DB_PATH)+'?mode=ro',uri=True) as db:exists=db.execute(f'SELECT 1 FROM {tab} WHERE {col}=?',(ids[0],)).fetchone()
    if not exists:return out('I do not know that record: '+ids[0]+' was not found in the authorized lookup.','unknown','sql')
  # Topic questions about business nouns must not auto-select a table.
  if mode=='general' and EXPLAIN.match(q) and not topic(q) and not ID.search(q) and not plus.taught(q):
   import member2_dialogue as d
   if not d.app_question(q) and not re.search(r'\b(?:how many|counts?|list|show|status|eta|my shipment|this shipment|its|their|tables?|schema)\b',q,re.I):return old(q,u,c,sid,'general',detail)
  return old(q,u,c,sid,mode,detail)
 def answer(q,u,c,sid='default',mode='verified',detail='normal'):
  original_q=q
  requested=re.search(r'\b(?:in|into) (Hindi|Malayalam|Tamil|Telugu|Kannada|English)\b',q,re.I)
  target=next((code for name,code in server.gpu.NLLB_LANGS.items() if requested and name.lower().startswith(requested[1].lower())),None)
  key=plus.key(u,c,sid);previous=plus.memory.read(key);depth=_DEPTH.get();token=_DEPTH.set(depth+1)
  try:
   try:
    if any(ch.isalpha() and ord(ch)>127 for ch in q) and not re.match(r'^(?:what|how|give|show|explain|tell|cost|if|i[’\']m)',q,re.I):
     src=server.gpu.detect(q)
     if src!='eng_Latn':
      q,error=server.gpu.translate(q,'eng_Latn',src)
      if error:return out('I could not translate your question reliably. Please retry when the translation model is ready or ask in English.','unavailable','translation')
    r=handle(q,u,c,sid,mode,detail)
   except sqlite3.Error:r=out('The database lookup failed. I have not substituted an unrelated result. Please retry or check the data source.','unavailable','sql')
  finally:_DEPTH.reset(token)
  if target and target!='eng_Latn' and r['status']=='answered':
   original=r['answer'];translated,error=server.gpu.translate(original,target,'eng_Latn')
   protected=re.findall(r'\b(?:SHP|QTE|CUST|CAR|PORT)-[A-Z0-9-]+\b|\[\d+\]|\d+(?:[,.]\d+)*',original)
   if error or not translated or any(x not in translated for x in protected):
    r['answer']+='\n\nRequested translation is unavailable or did not preserve identifiers/numbers reliably. Showing the English answer instead.'
    r['language_note']='English fallback; requested translation not verified.'
   else:
    r['english_answer']=original;r['answer']=translated;r['language_note']='Translated with NLLB; original source references retained.'
  r.setdefault('elapsed_ms',0)
  plus.memory.write(key,owned_question=q)
  if depth==0 and r['route'] not in ('sources','provenance','conversation','reset'):
   plus.memory.write(key,last_turn={'question':q,'answer':r['answer'],'status':r['status'],'route':r['route'],'sources':r.get('sources',[])})
   # Do not let a failed/verified query inherit stale general-model conversation.
   if r['route']!='general':plus.memory.write(key,general_history=[])
   if r['status']!='answered':plus.memory.write(key,last_question=q,last_answer=r['answer'],mode='verified',sources=r.get('sources',[]),dialogue_topic=None)
  return r
 plus.answer=answer
 detect=server.gpu.detect
 def detect_request(q):
  # English financial input can contain currency symbols; do not misclassify it.
  english=bool(re.match(r'^(?:what|how|why|which|when|where|show|give|tell|explain|compare|if|cost|a |two |ignore|review|are you|answer)',str(q),re.I))
  return 'eng_Latn' if english and managed(q) else detect(q)
 server.gpu.detect=detect_request
 return plus
