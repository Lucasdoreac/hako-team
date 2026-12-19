const api='https://hako-team-missoes.netlify.app/missoes';
const form=document.querySelector('form'), f=form.elements;
const submit=form.querySelector('button'), msg=form.querySelector('p');
const lista=document.querySelector('#lista'), filtros=document.querySelector('#filtros');
let ids=[],etapa='Todas',parent=null,pending=null;
try{ids=JSON.parse(localStorage.getItem('hako-missoes')||'[]').filter(id=>/^[a-f0-9]{32}$/.test(id)).slice(0,12)}catch{}
const protocolo=location.hash.slice(1);
if(/^[a-f0-9]{32}$/.test(protocolo)&&!ids.includes(protocolo))ids.unshift(protocolo);
const etapas=['Todas','Recebida','Planejada','Em desenvolvimento','Em testes','Publicada'];
function add(root,tag,text){
 const el=document.createElement(tag);
 el.textContent=text;
 root.append(el);
 return el;
}
let cards=[];
function draw(){
 filtros.replaceChildren();
 lista.replaceChildren();
 for(const nome of etapas){
  const btn=add(filtros,'button',nome);
  btn.setAttribute('aria-pressed',String(etapa===nome));
  btn.onclick=()=>{etapa=nome;draw()};
 }
 for(const card of cards){
  if(etapa!=='Todas'&&card.stage!==etapa)continue;
  const p=add(lista,'p','');
  const a=add(p,'a',card.mod+' · '+card.stage+' · '+(card.number?'#'+card.number:card.id.slice(0,8)));
  a.href='#'+card.id;
  p.id=card.id;
  if(card.number){
   const btn=add(lista,'button','Complementar #'+card.number);
   btn.onclick=()=>{
    parent=card.id;
    f.mod.value=card.mod;
    f.mod.disabled=true;
    f.body.focus();
    msg.textContent='Complemento da missão #'+card.number+'. ';
    add(msg,'button','Cancelar').onclick=e=>{e.preventDefault();parent=null;f.mod.disabled=false;msg.textContent=''};
   };
  }
 }
 if(!lista.children.length)add(lista,'p','Nenhuma missão nesta seleção. Os últimos 12 protocolos ficam neste navegador.');
}
async function load(){
 const results=await Promise.allSettled(ids.map(async id=>{
  const r=await fetch(api+'?id='+id);
  if(!r.ok)throw Error();
  return {...await r.json(),id};
 }));
 cards=results.filter(s=>s.status==='fulfilled').map(s=>s.value);
 draw();
 if(cards.length<ids.length)add(lista,'p','Alguns protocolos não carregaram. Atualize a página para tentar de novo.');
}
form.onsubmit=async e=>{
 e.preventDefault();
 if(!f.body.value.trim()){msg.textContent='Escreva sua ideia.';return}
 submit.disabled=true;
 const data={mod:f.mod.value,body:f.body.value,alias:f.alias.value,site:f.site.value,parent};
 const signature=JSON.stringify(data);
 if(pending?.signature!==signature)pending={signature,id:crypto.randomUUID().replaceAll('-','')};
 const id=pending.id;
 msg.textContent='Enviando…';
 try{
  const r=await fetch(api,{method:'POST',body:JSON.stringify({...data,id}),signal:AbortSignal.timeout(15000)});
  if(!r.ok||(await r.json()).id!==id)throw Error();
 }catch{
  msg.textContent='Não foi possível confirmar o envio. Tente de novo em um minuto.';
  submit.disabled=false;
  return;
 }
 ids=[id,...ids.filter(i=>i!==id)].slice(0,12);
 try{localStorage.setItem('hako-missoes',JSON.stringify(ids))}catch{}
 pending=parent=null;
 f.mod.disabled=false;
 form.reset();
 msg.textContent='Recebido! Salve o link do ';
 add(msg,'a','protocolo '+id.slice(0,8)).href='#'+id;
 submit.disabled=false;
 etapa='Todas';
 await load();
};
submit.disabled=false;
load();
