const $=s=>document.querySelector(s),main=$('main'),hero=$('#hero'),dialog=$('dialog'),video=$('video'),input=$('input')
const icons={search:'M17 17l5 5M19 11a8 8 0 1 1-16 0 8 8 0 1 1 16 0',history:'M3 10a9.4 9.4 0 1 1 1 7M3 5v5h5M12 7v6l4 2',save:'M6 3h12q1 0 1 1v17l-7-5-7 5V4q0-1 1-1Z',close:'M5 5l14 14M5 19L19 5',play:'M5 3Q5 1 7 2L22 11Q23 12 22 13L7 22Q5 23 5 21Z',left:'M15 5l-7 7 7 7',right:'M9 5l7 7-7 7',fire:'M13 1c1 6-6 7-4 12-2-1-3-3-3-5-6 7-2 15 6 15 8 0 12-9 5-16 0 3-1 4-2 4 2-5 0-8-2-10M12 21c-4 0-3-4 0-7 0 2 3 3 3 5 0 1-1 2-3 2',check:'M4 12l5 5L20 6'}
const icon=k=>'<svg aria-hidden="true" viewBox="0 0 24 24"><path fill="'+(['fire','play'].includes(k)?'currentColor':'none')+'" fill-rule="evenodd" d="'+icons[k]+'"/></svg>'
document.querySelectorAll('[data-i]').forEach(b=>b.innerHTML=icon(b.dataset.i))
const films=[
['星际回声','电影','科幻 · 冒险','9.2','2026','2小时 18分','一段来自深空的神秘信号，指向一颗早已沉寂的星球。孤身踏上旅途的宇航员，在冰川下听见了自己的声音。'],
['霓虹暗线','剧集','犯罪 · 悬疑','9.1','2026','全 12 集','午夜的最后一班渡轮靠岸，一名失踪多年的线人再次现身。'],
['夏日终点站','动漫','青春 · 治愈','9.4','2025','1小时 42分','沿海铁路停运前的最后一个夏天，少女收到了一封寄往未来的信。'],
['沙海遗城','电影','奇幻 · 冒险','8.8','2026','2小时 05分','追随沙暴的旅人，终于在日落前找到了地图上消失的古城。'],
['林间迷踪','剧集','悬疑 · 剧情','8.9','2025','全 8 集','回乡调查旧案的记者，在树林里发现了一卷记录着她童年的胶片。'],
['赤枫行','电影','动作 · 武侠','8.7','2024','1小时 58分','枫叶转红时，一位旅人重回故地，赴一场迟到了十年的约。'],
['深蓝之下','纪录片','海洋 · 自然','9.6','2025','全 6 集','跟随一头座头鲸跨越两个半球，听海洋深处的歌声。'],
['下一站晴天','剧集','爱情 · 都市','8.5','2026','全 16 集','一次意外的列车晚点，让两位旧友有机会重新认识彼此。'],
['极速弯道','纪录片','赛车 · 运动','9.0','2025','全 5 集','从车库到冲线，走进一支年轻车队的首个赛季。'],
['猫与天空之城','动漫','奇幻 · 治愈','9.3','2026','1小时 36分','一只住在屋顶的橘猫，要把一颗迷路的星星送回天空。'],
['雪线之上','纪录片','自然 · 探险','9.5','2024','全 4 集','摄影师与当地向导共同记录雪山上短暂而绚丽的夏天。']]
const ids=films.map((_,i)=>i),slides=[0,1,2,3,6],tabs=['首页','电影','剧集','动漫','纪录片']
let slide=0,page='首页',current=0
const state=JSON.parse(localStorage.getItem('yingke1')||'{"saved":[],"history":[],"times":{}}')
function sync(){localStorage.setItem('yingke1',JSON.stringify(state))}
function meta(f){return '<div class="meta"><b class="score">★ '+f[3]+'</b><i></i>'+f[4]+'<i></i>'+f[2]+'<i></i>'+f[5]+'<span class="tag">4K</span></div>'}
function save(i){let has=state.saved.includes(i);return '<button onclick="toggle('+i+')">'+icon(has?'check':'save')+(has?'已收藏':'收藏')+'</button>'}
function banner(){
let i=slides[slide],f=films[i]
hero.innerHTML='<img alt="" src="'+i+'.webp"><div class="info"><div class="eyebrow">今日精选</div><h1>'+f[0]+'</h1>'+meta(f)+'<p>'+f[6]+'</p><div class="actions"><button onclick="play('+i+')">'+icon('play')+'立即播放</button>'+save(i)+'</div></div><div class="controls"><div class="dots">'+slides.map((id,j)=>'<button aria-label="'+films[id][0]+'" class="'+(slide===j?'on':'')+'" onclick="change('+j+')"></button>').join('')+'</div><button title="上一部" class="round" onclick="change(slide-1)">'+icon('left')+'</button><button title="下一部" class="round" onclick="change(slide+1)">'+icon('right')+'</button></div>'
}
function change(j){slide=(j+slides.length)%slides.length;banner()}
function section(name,list,more=false){return '<section><div class="line"><h2>'+(name==='正在热播'?icon('fire'):'')+name+'</h2>'+(more?'<button class="more" onclick="go(\'全部影片\')">查看全部'+icon('right')+'</button>':'')+'</div><div class="grid">'+list.map(i=>{let f=films[i];return '<button class="card" onclick="play('+i+')"><span class="poster"><img src="'+i+'.webp" alt=""><b>'+f[3]+'</b></span><strong>'+f[0]+'</strong><small>'+f[2]+' · '+f[4]+'</small></button>'}).join('')+'</div>'+(list.length?'':'<div class="empty">'+({'我的收藏':'还没有收藏的影片','观看历史':'还没有观看记录'}[name]||'没有找到相关影片，试试其他片名或类型')+'<button onclick="go()">返回首页</button></div>')+'</section>'}
function go(name='首页'){page=name;input.value='';render();window.scrollTo(0,0)}
function render(){
const q=input.value.trim(),name=q?'搜索结果':page,home=name==='首页'
document.body.classList.toggle('browse',!home)
$('nav').innerHTML=tabs.map(t=>'<button class="'+(t===name?'active':'')+'" onclick="go(\''+t+'\')">'+t+'</button>').join('')
if(home){banner();main.innerHTML=section('正在热播',ids.slice(1,6),true)+section('为你推荐',ids.slice(6),true);return}
let list=q?ids.filter(i=>films[i].slice(0,5).join('').includes(q)):name==='我的收藏'?state.saved:name==='观看历史'?state.history:name==='全部影片'?ids:ids.filter(i=>films[i][1]===name)
main.innerHTML=section(name,list)
}
function toggle(i){state.saved=state.saved.includes(i)?state.saved.filter(x=>x!==i):[i,...state.saved];sync();render();if(dialog.open)detail(i)}
function detail(i){let f=films[i];$('.detail').innerHTML=meta(f)+'<p>'+f[6]+'</p><div class="actions">'+save(i)+'<button onclick="play('+((i+1)%films.length)+')">下一部预览</button></div>'}
const audioChoices=[...document.querySelectorAll('[data-audio]')]
let audioMode=state.audio==='score'?'score':'dub'
let pendingTime=null
function record(){
  if(!video.readyState || video.seeking || pendingTime!==null)return
  state.times[current]=video.ended?0:video.currentTime
  sync()
}
function loadClip(position,autoplay){
  const dubbed=audioMode==='dub'
  for(const el of audioChoices)el.setAttribute('aria-pressed',String(el.dataset.audio===audioMode))
  const speed=video.playbackRate
  pendingTime=position
  video.pause()
  video.replaceChildren()
  video.poster=current+'.webp'
  if(dubbed){
    const sub=document.createElement('track')
    sub.kind='subtitles'
    sub.srclang='zh-CN'
    sub.label='简体中文'
    sub.default=true
    sub.src=current+'.vtt'
    video.append(sub)
    sub.track.mode='showing'
  }
  video.src=current+(dubbed?'':'-score')+'.mp4?v=2'
  video.playbackRate=speed
  video.onloadedmetadata=()=>{
    const target=pendingTime
    pendingTime=null
    if(target>0 && target<video.duration)video.currentTime=target
  }
  if(autoplay)video.play().catch(()=>{})
}
for(const el of audioChoices)el.onclick=()=>{
  if(audioMode===el.dataset.audio)return
  const position=pendingTime??(video.ended?0:video.currentTime)
  const resume=!video.paused || video.ended
  state.audio=audioMode=el.dataset.audio
  sync()
  loadClip(position,resume)
}
function play(i){
  record()
  current=i
  $('.top strong').textContent=films[i][0]
  detail(i)
  if(!dialog.open)dialog.showModal()
  loadClip(state.times[i]||0,true)
}
video.onplaying=()=>{state.history=[current,...state.history.filter(x=>x!==current)];sync()}
video.ontimeupdate=record
video.onended=record
dialog.onclose=()=>{record();video.pause();render()}
$('[data-i=close]').onclick=()=>dialog.close()
dialog.onclick=e=>{if(e.target===dialog)dialog.close()}
input.oninput=()=>{render();window.scrollTo(0,0)}
$('#logo').onclick=()=>{slide=0;go()}
$('[data-i=history]').onclick=()=>go('观看历史')
$('[data-i=save]').onclick=$('.avatar').onclick=()=>go('我的收藏')
render()
