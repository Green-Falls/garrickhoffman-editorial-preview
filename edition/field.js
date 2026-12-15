// The production Formspree handler stays in charge when configured.
for (const form of document.querySelectorAll('form[data-delivery="draft"]')) {
  const email=form.closest('.inquiry').querySelector('a[href^="mailto"]').href.slice(7);
  form.querySelector('.draft-actions').hidden=false;
  const status=form.querySelector('[data-form-status]');
  const backup=form.querySelector('[data-note]');
  const say=text=>{status.hidden=false;status.textContent=text;};
  function draft(){
    const fields=new FormData(form);
    const topic=fields.get('Work')||'Photography';
    const subject=topic==='Something else'?'Photography inquiry':topic+' inquiry';
    const line=(k,label)=>fields.get(k)?label+': '+fields.get(k):'';
    const body=['Hi Garrick,','',String(fields.get('message')||'').trim(),'',
      ...[line('Wedding date','Date'),line('Venue','Location'),line('name','From'),line('email','Email'),line('Phone','Phone')].filter(Boolean)].join('\n');
    backup.value=body;
    return {body,url:'mailto:'+email+'?subject='+encodeURIComponent(subject)+'&body='+encodeURIComponent(body)};
  }
  function manual(){
    backup.hidden=false;backup.focus();backup.select();
    say('Copy the selected note into an email to '+email+'.');
  }
  form.addEventListener('submit',event=>{
    event.preventDefault();event.stopImmediatePropagation();
    if(form.elements._gotcha.value)return;
    const {url}=draft();
    if(url.length>1900)return manual();
    say('Send the draft from your email app. If it didn’t open, choose Copy note.');
    location.href=url;
  },true);
  form.querySelector('[data-copy-note]').addEventListener('click',async()=>{
    const {body}=draft();
    try{await navigator.clipboard.writeText(body);say('Note copied. Paste it into an email to '+email+'.')}
    catch{manual()}
  });
  form.addEventListener('input',()=>{backup.hidden=true;status.hidden=true;});
}
if (!matchMedia('(prefers-reduced-motion: reduce)').matches && 'IntersectionObserver' in window) {
  const watcher=new IntersectionObserver(entries=>{
    for(const item of entries)if(item.isIntersecting){
      watcher.unobserve(item.target);
      item.target.classList.add('field-visible');
    }
  },{threshold:0.06});
  document.querySelectorAll('.field-text,.field-pair,.wd-copy,.field-band>.field-shell>.frame').forEach(el=>watcher.observe(el));
}
