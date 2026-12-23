import { Mnemopi } from '@oh-my-pi/pi-mnemopi';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import assert from 'node:assert/strict';
const dbPath=mkdtempSync(tmpdir()+'/mnemopi-market-')+'/memory.db';
const result:any={version:'19.8.2',scope:'Upstream SQLite facade, FTS-only, no LLM inference',checks:[]};
let m=new Mnemopi({dbPath,bank:'project-a',noEmbeddings:true});
try {
const id=m.remember('Deployment service port is 9443');
assert(m.update(id,'Deployment service port is 9553'));
let hits=JSON.stringify(await m.recall('deployment service port',5));
assert(hits.includes('9553')&&!hits.includes('9443'));result.checks.push('updated_requirement_recalled');
m.close();m=new Mnemopi({dbPath,bank:'project-a',noEmbeddings:true});
assert(JSON.stringify(await m.recall('deployment service port',5)).includes('9553'));result.checks.push('database_reopen_preserves_memory');
const other=new Mnemopi({dbPath,bank:'project-b',noEmbeddings:true});
result.defaultBankIsolation=!JSON.stringify(await other.recall('deployment service port',5)).includes('9553');other.close();
const isolated=new Mnemopi({dbPath:dbPath+'.other',bank:'project-b',noEmbeddings:true});assert(!JSON.stringify(await isolated.recall('deployment service port',5)).includes('9553'));isolated.close();result.checks.push('separate_database_isolation');
assert(m.forget(id));assert(!JSON.stringify(await m.recall('deployment service port',5)).includes('9553'));result.checks.push('forgotten_memory_not_recalled');
const largeId=m.remember('Largeartifact '+('payload '.repeat(17000)));
result.fullStoredBytes=Buffer.byteLength(JSON.stringify(m.get(largeId)));
result.largeReplyBytes=Buffer.byteLength(JSON.stringify(await m.recall('Largeartifact',1)));
result.largeReplyUnder4KB=result.largeReplyBytes<=4096;
result.status='storage_checks_passed';
} catch(e) { result.status='failed';result.error=String(e);process.exitCode=1; }
finally {m.close();writeFileSync(process.env.RESULT_PATH??'mnemopi-results.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result));}
