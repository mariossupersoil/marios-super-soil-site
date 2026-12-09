(function(){
  'use strict';
  var $=function(id){return document.getElementById(id);};
  var login=$('acct-login'); if(!login) return;
  var fe=$('acct-form-email'), fc=$('acct-form-code'), msg=$('acct-msg'), box=$('acct-orders'), list=$('acct-list'), email='';
  function say(t,cls){msg.className='ws-msg'+(cls?' '+cls:'');msg.textContent=t||'';}
  function api(action,data){
    var body=data||{}; body.action=action;
    return fetch('/api/account.php',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
      .then(function(r){return r.json().then(function(j){if(!r.ok){var e=new Error(j.error||'Something went wrong.');e.status=r.status;throw e;}return j;});});
  }
  function fail(er){say(er.message==='Failed to fetch'?'Could not connect. Please try again.':er.message,'err');}
  function money(n){return '$'+Number(n||0).toFixed(2);}
  function day(s){if(!s)return '';var d=new Date(s+'T12:00:00');return isNaN(d)?s:d.toLocaleDateString('en-CA',{year:'numeric',month:'long',day:'numeric'});}
  function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
  function render(d){
    login.hidden=true; box.hidden=false; say('');
    $('acct-hello').textContent=d.name?('Welcome back, '+d.name.split(' ')[0]+'.'):'Welcome back.';
    $('acct-count').textContent=d.count===0?'You have not placed an order yet. Your friend code is below.':d.count===1?'You have 1 order with us.':'You have '+d.count+' orders with us.';
    var rw=$('acct-reward'), L=d.loyalty;
    if(rw&&L){
      rw.textContent=''; rw.appendChild(el('strong','','Your tier: '+L.tier+(L.percent?' ('+L.percent+'% off every order)':'')));
      rw.appendChild(el('p','acct-tiernote',L.next?('You have spent '+money(L.spent)+' on goods. Spend '+money(L.remaining)+' more to reach '+L.next.name+' ('+L.next.percent+'% off).'):'You have reached our top tier. Thank you for growing with us.'));
      if(L.next){var bar=el('div','acct-bar'),fill=el('span');var prev=L.tiers[L.rank].at,span=L.next.at-prev;fill.style.width=Math.max(4,Math.min(100,Math.round((L.spent-prev)/span*100)))+'%';bar.appendChild(fill);rw.appendChild(bar);}
      var ul=el('ul','acct-tiers'); L.tiers.forEach(function(t,i){ul.appendChild(el('li',i===L.rank?'on':'',t.name+' - '+(t.at?money(t.at)+' spent':'your account')+' - '+(t.percent?t.percent+'% off':'order history and tracking')));}); rw.appendChild(ul);
      rw.appendChild(el('p','acct-tiernote','The discount applies automatically in your cart when you are logged in. It is not combined with discount codes: you get whichever saves you more. Shipping and tax do not count, and refunds come off.'));
      rw.hidden=false;
    }
    var rf=$('acct-refer'), R=d.referral;
    if(rf&&R&&R.code){
      rf.textContent=''; rf.appendChild(el('strong','','Give $'+R.friend_off.toFixed(0)+', get $'+R.reward.toFixed(0)));
      rf.appendChild(el('p','','Share your personal code. A friend gets $'+R.friend_off.toFixed(0)+' off their first order of $'+R.min.toFixed(0)+' or more. When their order ships, we email you a $'+R.reward.toFixed(0)+' code for your next order.'));
      rf.appendChild(el('div','rc',R.code));
      var link='https://mariossupersoil.ca/?ref='+R.code, cp=el('button','btn','Copy share link'); cp.type='button';
      cp.addEventListener('click',function(){var done=function(){cp.textContent='Copied!';};if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(link).then(done,function(){cp.textContent=link;});}else{cp.textContent=link;}});
      var wrap=el('p',''); wrap.appendChild(cp); rf.appendChild(wrap);
      rf.appendChild(el('p','',R.friends===1?'1 friend has ordered with your code so far.':R.friends+' friends have ordered with your code so far.'));
      (R.rewards||[]).forEach(function(w){rf.appendChild(el('p','','Your reward code '+w.code+(w.used?' (used)':' - $'+R.reward.toFixed(0)+' off an order of $'+R.min.toFixed(0)+'+, good until '+day(w.expires)+'. Enter it in your cart.')));});
      var sb=$('acct-store');
      if(sb){
        sb.textContent=''; sb.appendChild(el('span','big','Refer a store, get a free 2 lb Super Starter Pack'));
        sb.appendChild(el('p','','Worth $'+R.kit_value.toFixed(2)+', six of our bags in one kit, with free shipping. Know a garden centre, hydroponics shop or feed store near you?'));
        sb.appendChild(el('p','step','1. Tell the store to type your code in the "Referred by" box on mariossupersoil.ca/wholesale:'));
        sb.appendChild(el('div','rc',R.code));
        sb.appendChild(el('p','step','2. When the store pays a first order of $300 or more, we email you your free pack code.'));
        var ST=R.stores||[];
        sb.appendChild(el('strong','','Your stores'));
        if(!ST.length) sb.appendChild(el('p','','No stores have used your code yet.'));
        ST.forEach(function(x){var t=x.business+(x.date?' (applied '+day(x.date)+')':'')+': '+(x.status==='rewarded'?'first order paid. Your free pack code'+(x.reward_code?' is '+x.reward_code:' was emailed to you')+'.':x.status==='qualified'?'first order paid, your reward is on its way.':'applied, waiting for the first order of $300 or more.');sb.appendChild(el('p','',t));});
        sb.hidden=false;
      }
      rf.hidden=false;
    }
    list.textContent='';
    d.orders.forEach(function(o){
      var c=el('article','acct-order'), h=el('div','acct-head');
      h.appendChild(el('strong','', (o.number?'Order #'+o.number:'Order')+(o.date?'  ·  '+day(o.date):'')));
      h.appendChild(el('span','acct-pill'+(o.status==='shipped'?' ok':''), o.pickup?(o.status==='shipped'?'Ready for pickup':'Pickup: being prepared'):(o.status==='shipped'?('Shipped'+(o.shipped_at?' '+day(o.shipped_at):'')):'Being packed')));
      c.appendChild(h);
      var ul=el('ul','acct-items');
      o.items.forEach(function(i){ul.appendChild(el('li','',i.qty+' x '+i.name+' - '+i.label));});
      if(o.gift) ul.appendChild(el('li','','Free gift: '+o.gift));
      c.appendChild(ul);
      var t=money(o.total)+' paid'+(o.refunded>0?', '+money(o.refunded)+' refunded':'');
      var parts=[]; if(o.discount>0) parts.push('discount -'+money(o.discount)+(o.code?' with code '+o.code:'')); if(o.shipping>0) parts.push('shipping '+money(o.shipping)); if(o.tax>0) parts.push('tax '+money(o.tax));
      c.appendChild(el('p','acct-total',t+(parts.length?' ('+parts.join(', ')+')':'')));
      if(o.pickup) c.appendChild(el('p','acct-track',o.status==='shipped'?'Local pickup: check your email for the address and times.':'Local pickup in Mississauga. We will email you the address and times when it is ready.'));
      else if(o.carrier&&o.carrier!=='Other') c.appendChild(el('p','acct-track','Courier: '+o.carrier));
      if(!o.pickup&&o.tracking){
        var p=el('p','acct-track','Tracking number: '+o.tracking+' ');
        if(o.tracking_url){var a=el('a','','Track your package');a.href=o.tracking_url;a.target='_blank';a.rel='noopener';p.appendChild(a);}
        c.appendChild(p);
      }
      list.appendChild(c);
    });
    if(!d.orders.length) list.appendChild(el('p','lede','No orders yet. When you order, it will show up here with tracking.'));
  }
  function showLogin(){box.hidden=true;login.hidden=false;fe.hidden=false;fc.hidden=true;}
  function sendCode(){
    say('Sending...');
    return api('request_code',{email:email}).then(function(){
      fe.hidden=true; fc.hidden=false; $('acct-code').value=''; $('acct-code').focus();
      say('A 6-digit code is on its way to that email. It can take a minute. Check your junk folder too.','ok');
    }).catch(fail);
  }
  fe.addEventListener('submit',function(e){e.preventDefault();email=$('acct-email').value.trim().toLowerCase();sendCode();});
  $('acct-resend').addEventListener('click',sendCode);
  $('acct-change').addEventListener('click',function(){say('');showLogin();$('acct-email').focus();});
  fc.addEventListener('submit',function(e){
    e.preventDefault(); say('Checking...');
    api('verify_code',{email:email,code:$('acct-code').value}).then(function(){return api('orders');}).then(after).catch(fail);
  });
  $('acct-logout').addEventListener('click',function(){api('logout').then(function(){list.textContent='';showLogin();say('You are logged out.','ok');}).catch(fail);});
  function after(d){render(d); if(/[?&]from=cart/.test(location.search)&&d.loyalty&&d.loyalty.eligible){location.href='/cart/';}}
  api('orders').then(after).catch(function(){showLogin();});
})();
