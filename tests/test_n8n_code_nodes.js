// Runs the JavaScript inside the n8n Code nodes with mocked ChatGPT responses and the
// CSV copies of the Google Sheets, and checks the routing decisions.
// Usage: node tests/test_n8n_code_nodes.js
const fs = require('fs');
const path = require('path');
const wf = JSON.parse(fs.readFileSync(path.join(__dirname,'..','n8n','customer_support_workflow.json'), 'utf8'));
const code = n => wf.nodes.find(x => x.name === n).parameters.jsCode;
function csv(p){const t=fs.readFileSync(p,'utf8').trim().split(/\r?\n/);const h=t[0].split(',');
 return t.slice(1).map(l=>{const v=[];let c='',q=false;for(const ch of l){if(ch=='"'){q=!q}else if(ch==','&&!q){v.push(c);c=''}else c+=ch}v.push(c);return Object.fromEntries(h.map((k,i)=>[k,v[i]]))});}
const FAQ = csv(path.join(__dirname,'..','google_sheets')+'/FAQ.csv'), ORD = csv(path.join(__dirname,'..','google_sheets')+'/Orders.csv');
async function run(name, inputItems, outputs){
  const $input={first:()=>inputItems[0],all:()=>inputItems};
  const $=n=>({first:()=>outputs[n][0],all:()=>outputs[n]});
  const f=new Function('$input','$',`return (async()=>{${code(name)}})()`);
  return outputs[name]=await f($input,$);
}
async function flow(body, ai){
  const o={};
  await run('Normalize Inquiry',[{json:{body}}],o);
  o['Read FAQ']=FAQ.map(j=>({json:j}));
  const req=await run('Build ChatGPT Request',o['Read FAQ'],o);
  if(!req[0].json.request_body.messages[0].content.includes('FAQ-09 | cancellation')) throw 'faq not injected';
  const r=await run('Parse & Route',[{json:{choices:[{message:{content:JSON.stringify(ai)}}]}}],o);
  let pre=r;
  if(r[0].json.needs_order_lookup){
    const rows=ORD.filter(x=>x.order_id===r[0].json.order_id).map(j=>({json:j}));
    pre=await run('Add Order Status',rows.length?rows:[{json:{}}],o);
  }
  const fin=await run('Finalize Ticket',pre,o);
  return fin[0].json;
}
(async()=>{
 const cases=[
  ['Do you deliver to Bahria Town?',{category:'delivery',confidence:0.95,sentiment:'neutral',order_id:null,needs_human:false,faq_ids:['FAQ-01'],reply:'Yes, we deliver to Bahria Town.'},'auto','Resolved'],
  ['Where is my order CC-1042?',{category:'order_status',confidence:0.93,sentiment:'neutral',order_id:'CC-1042',needs_human:false,faq_ids:['FAQ-08'],reply:''},'auto','Resolved'],
  ['Order CC-1099 kab aayega?',{category:'order_status',confidence:0.9,sentiment:'neutral',order_id:'CC-1099',needs_human:false,faq_ids:[],reply:''},'escalate','Escalated'],
  ['I want to track my order',{category:'order_status',confidence:0.9,sentiment:'neutral',order_id:null,needs_human:false,faq_ids:['FAQ-08'],reply:''},'auto','Awaiting customer'],
  ['Cake arrived damaged, refund!',{category:'complaint',confidence:0.97,sentiment:'negative',order_id:null,needs_human:true,faq_ids:[],reply:''},'escalate','Escalated'],
  ['hmm',{category:'delivery',confidence:0.5,sentiment:'neutral',order_id:null,needs_human:false,faq_ids:[],reply:'x'},'escalate','Escalated'],
  ['bad json',null,'escalate','Escalated'],
 ];
 let pass=0;
 for(const [m,ai,route,status] of cases){
  const o={};
  let out;
  if(ai===null){ // malformed model output
    await run('Normalize Inquiry',[{json:{body:{message:m}}}],o); o['Read FAQ']=FAQ.map(j=>({json:j}));
    const r=await run('Parse & Route',[{json:{choices:[{message:{content:'not json'}}]}}],o);
    out=(await run('Finalize Ticket',r,o))[0].json;
  } else out=await flow({message:m,customer_name:'Test',channel:'WhatsApp'},ai);
  const ok=out.route===route&&out.status===status; pass+=ok;
  console.log(ok?'PASS':'FAIL',m,'->',out.route,out.status,'|',out.reason,'|',out.reply.slice(0,70));
 }
 try{await run('Normalize Inquiry',[{json:{body:{}}}],{});console.log('FAIL empty accepted')}catch(e){console.log('PASS empty message rejected');pass++}
 console.log(`${pass}/${cases.length+1} passed`); process.exitCode = pass === cases.length+1 ? 0 : 1;
})();
