// Optional headless JS test, using a real Canvas without a browser shell.
const {createCanvas,Path2D}=require('@napi-rs/canvas')
const fs=require('fs')
const page=fs.readFileSync('Trace-Atlas.html','utf8')
const els=new Map()
const document={createElement(){return {}},getElementById(id){
 if(!els.has(id)) els.set(id,id==='frame'?createCanvas(2,2):{style:{},value:0,append(){}})
 return els.get(id)
}}
const code=page.split('<script>')[1].split('</script>')[0]
const test=`
for(let j=0;j<tracks.length;j++){
  load(j)
  if(pos!==0)throw Error('not at start')
  $('next').onclick()
  if(pos!==1)throw Error('step failed')
  seek(states.length-1)
  if(inv[pos]!==0)throw Error('inversions')
  if(tr.fn!=='stalin'&&states[pos].length!==N)throw Error('loss')
  step(-1)
  if(pos!==states.length-2)throw Error('back')
}
console.log(tracks.length,'replays PASS')
load(46);seek(5)
if(process.argv[2]) fs.writeFileSync(process.argv[2],canvas.toBuffer('image/png'))
console.log($('stats').textContent,$('detail').textContent)
`
eval(code+test)
