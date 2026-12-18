const $ = id => document.getElementById(id)
const canvas = document.querySelector('canvas')
const keys = ['FX','OPT','BTC']
const fresh = () => ({FX:{lots:0,fee:0},OPT:{lots:0,fee:0},BTC:{lots:0,fee:40},shock:-5,funding:12,basis:0})
let study = fresh(), key = 'FX', revision = 0, rows, result
const fmt = (v,d=2) => Number(v).toLocaleString('fr-FR',{minimumFractionDigits:d,maximumFractionDigits:d})
const signed = v => '<span class="'+(v<0?'down':'up')+'">'+(v>0?'+':'')+fmt(v)+'</span>'
const time = date => new Date(date).toLocaleTimeString('fr-FR',{timeZone:'Europe/Paris',hour:'2-digit',minute:'2-digit'})
async function api(url,data){
  const res = await fetch(url,data && {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
  if(!res.ok) throw Error(res.status===422?'Paramètres invalides. Vérifiez les limites et les décimales.':'Erreur serveur '+res.status)
  return res.json()
}
window.onunhandledrejection = e => $('error').textContent = e.reason.message
const manifest = await api('/api/session')
const registry = await api('/registry.json')
const name = k => manifest.contracts[k][0]
const digits = k => manifest.contracts[k][3]
const commands = [...keys,...Object.keys(registry).map(id=>'HELP '+id)]
$('commands').replaceChildren(...commands.map(c=>new Option(c,c)))

function scanner(){
  const q = $('search').value.toUpperCase().trim()
  $('scanner').replaceChildren()
  for(const k of keys){
    if(!(k+' '+name(k).replace('/','')+' '+name(k)).includes(q)) continue
    const a = manifest.series[k], last = a.at(-1)[1]
    const button = document.createElement('button')
    button.className = k===key?'selected':''
    button.innerHTML = name(k)+'<span>'+fmt(last,digits(k))+'</span><small>'+k+'</small>'+signed(100*(last/a[0][1]-1)).replace('</span>',' %</span>')
    button.onclick = ()=>select(k)
    $('scanner').append(button)
  }
  if(!$('scanner').children.length) $('scanner').textContent = 'Aucun instrument · HELP + code puis Entrée'
}
$('search').oninput = scanner
document.onkeydown = e=>{
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){
    e.preventDefault()
    $('search').select()
  }
}
$('search').onkeydown = e=>{
  if(e.key==='Enter'){
    e.preventDefault()
    const id = e.target.value.trim().toUpperCase().replace(/^HELP +/,'')
    if(registry[id]){
      $('title').textContent = id+' · '+registry[id][0]
      $('help').textContent = registry[id][1]
      document.querySelector('dialog').showModal()
    }else{
      const matches = $('scanner').querySelectorAll('button')
      if(matches.length!==1) return
      matches[0].click()
    }
  }else if(e.key!=='Escape') return
  e.target.value=''
  scanner()
}

function draw(pointer){
  if(!rows) return
  const w=canvas.clientWidth,h=canvas.clientHeight,r=devicePixelRatio
  canvas.width=w*r
  canvas.height=h*r
  const ctx=canvas.getContext('2d')
  ctx.scale(r,r)
  const color=n=>getComputedStyle(document.body).getPropertyValue('--'+n)
  const prices=rows.map(a=>a[1]), lo=Math.min(...prices), hi=Math.max(...prices)
  const x=i=>8+(w-92)*i/(rows.length-1)
  const y=p=>16+(h-48)*(hi-p)/(hi-lo||1)
  ctx.font='12px monospace'
  for(let i=0;i<=4;i++){
    const p=lo+(hi-lo)*i/4
    ctx.fillStyle=color('line')
    ctx.fillRect(8,y(p),w-92,1)
    ctx.fillStyle=color('dim')
    ctx.fillText(fmt(p,digits(key)),w-78,y(p)+4)
    const j=Math.round(i*(rows.length-1)/4)
    ctx.fillText(time(rows[j][0]),Math.max(0,x(j)-16),h-6)
  }
  ctx.beginPath()
  prices.forEach((v,i)=>ctx.lineTo(x(i),y(v)))
  ctx.strokeStyle=color('accent')
  ctx.lineWidth=2
  ctx.stroke()
  ctx.lineTo(w-84,h-32)
  ctx.lineTo(8,h-32)
  const grad=ctx.createLinearGradient(0,0,0,h)
  grad.addColorStop(0,'#31cfed44')
  grad.addColorStop(1,'#31cfed00')
  ctx.fillStyle=grad
  ctx.fill()
  const i=pointer==null?rows.length-1:Math.max(0,Math.min(rows.length-1,Math.round((pointer-8)/(w-92)*(rows.length-1))))
  ctx.fillStyle=color('accent')
  ctx.fillRect(x(i),12,1,h-44)
  ctx.beginPath()
  ctx.arc(x(i),y(prices[i]),4,0,2*Math.PI)
  ctx.fill()
  $('quote').innerHTML=fmt(prices[i],digits(key))+' <small>USD · '+time(rows[i][0])+' Paris</small>'
  $('stats').innerHTML='<span>Bas '+fmt(lo,digits(key))+'</span><span>Haut '+fmt(hi,digits(key))+'</span><span>Δ '+signed(100*(prices.at(-1)/prices[0]-1))+' %</span>'
}
canvas.onpointermove=e=>draw(e.offsetX)
canvas.onpointerleave=()=>draw()
new ResizeObserver(()=>draw()).observe(canvas)
$('range').onchange=()=>{
  rows=manifest.series[key].slice(-Number($('range').value))
  draw()
}
$('theme').onclick=()=>{document.body.classList.toggle('light');draw()}

function select(k){
  key=k
  scanner()
  $('symbol').textContent=name(k)+' · '+({FX:'Bid',OPT:'Sous-jacent',BTC:'Spot'})[k]+' / 1 min'
  $('contract').textContent=manifest.contracts[k][1]
  $('asset').textContent=k
  $('crypto').hidden=k!=='BTC'
  $('fee').value=study[k].fee
  for(const id of ['shock','funding','basis']) $(id).value=study[id]
  $('range').onchange()
  update()
}
const formulas={
  FX:'(Bid final − 1,1002) × 100 000. Spread inclus. Risque de change.',
  OPT:'100 × (max(S−100,0) − max(S−110,0) − 2,50). Perte maximale 250 USD hors frais par lot.',
  BTC:'Spot − 60 000 + 60 120 − spot − base + funding. Risque de base. Liquidation non modélisée.'
}
function inputs(){
  for(const id of ['fee','shock','funding','basis','lots']){
    if(!$(id).value || !$(id).validity.valid) throw Error('Valeur invalide · '+$(id).parentNode.firstChild.textContent)
  }
  for(const id of ['shock','funding','basis']) study[id]=Number($(id).value)
  study[key].fee=Number($('fee').value)
}
async function update(){
  const rev=++revision
  $('error').textContent=''
  result=null
  $('estimate').textContent='Calcul…'
  $('impact').textContent='—'
  $('parts').textContent=''
  document.querySelector('tbody').replaceChildren()
  try { inputs() } catch (error) { $('error').textContent=error.message; $('estimate').textContent='Corrigez la saisie.'; return }
  const preview=structuredClone(study)
  preview[key].lots=Number($('lots').value)
  const [book,ticket]=await Promise.all([study,preview].map(s=>api('/api/run',s)))
  if(rev!==revision)return
  result=book
  $('estimate').innerHTML='P&L · USD '+signed(ticket[key][0].usd)+' → '+signed(ticket[key][1].usd)
  $('why').textContent=formulas[key]+' Dernier point de la séance × (1 + choc / 100), frais déduits par lot. Δ du graphique = dernier / premier − 1.'
  $('parts').textContent=ticket[key].map((r,i)=>(i?'Choc':'Initial')+' · '+r.price+' USD\n'+Object.entries(r.unit).map(([k,v])=>k+' '+v).join('\n')).join('\n\n')
  for(const k of [...keys,'total']){
    if(k!=='total'&&!study[k].lots)continue
    const tr=document.createElement('tr')
    tr.innerHTML='<td>'+(k==='total'?'Total':name(k))+'</td><td>'+(study[k]?.lots??'')+'</td>'+['usd','eur'].flatMap(c=>book[k].map(r=>'<td>'+signed(r[c])+'</td>')).join('')+'<td></td>'
    if(k!=='total'){
      const remove=document.createElement('button')
      remove.textContent='Retirer'
      remove.onclick=()=>{$('history').value='';study[k].lots=0;update()}
      tr.lastChild.append(remove)
    }
    document.querySelector('tbody').append(tr)
  }
  $('impact').innerHTML=signed((Math.round(book.total[1].eur*100)-Math.round(book.total[0].eur*100))/100)+' €'
  $('risk').textContent=keys.some(k=>study[k].lots)?'Différence de P&L du panier. Le choc concerne les trois prix de sortie.':'Panier vide · ajoutez un lot pour mesurer son risque.'
}
for(const input of document.querySelectorAll('input[type=number]'))input.oninput=()=>{ $('history').value=''; update() }
$('add').onclick=()=>{
  if(!result)return
  const n=study[key].lots+Number($('lots').value)
  if(n>1000){$('error').textContent='Maximum 1 000 lots';return}
  $('history').value='';study[key].lots=n
  update()
}
async function history(id=''){
  $('history').replaceChildren(new Option('Ouvrir une étude',''),...(await api('/api/studies')).map(i=>new Option(i,i)))
  $('history').value=id
}
$('save').onclick=async()=>{
  if(result)await history((await api('/api/studies',study)).id)
}
$('history').onchange=async e=>{
  if(!e.target.value)return
  const data=await api('/api/studies/'+e.target.value)
  if(JSON.stringify(data.manifest)!==JSON.stringify(manifest))throw Error('Version de séance incompatible')
  $('lots').value=1
  study=data.study
  select(key)
}
$('export').onclick=()=>{
  if(!result)return
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify({manifest,study,result},null,2)],{type:'application/json'}))
  a.download='tradingdeskquant.json'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
$('reset').onclick=()=>{
  study=fresh()
  $('search').value=$('history').value=''
  $('lots').value=1
  $('range').value=181
  select('FX')
}
select(key)
await history()
