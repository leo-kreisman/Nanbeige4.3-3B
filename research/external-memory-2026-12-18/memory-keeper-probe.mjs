import { spawn } from 'node:child_process';
import { mkdtemp, readFile, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const entry=process.argv[2];
if(!entry) throw new Error('Usage: node memory-keeper-probe.mjs /path/to/dist/index.js [results.json]');
const data=await mkdtemp(path.join(os.tmpdir(),'memory-continuity-'));
const results={platform:process.platform,arch:process.arch,node:process.version,dataDir:data,scope:'Infrastructure only; no LLM inference or Mac performance measurement',checks:[],calls:[]};
async function start(profile='minimal') {
 const proc=spawn(process.execPath,[entry],{env:{...process.env,DATA_DIR:data,TOOL_PROFILE:profile,MCP_MAX_TOKENS:'1000'},stdio:['pipe','pipe','pipe']});
 let buffer='',id=0; const pending=new Map(); let stderr='';
 proc.stderr.on('data',b=>stderr+=b);
 proc.stdout.on('data',b=>{buffer+=b;let n;while((n=buffer.indexOf('\n'))>=0){const line=buffer.slice(0,n);buffer=buffer.slice(n+1);try{const m=JSON.parse(line);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}}catch{}}});
 async function send(method,params={}) {return await new Promise((resolve,reject)=>{const rid=++id;const t=setTimeout(()=>{pending.delete(rid);reject(new Error(method+' timeout '+stderr.slice(-1000)));},10000);pending.set(rid,m=>{clearTimeout(t);m.error?reject(new Error(JSON.stringify(m.error))):resolve(m.result)});proc.stdin.write(JSON.stringify({jsonrpc:'2.0',id:rid,method,params})+'\n');});}
 await send('initialize',{protocolVersion:'2024-11-05',capabilities:{},clientInfo:{name:'continuity-probe',version:'1'}});
 proc.stdin.write(JSON.stringify({jsonrpc:'2.0',method:'notifications/initialized'})+'\n');
 const call=async(name,args)=>{const t=performance.now();const r=await send('tools/call',{name,arguments:args});const text=JSON.stringify(r);results.calls.push({name,ms:performance.now()-t,bytes:Buffer.byteLength(text),response:r});if(r.isError)throw new Error(text);return text;};
 const close=()=>new Promise(r=>{proc.once('exit',r);proc.kill('SIGTERM');});
 return {proc,send,call,close};
}
let s;
try {
 s=await start();const list=await s.send('tools/list');results.minimalTools=list.tools.map(t=>t.name);results.schemaBytes=Buffer.byteLength(JSON.stringify(list));assert.equal(list.tools.length,8);results.checks.push('minimal_profile_8_tools');
 await s.call('context_session_start',{name:'continuity-probe'});
 await s.call('context_save',{key:'service_port',value:'9443',category:'decision',priority:'high'});
 await s.call('context_save',{key:'next_step',value:'Run integration tests after updating the service port.',category:'task',priority:'high'});
 await s.call('context_checkpoint',{name:'before-correction',includeFiles:false,includeGitStatus:false});
 await s.call('context_save',{key:'service_port',value:'9553',category:'decision',priority:'high'});
 const corrected=await s.call('context_get',{key:'service_port'});assert(corrected.includes('9553'));assert(!corrected.includes('9443'));results.checks.push('same_key_correction_latest_value');
 await s.call('context_checkpoint',{name:'after-correction',includeFiles:false,includeGitStatus:false});
 try{const stat=await readFile('/proc/'+s.proc.pid+'/status','utf8');results.serverRSSKiB=Number(stat.match(/VmRSS:\s+(\d+)/)[1]);results.serverHighWaterKiB=Number(stat.match(/VmHWM:\s+(\d+)/)[1]);}catch{}
 await s.close();s=await start();
 await s.call('context_restore_checkpoint',{name:'after-correction',restoreFiles:false});
 const resumed=await s.call('context_get',{key:'service_port'});assert(resumed.includes('9553'));results.checks.push('checkpoint_survives_process_restart');
 const next=await s.call('context_get',{key:'next_step'});assert(next.includes('integration tests'));results.checks.push('task_state_restored');
 await s.call('context_save',{key:'oversized',value:'abcdefghij '.repeat(12000),category:'note'});
 const huge=await s.call('context_get',{key:'oversized'});results.oversizedReplyBytes=Buffer.byteLength(huge);results.largeReplyWithinConservative4KB=results.oversizedReplyBytes<=4000;
 results.status='completed';
} catch(e){results.status='failed';results.error=String(e);process.exitCode=1;}
finally{if(s)await s.close();await writeFile(process.argv[3]||'memory-probe-results.json',JSON.stringify(results,null,2));console.log(JSON.stringify({status:results.status,checks:results.checks,schemaBytes:results.schemaBytes,RSSKiB:results.serverRSSKiB,oversizedReplyBytes:results.oversizedReplyBytes,error:results.error}));}
