(function(){
  'use strict';
  var $=function(id){return document.getElementById(id);};
  var login=$('pt-login'); if(!login) return;
  var fe=$('pt-form-email'), fc=$('pt-form-code'), msg=$('pt-msg'), box=$('pt-box'), list=$('pt-list'), email='';
  function say(t,cls){msg.className='ws-msg'+(cls?' '+cls:'');msg.textContent=t||'';}
  function api(action,data){
    var body=data||{}; body.action=action;
    return fetch('/api/account.php',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
      .then(function(r){return r.json().then(function(j){if(!r.ok){var e=new Error(j.error||'Something went wrong.');e.status=r.status;throw e;}return j;});});
  }
  function fail(er){say(er.message==='Failed to fetch'?'Could not connect. Please try again.':er.message,'err');}
  function money(n){return '$'+Number(n||0).toFixed(2);}
  function day(s){if(!s)return '';var d=new Date(s+'T12:00:00');return isNaN(d)?s:d.toLocaleDateString('en-CA',{year:'numeric',month:'short',day:'numeric'});}
  function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
  function stat(label,val){var d=el('div','pt-stat');d.appendChild(el('span','',label));d.appendChild(el('strong','',val));return d;}
  function render(d){
    login.hidden=true; box.hidden=false; say(''); list.textContent='';
    d.codes.forEach(function(c){
      var card=el('article','acct-order');
      var h=el('div','acct-head'); h.appendChild(el('strong','','Your code: '+c.code)); h.appendChild(el('span','acct-pill'+(c.active?' ok':''),c.active?'Active':'Switched off')); card.appendChild(h);
      card.appendChild(el('p','acct-track','Customers get '+c.discount+'. You earn '+c.percent+'% of what they pay for goods (not shipping or tax)'+(c.expires?'. Ends '+day(c.expires):'')+'.'));
      var g=el('div','pt-stats'); g.appendChild(stat('Orders',String(c.orders))); g.appendChild(stat('Sales',money(c.sales))); g.appendChild(stat('You have earned',money(c.earned))); g.appendChild(stat('Paid to you',money(c.paid))); g.appendChild(stat('Still owed',money(c.owed))); card.appendChild(g);
      if(c.rows.length){
        var t=el('div','pt-rows');
        c.rows.forEach(function(r){var row=el('div','pt-row'),l=el('div'),rt=el('div','pt-r');
          l.appendChild(el('strong','','Order #'+r.number)); l.appendChild(el('span','',day(r.date)));
          rt.appendChild(el('span','','Sale '+money(r.sale)+(r.refunded>0?' (refund '+money(r.refunded)+')':''))); rt.appendChild(el('strong','','You earn '+money(r.commission)));
          row.appendChild(l); row.appendChild(rt); t.appendChild(row);});
        card.appendChild(t);
      } else card.appendChild(el('p','lede','No orders with this code yet. Share it and they will show up here.'));
      list.appendChild(card);
    });
  }
  function load(){return api('partner').then(render);}
  function sendCode(){
    say('Sending...');
    return api('request_code',{email:email}).then(function(){
      fe.hidden=true; fc.hidden=false; $('pt-code').value=''; $('pt-code').focus();
      say('If that email is set up as a partner, a 6-digit code is on its way. It can take a minute. Check your junk folder too.','ok');
    }).catch(fail);
  }
  fe.addEventListener('submit',function(e){e.preventDefault();email=$('pt-email').value.trim();sendCode();});
  fc.addEventListener('submit',function(e){e.preventDefault();say('Checking...');
    api('verify_code',{email:email,code:$('pt-code').value.trim()}).then(load).catch(function(er){if(er.status===403){say('That email is not set up as a partner. Email us if you think it should be.','err');api('logout').catch(function(){});}else fail(er);});});
  $('pt-resend').addEventListener('click',sendCode);
  $('pt-change').addEventListener('click',function(){fc.hidden=true;fe.hidden=false;say('');});
  $('pt-logout').addEventListener('click',function(){api('logout').then(function(){box.hidden=true;login.hidden=false;fe.hidden=false;fc.hidden=true;say('You are logged out.','ok');});});
  load().catch(function(){});   // already logged in from an earlier visit
})();
