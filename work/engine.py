import sys,os,re,json,time,socket,secrets,subprocess,contextlib
from pathlib import Path
import requests
from opencc import OpenCC
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'cache'
OUT=ROOT.parent/'outputs'/'Subtitles'
OUT.mkdir(exist_ok=True,parents=True)
CACHE.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text('utf8'))
def write(p,obj):
    t=p.with_suffix(p.suffix+'.tmp')
    t.write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
    t.replace(p)
def cues(data):
    rows=[]
    def add(group):
        if not group:return
        t=''.join(x[2] for x in group).strip()
        if not t or re.fullmatch(r'[♪・〜～…。、！？\s]+',t):return
        a=round(group[0][0]*1000)
        b=round(group[-1][1]*1000)
        if b<=a and rows and a-rows[-1]['b']<250:
            rows[-1]['ja']+=t
            return
        rows.append(dict(a=max(0,a-55),b=max(a+550,b+240),ja=t))
    for a,b,t,words,prob,ns in data['rows']:
        if (prob<-1.1 and ns>.65) or not words:continue
        g=[]
        for w in words:
            if g and (w[0]-g[-1][1]>.64 or w[1]-g[0][0]>6.3 or len(''.join(v[2] for v in g))+len(w[2])>32):
                add(g)
                g=[]
            g.append(w)
        add(g)
    rows.sort(key=lambda x:x['a'])
    result=[]
    for r in rows:
        if result and r['a']-result[-1]['a']<300:
            old=result[-1]
            old['b']=max(old['b'],r['b'])
            if r['ja']!=old['ja']:old['ja']+=r['ja']
        else:result.append(r)
    for i,r in enumerate(result):
        end=result[i+1]['a']-25 if i+1<len(result) else int(data['duration']*1000)
        r['b']=min(end,max(r['b'],r['a']+min(4000,850+len(r['ja'])*95)),r['a']+6800)
    return [r for r in result if r['a']<r['b']]
def stamp(ms):
    s,ms=divmod(ms,1000)
    m,s=divmod(s,60)
    h,m=divmod(m,60)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
def export(vid,rows):
    for lang in ('zh','ja','zh-ja'):
        blocks=[f"{i}\n{stamp(r['a'])} --> {stamp(r['b'])}\n"+'\n'.join(r[k] for k in lang.split('-'))+'\n' for i,r in enumerate(rows,1)]
        (OUT/f'{vid}.{lang}.srt').write_text('\n'.join(blocks),encoding='utf-8-sig')
    write(CACHE/f'{vid}.final.json',rows)
@contextlib.contextmanager
def model():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    key=secrets.token_hex(24)
    url=f'http://127.0.0.1:{port}'
    session=requests.Session()
    session.trust_env=False
    session.headers.update(Authorization='Bearer '+key)
    with (ROOT/'translate.log').open('w') as log:
        proc=subprocess.Popen([ROOT/'bin/llama-server.exe','-m',ROOT/'models/9b.gguf','--reasoning','off','--host','127.0.0.1','--port',str(port),'--api-key',key,'--offline','--no-webui','-ngl','99','-np','1','-c','8192'],cwd=ROOT,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(180):
                if proc.poll() is not None:raise RuntimeError('翻译模型启动失败，请查看 work/translate.log')
                try:
                    if session.get(url+'/health',timeout=1).ok:break
                except requests.RequestException:pass
                time.sleep(.5)
            else:raise RuntimeError('翻译模型启动超时')
            def chat(messages):
                rsp=session.post(url+'/v1/chat/completions',json=dict(model='qwen',messages=messages,temperature=.15,seed=17,max_tokens=2300),timeout=150)
                rsp.raise_for_status()
                return rsp.json()['choices'][0]['message']['content']
            yield chat
        finally:
            session.close()
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
