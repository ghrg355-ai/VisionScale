"use strict";
(() => {
 const el=id=>document.getElementById('camera-'+id);
 const panel=el('panel'),toggle=el('toggle'),video=el('video'),canvas=el('photo');
 const start=el('start'),capture=el('capture'),cancel=el('cancel'),attach=el('attach'),facing=el('facing');
 const bridge=window.visionCameraBridge;
 if(!panel||!toggle||!bridge)return;
 let stream=null,photo=null,chat=null,sequence=0,pending=false,timer=null,uploading=false;
 const status=text=>el('status').textContent=text;
 const kill=source=>source?.getTracks().forEach(track=>track.stop());
 function controls(){
   start.disabled=Boolean(stream||pending||uploading);
   capture.disabled=!stream||video.readyState<2||!video.videoWidth;
   cancel.disabled=!(stream||pending||photo)||uploading;
   attach.disabled=!photo||uploading;
   facing.disabled=Boolean(stream||pending||uploading);
 }
 function stopLive(){
   const source=stream;stream=null;kill(source);
   video.srcObject=null;video.hidden=true;
   if(timer!==null){clearTimeout(timer);timer=null}
 }
 function stop(message='Camera off.'){
   sequence++;stopLive();pending=false;photo=null;chat=null;canvas.hidden=true;canvas.width=0;canvas.height=0;controls();status(message);
 }
 toggle.onclick=()=>{
  if(!panel.hidden){stop();panel.hidden=true;toggle.setAttribute('aria-expanded','false');return}
  panel.hidden=false;toggle.setAttribute('aria-expanded','true');status('Camera off. Select Start camera when ready.');
 };
 start.onclick=async()=>{
   stop();
   const id=bridge.currentConversation();
   if(!id){status('Choose a conversation first.');return}
   if(!window.isSecureContext||!navigator.mediaDevices?.getUserMedia){
     status('Camera unavailable here. Use a secure browser or attach an existing photo.');return;
   }
   const token=sequence;pending=true;chat=id;controls();status('Waiting for camera permission…');
   try{
     const source=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:facing.value}},audio:false});
     if(token!==sequence||chat!==bridge.currentConversation()||document.hidden){kill(source);return}
     stream=source;pending=false;
     for(const track of stream.getVideoTracks())track.addEventListener('ended',()=>{if(stream===source)stop('The camera stopped or permission was removed.')});
     video.srcObject=stream;video.hidden=false;controls();
     timer=setTimeout(()=>{if(stream===source)stop('Camera stopped after 45 seconds.')},45000);
     await video.play();
     if(token!==sequence)return;
     controls();status('Camera on. Take a photo when ready.');
   }catch(error){
     if(token!==sequence)return;
     stop(error.name==='NotAllowedError'?'Camera access was not granted. You can attach a photo instead.':'Could not start a camera. You can attach a photo instead.');
   }
 };
 video.addEventListener('loadeddata',controls);
 capture.onclick=()=>{
   if(!stream||!video.videoWidth||!video.videoHeight)return;
   const token=sequence;
   const scale=Math.min(1,1280/Math.max(video.videoWidth,video.videoHeight));
   canvas.width=Math.max(1,Math.round(video.videoWidth*scale));
   canvas.height=Math.max(1,Math.round(video.videoHeight*scale));
   try{
     const context=canvas.getContext('2d');if(!context)throw Error();
     context.drawImage(video,0,0,canvas.width,canvas.height);
     stopLive();pending=true;controls();
     canvas.toBlob(blob=>{
        if(token!==sequence)return;
        pending=false;
        if(!blob||blob.type!=='image/jpeg'){stop('Could not create a JPEG photo.');return}
        photo=new File([blob],'camera-photo.jpg',{type:'image/jpeg'});
        canvas.hidden=false;controls();status('Photo ready. Camera off. Nothing has been attached.');
     },'image/jpeg',.86);
   }catch{stop('Could not create a photo.')}
 };
 cancel.onclick=()=>stop('Camera off. Preview discarded.');
 attach.onclick=async()=>{
   if(!photo||chat!==bridge.currentConversation()||uploading)return;
   const id=chat,file=photo,token=sequence;uploading=true;controls();
   try{
     await bridge.attach(file,id);
     if(token===sequence)stop('Photo attached to this chat. It is not sent to an AI automatically.');
   }catch(error){if(token===sequence)status(error.message||'Could not attach the photo.')}
   finally{uploading=false;controls()}
 };
 window.visionCamera=Object.freeze({stop});
 window.addEventListener('pagehide',()=>stop());
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
 controls();
})();
