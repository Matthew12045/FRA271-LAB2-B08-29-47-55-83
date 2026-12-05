import json,sys,subprocess,urllib.request
DOC=sys.argv[1]; F=float(sys.argv[2]); src=json.load(open(sys.argv[3]))
reqs=[]
def walk(content, seg=None):
    for el in content:
        if 'paragraph' in el:
            ls=el['paragraph'].get('paragraphStyle',{}).get('lineSpacing',100)
            rng={'startIndex':el.get('startIndex',0),'endIndex':el['endIndex']}
            if seg: rng['segmentId']=seg
            reqs.append({'updateParagraphStyle':{'range':rng,'paragraphStyle':{'lineSpacing':round(ls*F,1)},'fields':'lineSpacing'}})
        elif 'table' in el:
            for r in el['table']['tableRows']:
                for c in r['tableCells']: walk(c['content'],seg)
walk(src['body']['content'])
print('requests',len(reqs))
tok=subprocess.check_output(['gcloud','auth','print-access-token']).decode().strip()
for i in range(0,len(reqs),400):
    body=json.dumps({'requests':reqs[i:i+400]}).encode()
    rq=urllib.request.Request(f'https://docs.googleapis.com/v1/documents/{DOC}:batchUpdate',data=body,headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try: urllib.request.urlopen(rq).read()
    except urllib.error.HTTPError as e: print('ERR',i,e.code,e.read()[:500]); sys.exit(1)
print('done')
