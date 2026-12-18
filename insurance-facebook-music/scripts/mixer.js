'use strict';
const $ = id => document.getElementById(id);
const video = document.querySelector('video');
const tracks = [...document.querySelectorAll('.track')];
const slider = $('level'), save = $('save'), statusBox = $('status');
let selected = tracks[0], lastSong = selected, context, gain, source;
let revision = 0, busy = false;
const buffers = new Map();

// Local file pages cannot fetch other files. Each generated sidecar supplies
// just one payload to its own script element, even with concurrent requests.
function receive(data) { document.currentScript.accept(data); }
function load(name) {
  return new Promise((resolve,reject)=>{
    const tag = document.createElement('script');
    tag.src = '_music/'+name+'.js';
    tag.accept = resolve;
    tag.onerror = ()=>{tag.remove();reject(Error('ไม่พบข้อมูลเพลง กรุณาเก็บโฟลเดอร์ _music ไว้ข้างหน้าเลือกเพลง'));};
    tag.onload = ()=>tag.remove();
    document.head.append(tag);
  });
}
function binary(data) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(data);
  const s=atob(data), bytes=new Uint8Array(s.length);
  for(let i=0;i<s.length;i++) bytes[i]=s.charCodeAt(i);
  return bytes;
}
function unlock() {
  if (!context) {
    context = new AudioContext({sampleRate:48000});
    gain=context.createGain();
    gain.connect(context.destination);
    volume();
  }
  if(context.state==='suspended') context.resume();
}
function sound(name) {
  if(!buffers.has(name)){
    buffers.set(name, load(name).then(data=>context.decodeAudioData(binary(data).buffer))
      .catch(e=>{buffers.delete(name);throw e;}));
  }
  return buffers.get(name);
}
function volume(){
  if(gain) gain.gain.setTargetAtTime(video.muted?0:video.volume*Number(slider.value)/100,context.currentTime,.012);
}
function stop(){
  ++revision;
  if(source){source.stop();source.disconnect();source=null;}
}
function error(e){statusBox.textContent=e.message||'อ่านเสียงไม่สำเร็จ ลองเปิดด้วย Chrome หรือ Edge';}
async function sync(){
  stop();
  const style=selected.dataset.style, id=revision;
  if(!style||video.paused||video.ended||video.seeking||video.readyState<2) return;
  try{
    unlock();
    const buffer=await sound(style);
    if(id!==revision || video.currentTime>=buffer.duration)return;
    source=context.createBufferSource();
    source.buffer=buffer;
    source.playbackRate.value=video.playbackRate;
    source.connect(gain);
    source.start(0,video.currentTime);
  }catch(e){error(e);}
}
function refresh(){
  tracks.forEach(b=>b.setAttribute('aria-pressed',String(b===selected)));
  const value=selected.id==='dry'?0:Number(slider.value);
  $('percent').textContent=value+'%';
  slider.setAttribute('aria-valuetext',value+' เปอร์เซ็นต์');
  if(!busy) save.textContent=value?'บันทึกคลิปพร้อมเพลง '+value+'% ↓':'บันทึกคลิปปิดเพลง ↓';
  volume();
}
function changeLevel(){
  if(selected.id==='dry'){selected=lastSong;sync();}
  refresh();
  statusBox.textContent='ปรับเฉพาะเพลง เสียงพูดและเสียงประกอบยังคงเดิม';
}
slider.oninput=changeLevel;
$('reset').onclick=()=>{slider.value=100;changeLevel();};
tracks.forEach(button=>button.onclick=()=>{
  unlock();
  if(button.id==='dry'){
    if(selected.id!=='dry')lastSong.dataset.level=slider.value;
    slider.value=0;
  }else{
    if(selected.id==='dry')slider.value=lastSong.dataset.level||100;
    lastSong=button;
  }
  selected=button;
  refresh();
  statusBox.textContent=button.id==='dry'?'กำลังเทียบกับต้นฉบับ':'เลื่อนเพื่อปรับความดังเพลงได้เลย';
  if(video.paused)video.play().catch(error);
  else sync();
});
for(const event of ['playing','seeked','ratechange']) video.addEventListener(event,sync);
for(const event of ['pause','waiting','seeking','ended']) video.addEventListener(event,stop);
video.addEventListener('volumechange',volume);
video.addEventListener('error',()=>error(Error('เปิดคลิปต้นฉบับไม่ได้ ตรวจว่าไฟล์ยังอยู่ที่เดิม')));
refresh();

// Encode only the new stereo audio. Keep the original picture track and
// FFmpeg's duration, edit list and AAC configuration from the silent template.
async function encode(meta, voice, music, amount){
  const config={codec:'mp4a.40.2',sampleRate:48000,numberOfChannels:2,bitrate:192000};
  if(!window.AudioEncoder||!(await AudioEncoder.isConfigSupported(config)).supported)
    throw Error('เครื่องนี้บันทึกเสียงแบบ AAC ไม่ได้ ลองเปิดใน Edge หรือ Chrome บน Windows');
  const samples=Math.round(meta.seconds*48000), packets=[];
  let failure;
  const encoder=new AudioEncoder({
    output(chunk){const bytes=new Uint8Array(chunk.byteLength);chunk.copyTo(bytes);packets.push(bytes);},
    error(e){failure=e;}
  });
  encoder.configure(config);
  const channels=b=>b?[b.getChannelData(0),b.getChannelData(1)]:[[],[]];
  const dry=channels(voice), wet=channels(music);
  try{
    // Match the template edit list, which skips the first AAC frame on Windows.
    for(let i=-1024;i<samples+3072;i+=1024){
      const data=new Float32Array(2048);
      for(let j=0;j<1024&&i+j<samples;j++){
        for(let c=0;c<2;c++){
          const v=dry[c][i+j]||0, m=(wet[c][i+j]||0)*amount;
          // Reduce only the music when a loud transient leaves little headroom.
          data[2*j+c]=Math.max(-1,Math.min(1,v+Math.max(Math.min(0,-.94-v),Math.min(Math.max(0,.94-v),m))));
        }
      }
      const frame=new AudioData({format:'f32',sampleRate:48000,numberOfChannels:2,
        numberOfFrames:1024,timestamp:Math.round((i+1024)*1e6/48000),data});
      encoder.encode(frame);frame.close();
      if(encoder.encodeQueueSize>48){
        await new Promise(resolve=>{encoder.ondequeue=resolve;setTimeout(resolve,20);});
        if(failure)throw failure;
      }
    }
    await encoder.flush();
    if(failure)throw failure;
  }finally{if(encoder.state!=='closed')encoder.close();}
  if(packets.length<meta.count)throw Error('บันทึกเสียงไม่ครบ กรุณาลองอีกครั้ง');
  return packets.slice(0,meta.count);
}
async function mux(meta, packets){
  const parts=[];
  let size=0;
  for(let i=0;i<meta.parts;i++){
    const block=binary(await load('video-'+i));
    size+=block.length;parts.push(block);
  }
  const header=new DataView(parts[0].buffer);
  const audio=new Blob(packets);
  const mdat=new Uint8Array([0,0,0,0,109,100,97,116]);
  new DataView(mdat.buffer).setUint32(0,audio.size+8);
  let offset=size+8, index=0;
  if(offset+audio.size>=2**32)throw Error('คลิปใหญ่เกินไป');
  meta.chunks.forEach((count,k)=>{
    header.setUint32(meta.offsets+4*k,offset);
    for(let i=0;i<count;i++){
      const n=packets[index].length;
      header.setUint32(meta.sizes+4*index,n);
      offset+=n;index++;
    }
  });
  return new Blob([...parts,mdat,audio],{type:'video/mp4'});
}
save.onclick=async()=>{
  if(busy)return;
  const button=selected, level=Number(slider.value);
  const name=decodeURIComponent((button.id==='dry'?lastSong:button).dataset.src)
    .replace(/^FB-[a-z]+-\d+-/,'FB-'+(level?button.dataset.style:'original')+'-'+level+'-');
  busy=true;[save,slider,$('reset'),...tracks].forEach(el=>el.disabled=true);
  save.textContent='กำลังบันทึก…';
  statusBox.textContent='กำลังผสมเพลงกับเสียงเดิมในเครื่อง';
  try{
    unlock();
    const link=document.createElement('a');
    const [meta,voice,music]=await Promise.all([load('timing'),hasAudio?sound('voice'):null,level?sound(button.dataset.style):null]);
    const packets=await encode(meta,voice,music,level/100);
    const file=await mux(meta,packets);
    link.href=URL.createObjectURL(file);
    setTimeout(()=>URL.revokeObjectURL(link.href),60000);
    link.download=name;
    document.body.append(link);link.click();link.remove();
    statusBox.textContent='ส่งไปที่รายการดาวน์โหลดแล้ว · '+name;
  }catch(e){error(e);}
  finally{busy=false;[save,slider,$('reset'),...tracks].forEach(el=>el.disabled=false);refresh();}
};
