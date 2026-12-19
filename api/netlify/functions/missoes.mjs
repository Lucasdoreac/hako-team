import {getStore} from '@netlify/blobs';
import {createRemoteJWKSet,jwtVerify} from 'jose';

const issuer='https://token.actions.githubusercontent.com';
const keys=createRemoteJWKSet(new URL(issuer+'/.well-known/jwks'));
const stages=['Recebida','Planejada','Em desenvolvimento','Em testes','Publicada'];
const origin='https://lucasdoreac.github.io';
const headers={'Access-Control-Allow-Origin':origin,'Cache-Control':'no-store'};
const json=(body,status=200)=>Response.json(body,{status,headers});
const valid=id=>typeof id==='string' && /^[a-f0-9]{32}$/.test(id);
async function team(req){
  try {
    const {payload}=await jwtVerify(req.headers.get('authorization')?.slice(7)||'',keys,
      {issuer,audience:'hako-team-missoes',algorithms:['RS256']});
    return payload.repository_id==='1502157955' &&
      payload.workflow_ref==='Lucasdoreac/minecraft-addons-java-fabric/.github/workflows/missoes.yml@refs/heads/main' &&
      ['workflow_dispatch','schedule','issues'].includes(payload.event_name);
  }catch{return false}
}
export default async function(req){
  const db=getStore({name:'missoes',consistency:'strong'});
  const url=new URL(req.url);
  const read=id=>db.get(id,{type:'json'});
  if(url.searchParams.has('sync')){
    if(!await team(req))return json({},403);
    if(req.method==='GET'){
      const {blobs}=await db.list({prefix:'fila/'});
      return json(await Promise.all(blobs.slice(0,6).map(b=>read(b.key))));
    }
    if(req.method==='POST'){
      const {id,stage,number}=await req.json();
      if(!valid(id)||!stages.includes(stage)||!Number.isSafeInteger(number))return json({},400);
      const entry=await read('publico/'+id);
      if(!entry||entry.number&&entry.number!==number)return json({},409);
      await db.setJSON('publico/'+id,{...entry,stage,number});
      await db.delete('fila/'+id);
      return json({ok:true});
    }
    return json({},405);
  }
  if(req.method==='GET'){
    const id=url.searchParams.get('id');
    if(!valid(id))return json({},400);
    const item=await read('publico/'+id);
    return item?json(item):json({},404);
  }
  if(req.method!=='POST'||req.headers.get('origin')!==origin)return json({},403);
  if(Number(req.headers.get('content-length'))>4096)return json({},413);
  const raw=await req.text();
  if(raw.length>3000)return json({},413);
  let data;
  try{data=JSON.parse(raw)}catch{return json({},400)}
  const {id,mod,body,site,alias,parent}=data||{};
  if(!valid(id)||site||!['Marreta','Guardião'].includes(mod)||
     typeof body!=='string'||!body.trim()||body.length>450||
     typeof alias!=='string'||alias.length>32||/[\r\n]/.test(alias)||
     /[\x00-\x08\x0b-\x1f]/.test(body))return json({},400);
  if(parent&&(!valid(parent)||(await read('publico/'+parent))?.mod!==mod))return json({},400);
  if(await read('publico/'+id))return json({id});
  const when=new Date().toISOString();
  const saved=await db.setJSON('fila/'+id,{id,mod,body,alias,parent,when},{onlyIfNew:true});
  const record=saved.modified?{mod,when}:await read('fila/'+id);
  if(!record)return json({},409);
  await db.setJSON('publico/'+id,{mod:record.mod,when:record.when,stage:'Recebida'},{onlyIfNew:true});
  return json({id},201);
}
export const config={path:'/missoes',rateLimit:{windowLimit:30,windowSize:60,aggregateBy:['ip','domain']}};
