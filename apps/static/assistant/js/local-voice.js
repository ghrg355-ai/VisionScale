"use strict";
(() => {
 const el=id=>document.getElementById('local-voice'+(id?'-'+id:''));
 const panel=el(''), toggle=el('toggle'), start=el('start'), stopButton=el('stop');
 const language=el('language'), composer=document.getElementById('prompt');
 if(!panel||!toggle||!composer)return;
 const say=message=>el('status').textContent=message;
 let generation=0,recognition=null,playing=false,timer=null;
 function controls(){stopButton.disabled=!(recognition||playing||timer);start.disabled=!!(recognition||timer)}
 function stop(message){
  const old=recognition;
  generation++;recognition=null;playing=false;
  if(timer){clearTimeout(timer);timer=null}
  if(old)try{old.abort()}catch{}
  window.speechSynthesis?.cancel();
  controls();
  if(message)say(message);
 }
 function reveal(){
  panel.hidden=false;
  toggle.setAttribute('aria-expanded','true');
 }
 toggle.onclick=()=>{
  if(panel.hidden){reveal();say('Microphone off. Playback uses only local voices.')}
  else {stop();panel.hidden=true;toggle.setAttribute('aria-expanded','false')}
 };
 stopButton.onclick=()=>stop('Voice stopped.');
 language.onchange=()=>stop('Language changed. Microphone off.');
 start.onclick=async()=>{
  stop();
  const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!window.isSecureContext||!Speech||typeof Speech.available!=='function'){
   say('On-device dictation is unavailable in this browser. You can still type.');return;
  }
  const token=generation;
  const lang=language.value;
  const rec=new Speech();
  if(!('processLocally' in rec)){say('This browser does not support local dictation.');return}
  rec.processLocally=true;
  if(rec.processLocally!==true){say('Could not require local processing.');return}
  rec.lang=lang;
  rec.maxAlternatives=1;
  rec.continuous=false;
  rec.interimResults=false;
  recognition=rec;
  controls();say('Checking the installed language pack…');
  try{
   const available=await Speech.available({langs:[lang],processLocally:true});
   if(token!==generation)return;
   if(available!=='available'){stop('No on-device dictation pack for this language. Use text or install the pack in your browser.');return}
   rec.onstart=()=>{if(token===generation)say('Listening on this device…')};
   let received=false;
   rec.onresult=event=>{
    if(token!==generation)return;
    const transcript=Array.from(event.results).filter(item=>item.isFinal).map(item=>item[0]?.transcript||'').join(' ').trim();
    if(!transcript)return;
    const before=composer.value;
    const room=composer.maxLength>0?composer.maxLength:2000;
    composer.value=(before+(before.trim()?' ':'')+transcript).slice(0,room);
    composer.dispatchEvent(new Event('input',{bubbles:true}));
    received=true;say('Draft ready. Review it before sending.');
   };
   rec.onerror=()=>{if(token===generation)stop('Dictation did not start or could not hear you. Check microphone permission.')};
   rec.onend=()=>{if(token!==generation)return;recognition=null;clearTimeout(timer);timer=null;controls();if(!received)say('Microphone off. No words detected.')};
   rec.start();
   timer=setTimeout(()=>{if(token===generation)stop('Microphone stopped after 20 seconds.')},20000);
  }catch{if(token===generation)stop('Local dictation is unavailable. You can still type.')}
 };
 function speak(text){
  reveal();
  stop();
  const lang=language.value.toLowerCase();
  const synth=window.speechSynthesis;
  const match=synth?.getVoices().filter(v=>v.localService===true)||[];
  const voice=match.find(v=>v.lang.toLowerCase()===lang)||match.find(v=>v.lang.toLowerCase().split('-')[0]===lang.split('-')[0]);
  if(!voice||!window.SpeechSynthesisUtterance){say('No local playback voice for this language. The reply is still available as text.');return}
  const message=text.trim().slice(0,1600);
  if(!message)return;
  const u=new SpeechSynthesisUtterance(message);
  u.voice=voice;u.lang=voice.lang;
  const token=generation;
  playing=true;controls();say(text.trim().length>1600?'Reading the first part using a local voice…':'Reading a reply using a local voice…');
  u.onend=()=>{if(token===generation)stop('Playback finished.')};
  u.onerror=()=>{if(token===generation)stop('Local playback could not start.')};
  synth.speak(u);
 }
 window.visionLocalVoice=Object.freeze({speak,stop});
 window.addEventListener('pagehide',()=>stop());
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
 document.getElementById('composer')?.addEventListener('submit',()=>stop(),true);
})();
