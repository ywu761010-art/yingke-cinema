;(()=>{
  const avatar=document.querySelector('.avatar')
  const key='yingke-avatar-v1'
  const panel=document.createElement('dialog')
  panel.id='profile'
  panel.setAttribute('aria-labelledby','profileTitle')
  panel.innerHTML=`
    <div class="top"><h2 id="profileTitle">更换头像</h2><button aria-label="关闭头像设置" class="exit">${icon('close')}</button></div>
    <canvas width="384" height="384" tabindex="0" aria-label="头像预览，可拖动或用方向键调整位置"></canvas>
    <p>拖动图片调整位置</p>
    <label class="zoom">缩放<input type="range" min="1" max="4" step="0.01" value="1"></label>
    <div class="faces" role="group" aria-label="精选头像"></div>
    <input hidden type="file" accept="image/jpeg,image/png,image/webp">
    <div class="choices">
    <button class="upload"><svg viewBox="0 0 24 24"><path d="M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5"/></svg>选择本地图片</button>
    <button class="reset">恢复默认</button></div>
    <p>仅保存在当前浏览器，图片不会上传</p>
    <p class="err" role="alert"></p>
    <div class="actions"><button class="cancel">取消</button><button class="apply">保存头像</button></div>`
  document.body.append(panel)
  const get=s=>panel.querySelector(s)
  const canvas=get('canvas'),ctx=canvas.getContext('2d'),side=canvas.width
  const slider=get('[type=range]'),file=get('[type=file]'),apply=get('.apply'),err=get('.err')
  const presets=[2,9,0,1,6,5]
  const fallback='2.webp'
  let saved=localStorage.getItem(key)||fallback
  let image,dx,dy,drag,selected,request=0,original=true
  function show(){avatar.style.backgroundImage='url("'+saved+'")'}
  show()
  function draw(){
    if(!image)return
    const scale=side/Math.min(image.width,image.height)*Number(slider.value)
    const w=image.width*scale,h=image.height*scale
    const bound=(v,size)=>Math.max((side-size)/2,Math.min((size-side)/2,v))
    dx=bound(dx,w);dy=bound(dy,h)
    ctx.fillStyle='#273143';ctx.fillRect(0,0,side,side)
    ctx.imageSmoothingQuality='high'
    ctx.drawImage(image,(side-w)/2+dx,(side-h)/2+dy,w,h)
  }
  async function load(src,preset=null){
    const seq=++request
    apply.disabled=true;err.textContent=''
    try{
      const next=new Image()
      next.src=src
      await next.decode()
      if(seq!==request)return
      image=next;selected=preset;slider.value=1;dx=dy=0;original=true
      if(preset===2)dy=.04*side*(image.height/image.width-1)
      if(preset===0)dx=-.23*side*image.width/image.height
      get('.faces').querySelectorAll('button').forEach((el,k)=>el.setAttribute('aria-pressed',String(presets[k]===preset)))
      draw()
    }catch{
      if(seq===request)err.textContent='无法读取图片，请换一张 JPG、PNG 或 WebP 图片。'
    }finally{
      if(src.startsWith('blob:'))URL.revokeObjectURL(src)
      if(seq===request)apply.disabled=!image
    }
  }
  for(const i of presets){
    const b=document.createElement('button')
    b.title=films[i][0];b.setAttribute('aria-label',b.title)
    b.style.backgroundImage='url('+i+'.webp)'
    if(i===0)b.style.backgroundPosition='84% center'
    b.onclick=()=>load(i+'.webp',i)
    get('.faces').append(b)
  }
  avatar.onclick=()=>{
    panel.showModal()
    image=null;ctx.clearRect(0,0,side,side)
    load(saved,saved===fallback?2:null)
  }
  get('.upload').onclick=()=>file.click()
  file.onchange=()=>{
    const f=file.files[0];file.value=''
    if(!f)return
    if(!['image/jpeg','image/png','image/webp'].includes(f.type)||f.size>15*1024*1024){
      err.textContent='请选择不超过 15 MB 的 JPG、PNG 或 WebP 图片。';return
    }
    load(URL.createObjectURL(f))
  }
  slider.oninput=()=>{original=false;draw()}
  canvas.onpointerdown=e=>{
    if(!image)return
    canvas.setPointerCapture(e.pointerId)
    drag={x:e.clientX,y:e.clientY,dx,dy,id:e.pointerId}
  }
  canvas.onpointermove=e=>{
    if(drag?.id!==e.pointerId)return
    const ratio=side/canvas.clientWidth
    dx=drag.dx+(e.clientX-drag.x)*ratio
    dy=drag.dy+(e.clientY-drag.y)*ratio
    original=false;draw()
  }
  canvas.onlostpointercapture=()=>drag=null
  canvas.onkeydown=e=>{
    const m={ArrowLeft:[-8,0],ArrowRight:[8,0],ArrowUp:[0,-8],ArrowDown:[0,8]}[e.key]
    if(m&&image){e.preventDefault();dx+=m[0];dy+=m[1];original=false;draw()}
  }
  get('.reset').onclick=()=>load(fallback,2)
  get('.exit').onclick=get('.cancel').onclick=()=>panel.close()
  panel.onclick=e=>{if(e.target===panel)panel.close()}
  panel.onclose=()=>{request++;image=null;drag=null}
  apply.onclick=()=>{
    try{
      const value=original&&selected===2?fallback:canvas.toDataURL('image/jpeg',.91)
      if(value===fallback)localStorage.removeItem(key)
      else localStorage.setItem(key,value)
      saved=value;show();panel.close()
    }catch{err.textContent='浏览器存储空间不足或不可用，头像未保存。'}
  }
})()
