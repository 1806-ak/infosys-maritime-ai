"""Additive wiring: original FastAPI + original Mira extension + original team simulators.
The original contributor Python files are NOT edited.
"""
import os, threading, time
import gpu

def _cpu_llm_loader():
    """Best-effort CPU fallback only when no CUDA is present. No external knowledge retrieval."""
    m=gpu.S['models']['llm']
    start=time.time()
    try:
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM
        name=os.environ.get('CPU_LLM_MODEL','Qwen/Qwen2.5-0.5B-Instruct')
        m.update(name=name,state='downloading',device='cpu',err=None)
        tokenizer=AutoTokenizer.from_pretrained(name,token=os.environ.get('HF_TOKEN') or None)
        m.update(state='loading')
        model=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float32,low_cpu_mem_usage=True,token=os.environ.get('HF_TOKEN') or None).to('cpu').eval()
        gpu._M['llm']=model;gpu._M['tok']=tokenizer
        m.update(state='ready',device='cpu',sec=round(time.time()-start,1),err=None)
    except Exception as exc:
        m.update(state='failed',device='cpu',err=f'CPU fallback: {exc}'[:300])

_native_loader=gpu._load_llm
def _adaptive_loader():
    gpu._probe()
    if gpu.S['cuda']:
        return _native_loader()
    if os.environ.get('ENABLE_CPU_LLM','1')=='1':
        return _cpu_llm_loader()
    return _native_loader()
gpu._load_llm=_adaptive_loader

# The professor's original quotation, authorization, RAG and role APIs remain intact.
import sim_fq
import sim_fq_v2
sim_fq.RUN.update(sim_fq_v2.RUN_V2)
from member2_copilot_server import app

# Standalone public landing page from the user's Milestone 2 design.
# Login/create-account buttons lead to the ORIGINAL Milestone 3 authenticated SPA.
from fastapi.responses import HTMLResponse
from pathlib import Path
@app.get('/welcome',include_in_schema=False)
def m2_landing():
    fragment=Path(__file__).with_name('static').joinpath('landing_exact.html').read_text(encoding='utf-8')
    bridge="""<style>body{margin:0;background:#f4f8fb} .fq-exact-page{min-height:100vh}</style>
    <script>document.addEventListener('click',function(e){if(e.target.closest('.fq-access-login,.fq-access-create'))window.location.href='/';});</script>"""
    return HTMLResponse('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FreightQuote AI</title></head><body>'+fragment+bridge+'</body></html>')
