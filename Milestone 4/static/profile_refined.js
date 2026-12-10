
/* Minimal, read-only profile display enhancement.
   Reads the existing server-rendered KPI values and never calls or changes an API. */
(function(){
  'use strict';
  function text(node){return node ? (node.textContent||'').trim() : '';}
  function polish(){
    const active=document.querySelector('#nav .nav.on[data-id="profile"]');
    if(!active)return;
    const blocks=document.querySelector('#blocks');
    if(!blocks || blocks.querySelector('.fq-profile-hero'))return;
    const kpis=blocks.querySelector('.kpis');
    if(!kpis)return;
    const values={};
    kpis.querySelectorAll('.kpi').forEach(card=>{
      values[text(card.querySelector('.l')).toLowerCase()]=text(card.querySelector('.v'));
    });
    const email=values['e-mail']||'';
    const role=values['role']||'';
    const sub=text(document.getElementById('sub'));
    const username=(sub.split(' · ')[0]||email.split('@')[0]||'User').trim();
    const hero=document.createElement('section');
    hero.className='fq-profile-hero';
    hero.setAttribute('aria-label','Account overview');
    const avatar=document.createElement('div');avatar.className='fq-profile-avatar';
    avatar.textContent=(username.charAt(0)||'U').toUpperCase();
    avatar.setAttribute('aria-hidden','true');
    const identity=document.createElement('div');identity.className='fq-profile-identity';
    for(const [cls,value] of [
      ['fq-profile-kicker','YOUR ACCOUNT'],
      ['fq-profile-name',username],
      ['fq-profile-email',email],
      ['fq-profile-role',role]
    ]){
      const el=document.createElement('div');el.className=cls;el.textContent=value;identity.appendChild(el);
    }
    hero.append(avatar,identity);
    blocks.insertBefore(hero,blocks.firstChild);
  }
  let pending=false;
  function schedule(){if(pending)return;pending=true;requestAnimationFrame(()=>{pending=false;polish();});}
  const observer=new MutationObserver(schedule);
  function start(){
    const app=document.getElementById('app');
    if(app){observer.observe(app,{childList:true,subtree:true});schedule();}
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});
  else start();
})();
