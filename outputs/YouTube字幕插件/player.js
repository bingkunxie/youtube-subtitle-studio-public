(() => {
  const currentId=()=>location.pathname==='/watch'?new URL(location.href).searchParams.get('v'):null
  const id=currentId()
  if(!id)return
  const existing=globalThis.filmStudio
  if(existing?.id===id){existing.open();return}
  existing?.remove()
  const host=document.createElement('div')
  host.id='film-studio-subtitles'
  host.style.cssText='position:absolute;inset:0;z-index:58;pointer-events:none;overflow:hidden;display:block'
  const shadow=host.attachShadow({mode:'closed'})
  function make(tag,parent,content='',cls=''){
    const el=document.createElement(tag)
    if(cls)el.className=cls
    el.textContent=content
    parent.append(el)
    return el
  }
  make('style',shadow,
    '*{box-sizing:border-box} [hidden]{display:none!important} .captions{position:absolute;left:3%;width:94%;bottom:7.5%;text-align:center;color:#fff;line-height:1.38;white-space:pre-line;font-family:"Microsoft YaHei UI","Yu Gothic",sans-serif;font-weight:650;text-shadow:0 2px 3px #000,0 0 5px #000;overflow-wrap:anywhere}'+
    '.text{background:#000a;padding:.02em .25em;border-radius:.16em;-webkit-box-decoration-break:clone;box-decoration-break:clone}.secondary{font-size:.72em;color:#ffe7c1}'+
    '.panel{position:absolute;top:10px;right:12px;width:min(326px,94%);max-height:calc(100% - 20px);overflow:auto;color:#f7f7f7;background:#17191df5;border:1px solid #ffffff29;border-radius:15px;box-shadow:0 5px 30px #0006;padding:13px 15px;font:14px/1.5 "Microsoft YaHei UI",sans-serif;pointer-events:auto;text-align:left;cursor:default;color-scheme:dark}'+
    '.row{display:flex;align-items:center;justify-content:space-between;gap:5px}.row+.row{margin-top:9px}.status{font-size:13px;color:#b8e9d5;overflow-wrap:anywhere;margin:6px 0}.fail{color:#ffb396}progress{width:100%;accent-color:#64dcad;height:9px;margin-bottom:5px}'+
    'button,select{cursor:pointer;border:0;border-radius:7px;background:#ffffff16;padding:6px 9px;color:#fff;font:13px "Microsoft YaHei UI",sans-serif}select{min-width:94px}option{color:white;background:#24282e}button:hover,select:hover{background:#ffffff30}button:focus-visible,select:focus-visible{outline:2px solid #62d2b4}.close{font-size:19px;padding:1px 8px;background:transparent}.accent{color:#1e1a15;background:#efbc77}.accent:hover{background:#ffd59e}.muted{color:#c3c9d2;font-size:12px}.notice{position:absolute;top:12px;right:12px;font:13px/1.4 "Microsoft YaHei UI",sans-serif;color:#eaf9f6;border-radius:10px;padding:8px 13px;background:#141619e8;pointer-events:auto}')
  const cap=make('div',shadow,'','captions')
  const panel=make('div',shadow,'','panel')
  const mini=make('button',shadow,'','notice')
  mini.hidden=true
  const line=()=>make('div',panel,'','row')
  const button=(parent,title,fn,cls='')=>{
    const b=make('button',parent,title,cls)
    b.type='button'
    b.onclick=e=>{e.stopPropagation();fn()}
    return b
  }
  const title=line()
  make('strong',title,'放映室 · AI 字幕')
  const hide=()=>{clearTimeout(hideTimer);panel.hidden=true;mini.hidden=!busy}
  const open=()=>{clearTimeout(hideTimer);panel.hidden=false;mini.hidden=true}
  button(title,'×',hide,'close').title='收起面板，继续生成和显示字幕'
  mini.onclick=open
  const status=make('div',panel,'正在连接本机…','status')
  status.setAttribute('role','status')
  const bar=make('progress',panel)
  bar.max=100
  const opts=line()
  function select(parent,name,options,fn) {
    const sel=make('select',parent)
    sel.setAttribute('aria-label',name)
    for(const [v,text] of options)sel.add(new Option(text,v))
    sel.onchange=()=>{fn(sel.value);draw(true)}
    return sel
  }
  let language='zh',size=1,position=7.5,delay=0
  const lang=select(opts,'字幕语言',[['zh','简体中文'],['both','中日双语'],['ja','日语原文'],['off','关闭字幕']],v=>language=v)
  select(opts,'字幕大小',[[1,'标准'],[1.2,'大字'],[.82,'小字']],v=>size=+v)
  select(opts,'字幕位置',[[7.5,'靠下'],[4,'贴底'],[15,'上移']],v=>position=+v)
  const adjust=line()
  const shift=n=>{delay=n===0?0:delay+n;label.textContent='延迟 '+(delay/1000).toFixed(1)+' 秒';draw(true)}
  const label=make('span',adjust,'延迟 0.0 秒','muted')
  button(adjust,'− 0.2',()=>shift(-200))
  button(adjust,'+ 0.2',()=>shift(200))
  button(adjust,'归零',()=>shift(0))
  const bottom=line()
  const file=make('input',panel)
  file.type='file';file.accept='.srt';file.hidden=true
  button(bottom,'导入 SRT',()=>{file.value='';file.click()})
  const retry=button(bottom,'重新连接',()=>start())
  retry.hidden=true
  button(bottom,'关闭并移除',()=>remove())
  const tip=make('div',panel,'再次点击插件可调字幕。按 × 只收起面板。','muted')
  tip.style.marginTop='9px'
  let rows=[],active=-1,busy=false,port=null,hideTimer,timer,removed=false,video,player,hasManual=false
  let lastWidth=-1,lastHeight=-1,lastControls=false
  function remove(){
    if(removed)return
    removed=true
    clearInterval(timer);clearTimeout(hideTimer)
    port?.disconnect();port=null
    host.remove()
    window.removeEventListener('yt-navigate-finish',navigate)
    window.removeEventListener('pagehide',remove)
    delete globalThis.filmStudio
  }
  function navigate(){if(currentId()!==id)remove();else draw(true)}
  function draw(force=false){
    if(removed)return
    if(currentId()!==id){remove();return}
    const el=document.querySelector('#movie_player')||document.querySelector('ytd-player .html5-video-player')
    const v=el?.querySelector('video.html5-main-video')||el?.querySelector('video')
    if(!el||!v){
      if(!host.isConnected){
        host.style.position='fixed'
        document.body.append(host)
      }
      cap.hidden=true
      return
    }
    if(player!==el||video!==v||host.parentElement!==el){
      player=el;video=v;host.style.position='absolute';el.append(host);force=true
    }
    const w=el.clientWidth,h=el.clientHeight
    const controls=!el.classList.contains('ytp-autohide')&&el.querySelector('.ytp-chrome-bottom')
      ? (el.classList.contains('ytp-fullscreen')?86:70) : 0
    if(force||lastWidth!==w||lastHeight!==h||lastControls!==controls){
      lastWidth=w;lastHeight=h;lastControls=controls
      cap.style.fontSize=Math.max(15,Math.round(size*Math.min(w*.033,h*.06)))+'px'
      cap.style.bottom=controls?'max('+controls+'px,'+position+'%)':position+'%'
    }
    if(!rows.length||language==='off'||el.classList.contains('ad-showing')||el.classList.contains('ad-interrupting')||v.ended){
      cap.hidden=true;active=-1;return
    }
    const t=v.currentTime*1000-delay
    let i=0,j=rows.length
    while(i<j){const m=(i+j)>>1;if(rows[m].a<=t)i=m+1;else j=m}
    const n=i&&rows[i-1].b>t?i-1:-1
    if(!force&&n===active&&!cap.hidden)return
    if(!force&&n===-1&&active===-1&&cap.hidden)return
    active=n;cap.replaceChildren();cap.hidden=n<0
    if(n<0)return
    const r=rows[n]
    make('span',cap,language==='ja'?r.ja:r.zh,'text')
    if(language==='both'&&!hasManual){make('br',cap);make('span',cap,r.ja,'text secondary')}
  }
  function finish(text,failed=false){
    busy=false;bar.hidden=true;mini.hidden=true
    retry.hidden=!failed
    status.className=failed?'status fail':'status';status.textContent=text
    if(failed)open()
    else if(!panel.hidden)hideTimer=setTimeout(()=>{if(!panel.matches(':hover')&&!panel.matches(':focus-within'))hide()},3500)
    draw(true)
  }
  function start(){
    if(busy||removed||currentId()!==id)return
    open();busy=true;retry.hidden=true;bar.hidden=false;bar.removeAttribute('value')
    status.className='status';status.textContent='正在连接本机…'
    mini.textContent='AI 字幕 · 连接中'
    const pending=[]
    const conn=chrome.runtime.connect({name:'film:'+id})
    port=conn
    conn.onMessage.addListener(m=>{
      if(port!==conn||removed||currentId()!==id)return
      if(m.type==='progress'){
        bar.value=m.progress;status.textContent=m.msg+' · '+m.progress+'%'
        mini.textContent='AI 字幕 · '+m.progress+'%'
      }else if(m.type==='chunk'){
        pending.push(...m.rows)
      }else{
        port=null;conn.disconnect()
        if(m.type==='done'&&pending.length===m.count&&m.count){
          rows=pending;hasManual=false
          finish((m.cached?'已加载':'已生成')+' '+rows.length+' 条字幕')
        }else finish(m.msg||'没有收到完整字幕，请重试。',true)
      }
    })
    conn.onDisconnect.addListener(()=>{
      void chrome.runtime.lastError
      if(port===conn&&!removed){port=null;finish('本机连接中断，请点击重新连接。',true)}
    })
  }
  file.onchange=async()=>{
    const f=file.files[0]
    if(!f)return
    if(f.size>8000000){status.textContent='SRT 文件请小于 8 MB';return}
    const toMs=s=>s.split(/[:,.]/).map(Number).reduce((t,n,i)=>t*(i===3?1000:60)+n,0)
    const parsed=(await f.text()).trim().replace(/\r/g,'').split(/\n\s*\n/).map(b=>{
      const m=b.match(/(\d+:\d\d:\d\d[,.]\d{3})\s*-->\s*(\d+:\d\d:\d\d[,.]\d{3})[^\n]*\n([\s\S]+)/)
      return m?{a:toMs(m[1]),b:toMs(m[2]),zh:m[3].trim(),ja:m[3].trim()}:null
    }).filter(r=>r&&r.a<r.b&&r.zh).sort((a,b)=>a.a-b.a)
    if(!parsed.length){status.textContent='未找到有效的 SRT 字幕';return}
    const prev=port;port=null;prev?.disconnect();rows=parsed;hasManual=true
    lang.value=language='zh'
    finish('已载入本地字幕，共 '+rows.length+' 条')
    retry.hidden=false
  }
  for(const event of ['click','dblclick','keydown','keyup','pointerdown','mousedown','wheel']){
    panel.addEventListener(event,e=>e.stopPropagation())
  }
  panel.addEventListener('pointerdown',()=>clearTimeout(hideTimer))
  window.addEventListener('yt-navigate-finish',navigate)
  window.addEventListener('pagehide',remove,{once:true})
  globalThis.filmStudio={id,open,remove}
  timer=setInterval(draw,90)
  draw(true);start()
})()
