const HOST = 'org.subtitle_studio.youtube'
const TITLE = '生成或显示 AI 中文字幕'
const sessions = new Map()
// A high-contrast caption symbol stays legible on both light and dark toolbars.
async function setToolbarIcon() {
  const imageData={}
  for (const size of [16,24,32,48]) {
    const c=new OffscreenCanvas(size,size), g=c.getContext('2d')
    g.scale(size/32,size/32)
    g.fillStyle='#14262a'
    g.beginPath();g.roundRect(0,1,32,30,7);g.fill()
    g.fillStyle='#ffcb7d'
    g.font='bold 18px Arial';g.textAlign='center';g.fillText('CC',16,20)
    g.fillRect(6,23,20,2)
    imageData[size]=g.getImageData(0,0,size,size)
  }
  await chrome.action.setIcon({imageData})
}
chrome.runtime.onInstalled.addListener(setToolbarIcon)
chrome.runtime.onStartup.addListener(setToolbarIcon)
function video(url) {
  try {
    const u = new URL(url)
    if (!['https://www.youtube.com','https://youtube.com','https://m.youtube.com'].includes(u.origin) || u.pathname !== '/watch') return null
    const id = u.searchParams.get('v')
    return /^[a-zA-Z0-9_-]{11}$/.test(id ?? '') ? id : null
  } catch { return null }
}
function badge(tabId, text, title=TITLE) {
  chrome.action.setBadgeText({tabId, text}).catch(()=>{})
  chrome.action.setBadgeBackgroundColor({tabId, color:text==='!'?'#a53224':'#166458'}).catch(()=>{})
  chrome.action.setTitle({tabId, title}).catch(()=>{})
}
async function activate(tab) {
  if (!video(tab.url)) {
    badge(tab.id,'!','请在 YouTube 影片播放页点击')
    return
  }
  try {
    await chrome.scripting.executeScript({target:{tabId:tab.id}, files:['player.js']})
  } catch {
    badge(tab.id,'!','请刷新 YouTube 播放页再点击')
  }
}
chrome.action.onClicked.addListener(activate)
chrome.runtime.onConnect.addListener(port => {
  const sender = port.sender
  const tabId = sender?.tab?.id
  const id = video(sender?.tab?.url)
  if (sender?.id !== chrome.runtime.id || sender.frameId !== 0 || !id || port.name !== 'film:'+id) {
    port.disconnect()
    return
  }
  const prev=sessions.get(tabId)
  prev?.stop()
  let native=null
  let ended=false
  const stop=()=>{
    if (ended) return
    ended=true
    sessions.delete(tabId)
    native?.disconnect()
    badge(tabId,'')
  }
  sessions.set(tabId,{stop})
  port.onDisconnect.addListener(stop)
  const forward=msg=>{
    if(ended)return
    try { port.postMessage(msg) } catch { stop(); return }
    if(msg.type==='progress') badge(tabId, msg.progress+'%', msg.msg)
    if(msg.type==='done'||msg.type==='error'){
      stop()
      if(msg.type==='error') badge(tabId,'!',msg.msg)
    }
  }
  const fail=()=>forward({type:'error',msg:'无法连接本机。请双击项目 outputs 里的「连接Chrome插件.cmd」，然后重试。'})
  try {
    native=chrome.runtime.connectNative(HOST)
    native.onMessage.addListener(forward)
    native.onDisconnect.addListener(()=>{
      const err=chrome.runtime.lastError
      if(!ended){ if(err)console.warn(err.message); fail() }
    })
    native.postMessage({id})
  } catch {fail()}
})
