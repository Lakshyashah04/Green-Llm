"""Small reproducible harness. Input is JSONL with {prompt, category} rows."""
import json,sys,time,urllib.request
def run(path,endpoint='http://127.0.0.1:8000/api/chat'):
    rows=[]
    for line in open(path):
        item=json.loads(line); req=urllib.request.Request(endpoint,data=json.dumps({'prompt':item['prompt']}).encode(),headers={'content-type':'application/json'}); started=time.time(); data=json.load(urllib.request.urlopen(req)); data['benchmark_category']=item.get('category','unknown'); data['wall_time_s']=time.time()-started; rows.append(data)
    print(json.dumps(rows,indent=2))
if __name__=='__main__': run(sys.argv[1])
