(function(){
  'use strict';
  if(/^\/(cart|order-complete|admin|wholesale)\//.test(location.pathname)) return;
  var KEY='mss_pop_v1', SKEY='mss_pop_sale_v1';
  var force=/[?&]popup=1\b/.test(location.search);
  function seen(k){try{return !force&&parseInt(localStorage.getItem(k)||'0',10)>Date.now();}catch(e){return false;}}
  function remember(k,days){try{localStorage.setItem(k,String(Date.now()+days*86400000));}catch(e){}}
  var busy=false;
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
  function money(n){return '$'+Number(n).toFixed(2);}
  function endText(d){if(!d) return ''; var p=d.split('-'); var mo=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+p[1]-1]; return mo?('Ends '+mo+' '+(+p[2])):'';}
  function copy(btn,code){
    function ok(){var o=btn.textContent;btn.textContent='Copied';setTimeout(function(){btn.textContent=o;},1600);}
    try{navigator.clipboard.writeText(code).then(ok,function(){});}catch(e){}
  }

  /* One dialog shell for both popups: title, content, a "no thanks" link, focus trap, Escape and backdrop close.
     onClose(days) runs once when it closes. */
  function modal(title,nodes,noText,onClose,focusEl,theme){
    var prev=document.activeElement, back=el('div','pop-back'), box=el('div','pop');
    box.setAttribute('role','dialog'); box.setAttribute('aria-modal','true'); box.setAttribute('aria-labelledby','pop-h');
    var x=el('button','pop-x','×'); x.type='button'; x.setAttribute('aria-label','Close');
    var h=el('h2',null,title); h.id='pop-h';
    var no=el('button','pop-no',noText); no.type='button';
    var inner=el('div','pop-in'); inner.appendChild(h); nodes.forEach(function(n){inner.appendChild(n);}); inner.appendChild(no);
    if(theme&&theme!=='plain'){box.setAttribute('data-theme',theme); var fx=el('span','fx'); fx.setAttribute('aria-hidden','true'); box.appendChild(fx);}
    box.appendChild(x); box.appendChild(inner); back.appendChild(box); document.body.appendChild(back);
    if(focusEl) focusEl.focus(); else x.focus();
    var done=false;
    function close(days){
      if(done) return; done=true;
      back.remove(); document.removeEventListener('keydown',key);
      if(prev&&prev.focus)try{prev.focus();}catch(e){}
      onClose(days);
    }
    function key(e){
      if(e.key==='Escape'){close(7);return;}
      if(e.key==='Tab'){var els=box.querySelectorAll('button,input:not(.pop-hp),a[href]'),a=els[0],z=els[els.length-1];
        if(e.shiftKey&&document.activeElement===a){e.preventDefault();z.focus();}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus();}}
    }
    document.addEventListener('keydown',key);
    x.addEventListener('click',function(){close(7);}); no.addEventListener('click',function(){close(7);});
    back.addEventListener('click',function(e){if(e.target===back)close(7);});
    return {close:close,no:no,inner:inner};
  }

  function saleItems(d,max){
    var out=[];
    Object.keys(d.products||{}).forEach(function(k){var P=d.products[k]; if(P.enabled===false) return; var best=null;
      Object.keys(P.sizes).forEach(function(z){var s=P.sizes[z]; if(s.sale_price!=null&&s.price!=null&&s.sale_price<s.price&&!s.soldout&&(!best||s.sale_price/s.price<best.sale_price/best.price)) best=s;});
      if(best) out.push({n:P.name,s:best});});
    return out.slice(0,max);
  }
  function addSaleLines(deals,d,max){
    saleItems(d,max).forEach(function(o){var li=el('li'); li.appendChild(el('b',null,(o.s.sale_label||'Sale')+': ')); li.appendChild(document.createTextNode(o.n+' '+o.s.label+' '+money(o.s.sale_price)+' ')); li.appendChild(el('s',null,money(o.s.price))); deals.appendChild(li);});
  }

  /* 1) The sale popup: only while a deal or a sale price is live. Shown first. */
  function openSale(d,next){
    var P=d.promo, items=saleItems(d,P?3:4);
    var GL={christmas:'\u2744',winter:'\u2744',newyear:'\u2726',valentine:'\u2665',spring:'\u273f'};
    var first=items[0], title=P?((GL[P.theme]?GL[P.theme]+' ':'')+P.title):((first&&first.s.sale_label)||'On sale now');
    var ends=P?endText(P.ends):'';
    var p=el('p',null,P?(P.text+(ends?' · '+ends:'')):'Lower prices on now, while they last.');
    var deals=el('ul','pop-deals');
    if(P){var li=el('li'); li.appendChild(el('b',null,'Use code ')); li.appendChild(el('b','pop-code',P.code)); li.appendChild(document.createTextNode(' at checkout. ')); var cb=el('button','pop-copy','Copy code'); cb.type='button'; cb.addEventListener('click',function(){copy(cb,P.code);}); li.appendChild(cb); deals.appendChild(li);}
    addSaleLines(deals,d,P?3:4);
    var cta=el('div','pop-cta'), go=el('a','btn solid','Shop the sale'); go.href=P?('/?code='+encodeURIComponent(P.code)+'#products'):'/#products'; cta.appendChild(go);
    var m=modal(title,[p,deals,cta],'Not now',function(days){remember(SKEY,1);setTimeout(next,350);},go,P?P.theme:'plain');
    go.addEventListener('click',function(){remember(SKEY,1);});
  }

  /* 2) The give $10, get $10 popup. */
  function openRef(d,withDeals){
    var p=el('p',null,'Your personal referral code is in My account (log in with your email). Or join the list below for sale alerts, planting tips and restock reminders. No spam, and you can unsubscribe any time.');
    var deals=el('ul','pop-deals');
    function ref(lead,text,link,href){var li=el('li'); li.appendChild(el('b',null,lead+' ')); li.appendChild(document.createTextNode(text+' ')); var a=el('a',null,link); a.href=href; li.appendChild(a); deals.appendChild(li);}
    ref('Refer a friend:','they get $10 off a first order of $50 or more, and you get $10 off once it ships.','Get your code','/account/');
    ref('Refer a store:','send us a garden centre or grow shop near you and get a free 2 lb Super Starter Pack once the store pays a first order of $300 or more.','Get your code','/account/');
    var f=el('form','pop-form'); f.noValidate=true;
    var lab=el('label','sr','Email address'); lab.htmlFor='pop-email';
    var em=el('input'); em.type='email'; em.id='pop-email'; em.placeholder='you@example.com'; em.autocomplete='email'; em.required=true; em.maxLength=120;
    var hp=el('input'); hp.type='text'; hp.name='website'; hp.tabIndex=-1; hp.autocomplete='off'; hp.setAttribute('aria-hidden','true'); hp.className='pop-hp';
    var go=el('button','btn solid','Sign me up'); go.type='submit';
    var msg=el('p','pop-msg'); msg.setAttribute('role','status');
    f.appendChild(lab); f.appendChild(em); f.appendChild(hp); f.appendChild(go);
    var m=modal('Give $10, get $10',[p,deals,f,msg],'No thanks',function(days){remember(KEY,days);},em);
    if(withDeals){
      if(d.promo){var lp=el('li'); lp.appendChild(el('b',null,d.promo.title+': ')); lp.appendChild(document.createTextNode(d.promo.text+' with code ')); lp.appendChild(el('b',null,d.promo.code)); deals.appendChild(lp);}
      addSaleLines(deals,d,d.promo?2:3);
    }
    if(d.gift&&d.gift.threshold){var gl=el('li'); gl.appendChild(el('b',null,'Free gift: ')); gl.appendChild(document.createTextNode('a free 2 lb bag of Level Up or Flower Power on orders over $'+d.gift.threshold)); deals.appendChild(gl);}
    f.addEventListener('submit',function(e){
      e.preventDefault(); msg.className='pop-msg'; msg.textContent='';
      if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em.value.trim())){msg.className='pop-msg err';msg.textContent='Please enter a valid email address.';em.focus();return;}
      go.disabled=true;
      fetch('/api/subscribe.php',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:em.value.trim(),website:hp.value})})
      .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||'Something went wrong.');return j;});})
      .then(function(){f.remove();m.no.remove();msg.textContent='Thanks! You are on the list.';setTimeout(function(){m.close(365);},2200);})
      .catch(function(er){go.disabled=false;msg.className='pop-msg err';msg.textContent=er.message==='Failed to fetch'?'Could not connect. Please try again.':er.message;});
    });
  }

  /* Order: the sale first (if one is live and not seen today), then give $10, get $10 (if not seen in the last 7 days). */
  function start(){
    if(busy) return;
    var needSale=!seen(SKEY), needRef=!seen(KEY);
    if(!needSale&&!needRef) return;
    busy=true;
    fetch('/api/shop.php').then(function(r){return r.json();}).catch(function(){return {};}).then(function(d){
      d=d||{};
      var hasSale=!!d.promo||saleItems(d,1).length>0;
      function ref(shownSale){if(needRef) openRef(d,!shownSale); else busy=false;}
      if(needSale&&hasSale) openSale(d,function(){ref(true);});
      else ref(false);
    });
  }
  setTimeout(start,force?1500:12000);
  document.addEventListener('mouseout',function(e){if(!e.relatedTarget&&e.clientY<=0&&window.innerWidth>900&&document.visibilityState==='visible')setTimeout(start,0);});
})();
