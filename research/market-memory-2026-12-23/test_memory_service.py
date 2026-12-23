import os
import json,urllib.request,urllib.error,time,uuid,pathlib
base=os.environ.get('MEMORY_SERVICE_URL','http://127.0.0.1:18987');tag='audit-'+uuid.uuid4().hex[:10];r={'version':'14.0.0','scope':'Real upstream HTTP and SQLite storage; hash embeddings only; no semantic-quality or model test','checks':[],'calls':[]}
def call(path,data=None,method=None):
 t=time.monotonic();q=urllib.request.Request(base+path,data=None if data is None else json.dumps(data).encode(),method=method,headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(q,timeout=30) as s:b=s.read();value=json.loads(b)
 r['calls'].append({'path':path,'seconds':time.monotonic()-t,'bytes':len(b)});return value
try:
 a=call('/api/memories',{'content':'Configure service port 9443','tags':[tag,'active'],'conversation_id':tag});assert a['success'];h=a['content_hash']
 u=call('/api/memories/'+h,{'content':'Configure service port 9553'},'PUT');assert u['success'];h=u['content_hash']
 found=call('/api/search/by-tag',{'tags':[tag,'active'],'match_all':True,'limit':5});text=json.dumps(found);assert '9553' in text and '9443' not in text;r['checks'].append('content_update_excludes_superseded_value')
 done=call('/api/memories/'+h,{'tags':[tag,'completed'],'metadata':{'evidence':'controlled API test'}},'PUT');assert done['success'];h=done['content_hash']
 active=call('/api/search/by-tag',{'tags':[tag,'active'],'match_all':True,'limit':5});assert '9553' not in json.dumps(active);r['checks'].append('completed_removed_from_active_filter')
 history=call('/api/search/by-tag',{'tags':[tag,'completed'],'match_all':True,'limit':5});assert '9553' in json.dumps(history);r['checks'].append('completed_history_preserved')
 huge=call('/api/memories',{'content':'long artifact '+('abcdefghij '*12000),'tags':[tag,'large'],'conversation_id':tag});r['large_store_success']=huge['success']
 large=call('/api/search/by-tag',{'tags':[tag,'large'],'match_all':True,'limit':1});r['large_reply_bytes']=len(json.dumps(large).encode());r['large_reply_under_4KB']=r['large_reply_bytes']<=4096
 r['history_hash']=h;r['tag']=tag;r['status']='passed'
except Exception as e:r['status']='failed';r['error']=repr(e)
pathlib.Path(os.environ.get('RESULT_PATH', 'memory-service-results.json')).write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k!='calls'}))
