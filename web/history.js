const $=id=>document.getElementById(id)
const cursor=$('cursor')
let data,timer
function pause(){
  clearInterval(timer)
  timer=null
  $('play').textContent='Lecture'
}
function render(){
  const n=Number(cursor.value)
  $('summary').textContent=(data.quotes?'Simulation':'Clôtures seules · simulation indisponible')+' · '+(n+1)+' / '+data.rows.length
  const body=document.querySelector('tbody')
  body.replaceChildren()
  for(const row of data.rows.slice(Math.max(0,n-11),n+1)){
    const tr=body.insertRow()
    for(const value of [row.utc,row.price,...(data.quotes?[row.trade,row.execution,row.position,row.cash,row.pnl]:Array(5).fill(null))])
      tr.insertCell().textContent=value??'—'
  }
  $('prev').disabled=n===0
  $('next').disabled=n===data.rows.length-1
  if($('next').disabled)pause()
}
function reset(){
  pause()
  $('report').hidden=true
  $('error').textContent=''
}
$('file').onchange=$('cost').oninput=reset
$('run').onclick=async()=>{
  reset()
  const file=$('file').files[0]
  try{
    $('run').disabled=$('file').disabled=$('cost').disabled=true
    if(file?.size>500000)throw Error('Fichier trop volumineux')
    const csv=file?await file.text():await (await fetch('/example.csv')).text()
    const res=await fetch('/api/replay',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({csv,fee:$('cost').value})})
    data=await res.json()
    if(!res.ok)throw Error(typeof data.detail==='string'?data.detail:'Vérifiez les frais ou la taille du CSV')
    $('hash').textContent=(file?file.name:'Exemple synthétique')+' · SHA-256 '+data.sha256
    $('hash').style.overflowWrap='anywhere'
    cursor.max=data.rows.length-1
    cursor.value=0
    $('report').hidden=false
    render()
  }catch(e){$('error').textContent=e.message}
  finally{$('run').disabled=$('file').disabled=$('cost').disabled=false}
}
cursor.oninput=render
$('prev').onclick=()=>{cursor.stepDown();render()}
$('next').onclick=()=>{cursor.stepUp();render()}
$('play').onclick=()=>{
  if(timer)return pause()
  if($('next').disabled)cursor.value=0
  render()
  if(!$('next').disabled){
    timer=setInterval($('next').onclick,500)
    $('play').textContent='Pause'
  }
}
