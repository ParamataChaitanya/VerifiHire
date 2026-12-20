export default function(component) {
 const {parentElement:root,data}=component, $=id=>root.querySelector('#'+id);
 const box=$('editor'), area=$('message');
 if(!box) return;
 if(!box.ui){
  const u=box.ui={busy:false,file:null,kind:'',draft:'',pending:null,reported:false};
  const icons={
   plus:'M12 4v16M4 12h16', tools:'M3 7h5m4 0h9M3 17h10m4 0h4M8 4v6m9 4v6',
   mic:'M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0ZM5 10v2a7 7 0 0 0 14 0v-2M12 19v3',
   send:'M12 20V4M5 11l7-7 7 7',remove:'M6 6l12 12M6 18L18 6',
   document:'M5 2h9l5 5v15H5ZM14 2v6h5M9 12h6M9 16h5',
   image:'M3 4h18v16H3ZM3 17l6-6 5 5 3-3 4 4M15 8a1 1 0 1 0 2 0a1 1 0 1 0-2 0',
   video:'M2 6h13v12H2ZM15 10l7-4v12l-7-4',
   audio:'M3 10v4m4-8v12m5-16v20m5-15v10m4-7v4'
  };
  const svg=(key,n)=>'<svg aria-hidden="true" width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="'+icons[key]+'"/></svg>';
  for(const k of ['plus','tools','mic','send','remove']) $(k).insertAdjacentHTML('afterbegin',svg(k,k==='tools'?17:21));
  const accept={document:'.txt,.md,.pdf,.doc,.docx',image:'.png,.jpeg,.jpg',video:'.mp4,.webm,.mov',audio:'.wav,.mp3,.m4a,.ogg'};
  function note(t){$('notice').textContent=t;$('notice').hidden=!t}
  function link(){return !u.file && ($('url').checked||/^https?:\/\/\S+$/i.test(area.value.trim()))}
  function update(){
   area.style.height='auto'; area.style.height=area.scrollHeight+'px';
   $('review').hidden=!u.review;
   $('permission').hidden=$('extract').hidden=!(u.kind==='audio'&&!u.review&&!u.blocked);
   $('extract').disabled=u.busy||!$('consent').checked;
   $('url').disabled=!!u.file;
   $('website').disabled=link();
   $('hint').textContent=u.busy?'Working…':link()?'Link':$('live').checked?'Live':'';
   $('send').disabled=!!(u.busy||u.blocked||!area.value.trim()||(u.review&&!$('checked').checked)||(u.kind==='audio'&&!u.review));
   area.readOnly=u.busy; $('remove').disabled=u.busy;
   for(const i of ['plus','tools','mic'])$(i).disabled=u.busy;
   area.placeholder=$('url').checked?'Paste an https:// link…':'Paste an offer, email or link…';
  }
  function edit(){
   if(u.reported){u.reported=false;u.fire('clear',true);note('')}
   $('checked').checked=false;update();
  }
  function reset(){
   if(u.file)area.value=u.draft;
   u.file=null;u.review=false;u.blocked=false;u.kind='';$('file').hidden=true;
   $('checked').checked=$('consent').checked=false;note('');edit()
  }
  function run(payload){
   u.pending=crypto.randomUUID();u.busy=true;update();
   u.fire('action',{...payload,id:u.pending});
  }
  function extract(){
   const f=u.file;
   if(!f||u.busy||(u.kind==='audio'&&!$('consent').checked))return;
   const reader=new FileReader();
   reader.onerror=()=>{u.busy=false;note('Cannot read this file. Try another.');update()};
   reader.onload=()=>run({op:u.kind,name:f.name,mime:f.type,bytes:reader.result.split(',')[1],consent:$('consent').checked});
   u.busy=true;note(u.kind==='image'?'Reading image locally…':'Transcribing locally…');update();
   reader.readAsDataURL(f);
  }
  async function attach(kind,f){
   if(!f)return;
   reset();u.file=f;u.kind=kind;u.draft=area.value;
   $('url').checked=false;$('file').hidden=false;$('filename').textContent=f.name;
   const ext=f.name.split('.').pop().toLowerCase();
   function block(msg){u.blocked=true;note(msg+' Remove the attachment to continue.');update()}
   if(!accept[kind].split(',').includes('.'+ext))return block('Unsupported file type.');
   if(kind==='video')return block('Video verification is unavailable. This file stays in your browser.');
   if(kind==='document'&&!['txt','md'].includes(ext))return block('PDF and Word processing is unavailable. Paste the text or use TXT or Markdown.');
   if(!f.size||f.size>5242880)return block('Choose a nonempty file up to 5 MiB.');
   if(kind==='document'){
    try{
     const text=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());
     if(u.file!==f)return;
     if(!text.trim()||text.includes('\0')||text.length+u.draft.length+2>30000) return block('Use readable text up to 30,000 characters including your message.');
     area.value=[u.draft,text].filter(Boolean).join('\n\n');note('Document added as editable text.');update();
    }catch{if(u.file===f)block('Choose a UTF-8 text file.')}
   }else if(kind==='image')extract();
   else {note('Audio · auto-detect when multilingual weights are installed · up to 3 minutes. No live microphone recording.');update()}
  }
  function choose(kind){
   const pick=document.createElement('input');pick.type='file';pick.accept=accept[kind];
   pick.onchange=()=>attach(kind,pick.files[0]);pick.click();
  }
  for(const b of root.querySelectorAll('[data-kind]')){
   b.insertAdjacentHTML('afterbegin',svg(b.dataset.kind,19));
   b.onclick=()=>{$('attachments').hidePopover();choose(b.dataset.kind)};
  }
  for(const [id,panel] of [['plus','attachments'],['tools','options']]){
   const btn=$(id),p=$(panel);
   function position(){
    const r=box.getBoundingClientRect(), anchor=btn.getBoundingClientRect();
    const bottom=r.top>220?r.top-10:anchor.top-8;
    p.style.maxHeight=Math.max(100,bottom-10)+'px';
    p.style.left=Math.max(12,Math.min(anchor.left,innerWidth-p.offsetWidth-12))+'px';
    p.style.bottom=innerHeight-bottom+'px';
   }
   p.ontoggle=()=>btn.setAttribute('aria-expanded',p.matches(':popover-open'));
   btn.onclick=()=>{if(p.matches(':popover-open'))return p.hidePopover();
    if(btn.getBoundingClientRect().top<225)box.scrollIntoView({block:'end'});
    p.showPopover();position();p.querySelector('button,input:not(:disabled)')?.focus({preventScroll:true});
   };
   const move=()=>{if(p.matches(':popover-open'))position()};
   window.addEventListener('resize',move);document.addEventListener('scroll',move,true);
   (u.cleanup??=[]).push(()=>{window.removeEventListener('resize',move);document.removeEventListener('scroll',move,true)});
  }
  $('done').onclick=()=>$('options').hidePopover();
  $('mic').onclick=()=>choose('audio');$('remove').onclick=reset;$('extract').onclick=extract;
  $('consent').onchange=update;$('checked').onchange=update;area.oninput=edit;
  for(const i of root.querySelectorAll('#options input'))i.oninput=edit;
  $('send').onclick=()=>{
   if($('send').disabled)return;
   if(link()&&!/^https?:\/\/\S+$/i.test(area.value.trim())){note('Enter one full HTTP or HTTPS address.');return}
   run({op:'submit',mode:link()?2:u.kind==='image'?1:u.kind==='audio'?3:0,text:area.value.trim(),
    reviewed:$('checked').checked,live:$('live').checked,company:$('company').value,email:$('email').value,
    website:link()?'':$('website').value,salary:$('salary').value});
  };
  area.onkeydown=e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();$('send').click()}};
  u.receive=d=>{
   if(!u.pending||d.id!==u.pending)return;
   u.pending=null;u.busy=false;
   if(d.error){note(d.error);if(u.kind==='image'&&!u.review)u.blocked=true}
   else if(d.preview){
    u.review=true;
    area.value=[area.value,d.preview.text].filter(Boolean).join('\n\n');
    note([d.preview.engine,...d.preview.warnings].join(' · '));$('checked').checked=false;
   }else {u.reported=true;note('Assessment complete. Review the results below.')}
   update()
  };
  update()
 }
 box.ui.fire=component.setTriggerValue;
 box.ui.receive(data||{});
 return ()=>{for(const fn of box.ui.cleanup||[])fn()};
}
