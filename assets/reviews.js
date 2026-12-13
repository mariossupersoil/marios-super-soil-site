(function(){
  'use strict';
  var sec=document.getElementById('reviews'); if(!sec) return;
  var slug=sec.getAttribute('data-slug'), $=function(id){return document.getElementById(id);};
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
  function stars(n){return '★★★★★'.slice(0,n)+'☆☆☆☆☆'.slice(0,5-n);}
  function fmt(d){var p=d.split('-');if(p.length<3){return p.length===2?new Date(+p[0],+p[1]-1,1).toLocaleDateString('en-CA',{year:'numeric',month:'long'}):p[0];}return new Date(+p[0],+p[1]-1,+p[2]).toLocaleDateString('en-CA',{year:'numeric',month:'long',day:'numeric'});}
  var offer=null;
  fetch('/api/reviews.php?slug='+encodeURIComponent(slug),{cache:'no-cache'}).then(function(r){return r.json();}).then(function(j){
    var list=$('rv-list'), sum=$('rv-summary'), rs=j.reviews||[]; offer=j.reward||null;
    if(!rs.length){sum.textContent='No reviews yet. Be the first to share how it worked in your garden.';return;}
    var avg=rs.reduce(function(a,r){return a+r.rating;},0)/rs.length;
    sum.textContent=''; sum.appendChild(el('span','rv-stars',stars(Math.round(avg)))); sum.appendChild(document.createTextNode(' '+avg.toFixed(1)+' out of 5 from '+rs.length+' review'+(rs.length>1?'s':'')));
    rs.forEach(function(r){
      var d=el('article','rv'); var h=el('div','rv-h'); h.appendChild(el('span','rv-stars',stars(r.rating))); if(r.title) h.appendChild(el('strong',null,r.title)); d.appendChild(h);
      d.appendChild(el('p',null,r.text)); d.appendChild(el('p','rv-by',r.name+' · '+fmt(r.date))); list.appendChild(d);
    });
  }).catch(function(){});
  var open=$('rv-open'), form=$('rv-form'), gate=$('rv-gate'), msg=$('rv-msg');
  function api(body){return fetch('/api/account.php',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json().then(function(j){if(!r.ok){var e=new Error(j.error||'Something went wrong.');e.status=r.status;throw e;}return j;});});}
  function note(t,cls){msg.className='rv-msg'+(cls?' '+cls:'');msg.textContent=t;}
  function money(n){return '$'+(Math.round(n*100)%100===0?String(Math.round(n)):n.toFixed(2));}
  function offerText(){return offer?('Everyone who sends a review gets a '+money(offer.amount)+' code for their next order'+(offer.min>0?' of '+money(offer.min)+' or more':'')+', whatever rating you give. Your review is checked before it appears.'):'Your review is checked before it appears.';}
  function showForm(first){gate.hidden=true;form.hidden=false;var n=$('rv-name');if(!n.value&&first)n.value=first;var o=$('rv-offer');if(!o){o=el('p','rv-offer');o.id='rv-offer';form.insertBefore(o,form.firstChild);}o.textContent=offerText();n.focus();}
  function showGate(){
    form.hidden=true;gate.hidden=false;gate.textContent='';
    gate.appendChild(el('p',null,'To keep reviews honest, they come from customers who bought this product. Log in with the email you ordered with. We email you a 6-digit code (no password).'));
    if(offer) gate.appendChild(el('p','rv-offer',offerText()));
    var em=el('input'),code=el('input'),b1=el('button','btn','Email me a code'),b2=el('button','btn solid','Log in'),row2=el('div','rvgate-row');
    em.type='email';em.placeholder='you@example.com';em.autocomplete='email';em.maxLength=120;em.setAttribute('aria-label','Email you ordered with');
    code.type='text';code.inputMode='numeric';code.placeholder='6-digit code';code.maxLength=6;code.autocomplete='one-time-code';code.setAttribute('aria-label','6-digit code');
    b1.type='button';b2.type='button';row2.hidden=true;row2.appendChild(code);row2.appendChild(b2);
    var row1=el('div','rvgate-row');row1.appendChild(em);row1.appendChild(b1);gate.appendChild(row1);gate.appendChild(row2);
    b1.addEventListener('click',function(){
      note('');b1.disabled=true;
      api({action:'request_code',email:em.value}).then(function(){row2.hidden=false;code.focus();note('We sent a code to '+em.value.trim()+'. It works for 10 minutes. Check your junk folder if you do not see it.','ok');b1.disabled=false;b1.textContent='Send it again';})
      .catch(function(er){b1.disabled=false;note(er.message==='Failed to fetch'?'Could not connect. Please try again.':er.message,'err');});
    });
    b2.addEventListener('click',function(){
      note('');b2.disabled=true;
      api({action:'verify_code',email:em.value,code:code.value}).then(function(){return api({action:'whoami'});}).then(function(w){b2.disabled=false;gotWho(w);})
      .catch(function(er){b2.disabled=false;note(er.message==='Failed to fetch'?'Could not connect. Please try again.':er.message,'err');});
    });
    em.focus();
  }
  function gotWho(w){
    if((w.bought||[]).indexOf(slug)<0){
      gate.hidden=false;form.hidden=true;gate.textContent='';
      gate.appendChild(el('p',null,'We could not find an order with this product under '+w.email+'. Reviews are for customers who bought it. If you ordered with a different email, log in with that one.'));
      var sw=el('button','btn','Use a different email');sw.type='button';sw.addEventListener('click',function(){api({action:'logout'}).catch(function(){}).then(function(){note('');showGate();});});gate.appendChild(sw);return;
    }
    note('');showForm(w.first);
  }
  open.addEventListener('click',function(){
    if(!form.hidden||!gate.hidden){form.hidden=true;gate.hidden=true;return;}
    api({action:'whoami'}).then(gotWho).catch(function(){showGate();});
  });
  form.addEventListener('submit',function(e){
    e.preventDefault(); note('');
    var rating=(form.querySelector('input[name=rating]:checked')||{}).value||$('rv-rating').value;
    var btn=form.querySelector('button[type=submit]'); btn.disabled=true;
    fetch('/api/reviews.php',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({slug:slug,name:$('rv-name').value,rating:rating,title:$('rv-title').value,text:$('rv-text').value,website:$('rv-hp').value})})
    .then(function(r){return r.json().then(function(j){if(!r.ok){var er=new Error(j.error||'Something went wrong.');er.status=r.status;throw er;}return j;});})
    .then(function(j){form.reset();form.hidden=true;open.hidden=true;note('Thank you! Your review will appear once we have checked it.'+(j.reward?' We have emailed you a '+money(j.reward.amount)+' code for your next order.':''),'ok');})
    .catch(function(er){btn.disabled=false;if(er.status===401){showGate();}note(er.message==='Failed to fetch'?'Could not connect. Please try again.':er.message,'err');});
  });
})();
