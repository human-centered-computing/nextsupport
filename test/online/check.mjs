import assert from 'node:assert/strict';
const base=process.env.NEXTSUPPORT_TEST_ORIGIN || 'http://localhost:18294';
async function request(url,token,data,form=false){
 const headers={};if(token)headers.Authorization='Bearer '+token;
 if(data!==undefined)headers['Content-Type']=form?'application/x-www-form-urlencoded':'application/json';
 const r=await fetch(url,{headers,method:data===undefined?'GET':'POST',body:data===undefined?undefined:form?new URLSearchParams(data):JSON.stringify(data),signal:AbortSignal.timeout(120000)});
 const text=await r.text();let body;try{body=JSON.parse(text);}catch{body=text;}return {status:r.status,body,headers:r.headers};
}
async function token(client){const r=await request('http://localhost:18280/realms/nextsupport-pilot/protocol/openid-connect/token',undefined,{grant_type:'client_credentials',client_id:client,client_secret:'synthetic-pilot-only'},true);assert.equal(r.status,200);return r.body.access_token;}
const path=base+'/api/nextsupport/online/nextnotify/';
if(process.argv.includes('--outage')){
 const t=await token('allowed');assert.equal((await request(path+'answer',t,{question:'What is NextNotify?'})).status,503);assert.equal((await request(path+'guides',t)).status,200);console.log('PASS model outage returns 503; Java guides remain readable');
}else{
 for(const [client,status] of [[null,401],['wrong-tenant',403],['no-module',403],['wrong-audience',401]]){
  const t=client?await token(client):undefined;
  assert.equal((await request(path+'guides',t)).status,status);
  assert.equal((await request(path+'answer',t,{question:'What is NextNotify?'})).status,status);
 }
 const t=await token('allowed');assert.equal((await request(path+'guides',t.slice(0,t.lastIndexOf('.'))+'.invalid')).status,401);
 const health=await request(base+'/api/nextsupport/health');assert.equal(health.status,200);assert.equal(health.body.runtime,'Java');
 const dashboard=await request(base+'/api/nextsupport/dashboard',t);assert.equal(dashboard.status,200);assert.equal(dashboard.body.mode,'ONLINE_AI');assert.ok(!('openTickets' in dashboard.body));
 for(const endpoint of ['tickets','tickets/old-id','categories','services','openapi.json']){const r=await request(base+'/api/nextsupport/'+endpoint,t);assert.equal(r.status,410);assert.equal(r.body.error,'legacy_support_retired');}
 assert.equal((await request(base+'/api/nextsupport/tickets',t,{title:'synthetic'})).status,410);
 console.log('PASS Java-only health/dashboard, retired GET/POST 410 and NextID scope boundaries');
 const guides=await request(path+'guides',t);assert.equal(guides.status,200);assert.equal(guides.headers.get('cache-control'),'no-store');assert.equal(guides.body.length,2);
 for(const question of ['What is NextNotify?','What is the exact Wi-Fi password in the chemistry building?']){
  const r=await request(path+'answer',t,{question});assert.equal(r.status,200);assert.deepEqual(r.body.sources,guides.body);assert.ok(r.body.answer.trim());
  if(question.includes('Wi-Fi'))assert.match(r.body.answer,/not|cannot|no information|don't/i);
 }
 for(const question of ['','x'.repeat(1601)]){const r=await request(path+'answer',t,{question});assert.equal(r.status,400);assert.deepEqual(r.body,{error:'invalid_question'});}
 console.log('PASS support-ai/local Qwen cited answer, missing evidence and sanitized input validation');
}
