import sys,os,threading,webbrowser,traceback,urllib.parse as url
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from translate import *
PORT=18743
HOST=f'127.0.0.1:{PORT}'
BASE='http://'+HOST
ID=r'[a-zA-Z0-9_-]{11}'
state={'phase':'idle','id':'','progress':0,'msg':''}
lock=threading.Lock()
last=time.monotonic()
def parse(s):
    if re.fullmatch(ID,s):return s
    p=url.urlsplit(s if '://' in s else 'https://'+s)
    if p.hostname in ('youtube.com','www.youtube.com','m.youtube.com','music.youtube.com','youtu.be'):
        path=p.path.strip('/').split('/')
        v=(url.parse_qs(p.query).get('v',[''])[0] if p.path=='/watch' else path[-1] if (p.hostname=='youtu.be' or path[0] in ('live','shorts','embed')) else '')
        if re.fullmatch(ID,v):return v
    raise ValueError('请输入有效的 YouTube 视频链接。')
def progress(n,msg,phase='running'):
    with lock:state.update(progress=n,msg=msg,phase=phase)
def auto_cues(data):
    # Prefer sentence boundaries over cutting a Japanese word at a character limit.
    d=dict(data,rows=[])
    for a,b,t,words,p,n in data['rows']:
        if n>.7 and (p<-.8 or 'ご視聴ありがとうございました' in t):continue
        if re.search(r'(.{3,})\1{4,}',t):continue
        while words:
            count=0
            best=0
            for j,w in enumerate(words):
                count+=len(w[2])
                if count>30 or w[1]-words[0][0]>5.9:break
                if j>0 and (w[2].startswith(' ') or w[0]-words[j-1][1]>.48 or words[j-1][2].endswith(tuple('。？！?!'))):best=j;break
                if count>7 and w[2].endswith(('から','けど','ので','て','に','が','は','を','と','で','、')):best=j+1
            else:j=len(words)
            if j==len(words):take=j
            else:take=best or max(1,j-3 if len(words)-j<3 else j)
            part=words[:take]
            words=words[take:]
            d['rows'].append([part[0][0],part[-1][1],''.join(w[2] for w in part),part,p,n])
    return cues(d)
def combine(data):
    def clean(rows,primary):
        good=[]
        for s in rows:
            a,b,t,w,p,n=s
            t=t.strip()
            if not t or n>.88 or p < -1.25:continue
            if not primary and (n>.68 or p < -1.03):continue
            if re.search(r'ご視聴ありがとう|チャンネル登録|字幕作成|字幕提供|^次回予告$|^me$|^おわり$',t,re.I):continue
            if re.search(r'(.)\1{4,}|(.{2,8})\2{3,}',t) or re.fullmatch(r'[あぁえぇおぉうぅはっアァェエオォウゥハッー… !！?？、。]+',t) and len(t)>4:continue
            if not primary and re.fullmatch(r'[んはぁうっあおッー。、？!！ ]{1,6}|ガシャン|おやすみなさい',t):continue
            if len(t.split())>=7 and len(t.replace(' ',''))<len(t.split())*1.5:continue
            if len(good)>1 and good[-1][2]==good[-2][2]==t and a-good[-1][1]<4:continue
            good.append(s)
        return auto_cues(dict(rows=good,duration=data['duration']))
    import bisect
    # Borrow boundaries from the other pass when a single segment spans several lines.
    natural=data['rows']
    startpoints=[s[0] for s in natural]
    refined=[]
    from difflib import SequenceMatcher
    norm=lambda t:re.sub(r'[\W_ー]','',t)
    for segment in data.get('core',[]):
        a,b,t,*_=segment
        if b-a>=3:
            cand=natural[bisect.bisect_left(startpoints,a-.65):bisect.bisect_left(startpoints,b-.22)]
            if len(cand)>1 and abs(cand[-1][1]-b)<.75 and SequenceMatcher(None,norm(t),norm(''.join(s[2] for s in cand))).ratio()>.79:
                refined.extend(cand)
                continue
        refined.append(segment)
    primary=clean(refined,True)
    starts=[x['a'] for x in primary]
    combined=list(primary)
    for r in clean(data['rows'],False):
        idx=bisect.bisect_left(starts,r['a'])
        near=primary[max(0,idx-1):idx+1]
        if any(min(r['b'],u['b'])-max(r['a'],u['a'])>180 or (abs(r['a']-u['a'])<1800 and r['ja'] in u['ja']) for u in near):continue
        combined.append(r)
    combined.sort(key=lambda x:x['a'])
    for i,x in enumerate(combined[:-1]):x['b']=min(x['b'],combined[i+1]['a']-25)
    return [x for x in combined if x['b']>x['a']+200]
def generate(v):
    ja=CACHE/f'{v}.ja.json'
    raw=CACHE/f'{v}.asr.json'
    meta=CACHE/f'{v}.meta.json'
    try:
        if not ja.exists():
            if not raw.exists():
                progress(3,'正在读取 YouTube 日语音轨')
                params=[sys.executable,'-X','utf8','-m','yt_dlp','--ignore-config','--no-playlist','--no-progress','--no-simulate','--js-runtimes','node','--match-filter','!is_live & duration <= 14400','-f','ba[language^=ja]/ba','-o',str(CACHE/f'{v}.%(ext)s'),'--print','after_move:%(.{title,duration,filepath})j',f'https://www.youtube.com/watch?v={v}']
                dl=subprocess.run(params,capture_output=True,encoding='utf8',errors='replace',timeout=1500,creationflags=subprocess.CREATE_NO_WINDOW)
                if dl.returncode or not dl.stdout.strip():
                    raise RuntimeError('无法读取音轨。请确认是四小时以内、无需登录即可播放的公开视频。')
                info=json.loads(dl.stdout.strip().splitlines()[-1])
                src=Path(info.pop('filepath')).resolve()
                if src.parent!=CACHE or src.stem!=v:raise ValueError('音频路径错误。')
                write(meta,info)
                for device in ['cuda','cpu']:
                    progress(10,'Whisper 正在识别日语对白'+('（CPU 模式）' if device=='cpu' else ''))
                    with subprocess.Popen([sys.executable,'-X','utf8','-u',ROOT/'listen.py',src,raw,device],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW) as p:
                        with (ROOT/'listen.log').open('w',encoding='utf8') as log:
                            for line in p.stdout:
                                log.write(line)
                                if line.startswith('progress '):progress(10+int(.42*float(line.split()[1])),'Whisper 正在识别日语对白')
                    if not p.returncode:break
                if p.returncode:raise RuntimeError('语音识别失败，请确认有日语对白，详情见 work/listen.log。')
                src.unlink(missing_ok=True)
            rows=combine(read(raw))
            if not rows:raise RuntimeError('未识别到可翻译的对白。')
            write(ja,rows)
        progress(53,'正在加载本地翻译模型')
        translate(v,read(ja),read(meta)['title'],lambda n:progress(53+int(.46*n),'Qwen 正在翻译中文字幕'))
        progress(100,'字幕已生成','done')
    except Exception as exc:
        with (ROOT/'error.log').open('a',encoding='utf8') as f:traceback.print_exc(file=f)
        progress(0,str(exc)[:240] if isinstance(exc,(ValueError,RuntimeError)) else '生成失败，重试可继续。详情见 work/error.log。','error')
def library():
    res=[]
    for p in sorted(CACHE.glob('*.final.json'),key=lambda p:p.stat().st_mtime,reverse=True):
        v=p.name.split('.')[0]
        if re.fullmatch(ID,v):res.append(dict(id=v,**read(CACHE/f'{v}.meta.json')))
    return res
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,obj,code=200,mime='application/json; charset=utf-8',name=None):
        body=obj if isinstance(obj,bytes) else json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','strict-origin-when-cross-origin')
        if name:self.send_header('Content-Disposition','attachment; filename="'+name+'"')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        global last
        if self.headers.get('Host')!=HOST:return self.send({},403)
        path=url.urlsplit(self.path).path
        if path=='/':return self.send((ROOT/'index.html').read_bytes(),200,'text/html; charset=utf-8')
        if path=='/status':
            last=time.monotonic()
            return self.send(dict(**state,library=library(),app='nihongo-local-v1'))
        m=re.fullmatch('/subs/('+ID+r')(\.zh|\.ja|\.zh-ja)?',path)
        if m:
            v=m[1]
            file=CACHE/f'{v}.final.json'
            if file.exists():
                if not m[2]:return self.send(file.read_bytes())
                srt=OUT/f'{v}{m[2]}.srt'
                if not srt.exists():export(v,read(file))
                return self.send(srt.read_bytes(),200,'application/x-subrip',srt.name)
        self.send({},404)
    def do_POST(self):
        if self.headers.get('Host')!=HOST or self.headers.get('Origin')!=BASE or self.headers.get('X-Studio')!='1':return self.send({},403)
        if self.path=='/stop':
            if state['phase']=='running':return self.send({'error':'请等待当前任务结束。'},409)
            self.send({'ok':True})
            threading.Thread(target=self.server.shutdown,daemon=True).start()
            return
        if self.path!='/start':return self.send({},404)
        try:
            length=int(self.headers['Content-Length'])
            if not 0<length<4096:raise ValueError()
            v=parse(self.rfile.read(length).decode().strip())
        except Exception:return self.send({'error':'请输入有效的 YouTube 视频链接。'},400)
        with lock:
            if (CACHE/f'{v}.final.json').exists():return self.send({'id':v,'ready':True})
            if state['phase']=='running':return self.send({'error':'已有视频正在处理。'},409)
            state.update(id=v,phase='running',progress=1,msg='准备生成字幕')
        threading.Thread(target=generate,args=(v,),daemon=True).start()
        self.send({'id':v,'ready':False})
def idle(server):
    while True:
        time.sleep(30)
        if state['phase']!='running' and time.monotonic()-last>1800:
            server.shutdown()
            return
if __name__=='__main__':
    try:server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    except OSError:
        client=requests.Session()
        client.trust_env=False
        if client.get(BASE+'/status',timeout=2).json().get('app')!='nihongo-local-v1':raise
        webbrowser.open(BASE)
    else:
        threading.Thread(target=idle,args=(server,),daemon=True).start()
        if '--quiet' not in sys.argv:webbrowser.open(BASE)
        with server:server.serve_forever()
