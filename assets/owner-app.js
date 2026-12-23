(function(){
  'use strict';
  var API='/api/admin.php', root=document.getElementById('own-root'), csrf='', S=null;
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
  function call(action,body){
    var o={method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-CSRF':csrf},credentials:'same-origin'};
    if(body)o.body=JSON.stringify(body);
    return fetch(API+'?action='+action,o).then(function(r){return r.text().then(function(t){var j={};try{j=JSON.parse(t);}catch(e){}if(!r.ok){var e=new Error(j.error||'Something went wrong.');e.status=r.status;throw e;}return j;});});
  }
  function field(label,input){var d=el('div');var l=el('label',null,label);d.appendChild(l);d.appendChild(input);return d;}
  function inp(type,val,extra){var i=el('input');i.type=type;if(val!=null)i.value=val;if(extra)for(var k in extra)i.setAttribute(k,extra[k]);return i;}
  function chk(label,on){var l=el('label','chk');var c=inp('checkbox');c.checked=!!on;l.appendChild(c);l.appendChild(document.createTextNode(label));l.cb=c;return l;}
  function msgBox(){return el('p','msg');}
  function flash(m,ok,text){m.className='msg '+(ok?'ok':'err');m.textContent=text;}
  function saver(btn,m,fn){btn.addEventListener('click',function(){btn.disabled=true;flash(m,true,'Saving...');fn().then(function(){flash(m,true,'Saved. The shop uses it right away.');}).catch(function(e){if(e.status===401){location.reload();return;}flash(m,false,e.message);}).then(function(){btn.disabled=false;});});}

  var sf=document.getElementById('own-static'), wired=false;
  function login(note){
    // the login form is plain HTML in the page (always visible); this just shows it and wires the button
    if(!sf){root.innerHTML='';root.appendChild(el('p','lede','The login form is missing. Please send this to Claude.'));return;}
    root.innerHTML=''; sf.style.display='block'; root.appendChild(sf);
    var pw=document.getElementById('own-pw'), btn=document.getElementById('own-go'), msg=document.getElementById('own-msg');
    msg.textContent=note||'';
    if(!wired){
      wired=true;
      sf.addEventListener('submit',function(e){
        e.preventDefault(); btn.disabled=true; msg.textContent='';
        call('login',{password:pw.value}).then(function(){sf.style.display='none';boot();}).catch(function(er){msg.textContent=er.message;}).then(function(){btn.disabled=false;});
      });
    }
    pw.focus();
  }

  function productsCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Products and prices'));
    card.appendChild(el('p','hint','Prices are in CAD before tax and shipping. Leave a price blank if it is not for sale yet. Untick "Sell this size" to hide a size, or "Show product" to stop selling a whole product. "In stock" is how many you have: it counts down when orders are paid and shows Out of stock at 0. Leave it blank to not track a size. Type a new number to restock.'));
    var rows={};
    Object.keys(S.catalog).forEach(function(slug){
      var p=S.catalog[slug], box=el('div','prod'), h=el('h3',null,p.name), en=chk('Show product',p.enabled); h.appendChild(en); box.appendChild(h);
      var sz=el('div','sizes'); rows[slug]={en:en,sizes:{}};
      Object.keys(p.sizes).forEach(function(k){
        var s=p.sizes[k], r=el('div','row'), pr=inp('number',s.price==null?'':s.price,{min:0,step:'0.01',inputmode:'decimal',placeholder:'no price'}), av=chk('Sell this size',s.available);
        var st=inp('number',s.stock==null?'':s.stock,{min:0,step:'1',inputmode:'numeric',placeholder:'not tracked'}), init=st.value;
        if(s.stock!=null&&s.stock<=0){st.style.borderColor='#b4503f';} else if(s.stock!=null&&s.stock<=5){st.style.borderColor='#d8c98b';}
        r.appendChild(el('div',null,s.label));
        if(s.derived){r.appendChild(el('div','hint','Price and stock follow the 5 lb bag ('+(s.price==null?'no price yet':'$'+s.price.toFixed(2))+'; '+(s.stock==null?'stock not tracked':s.stock+' available')+')'));r.appendChild(av);pr.disabled=true;st.disabled=true;}else{r.appendChild(field('Price ($)',pr)); r.appendChild(field('In stock',st)); r.appendChild(av);} sz.appendChild(r); rows[slug].sizes[k]={pr:pr,av:av,st:st,init:init};
      });
      box.appendChild(sz); card.appendChild(box);
    });
    var b=el('button','btn solid','Save products and prices'); b.type='button'; var m=msgBox(), bar=el('div','bar'); bar.appendChild(b); bar.appendChild(m); card.appendChild(bar);
    saver(b,m,function(){
      var out={};
      Object.keys(rows).forEach(function(slug){out[slug]={enabled:rows[slug].en.cb.checked,sizes:{}};Object.keys(rows[slug].sizes).forEach(function(k){var x=rows[slug].sizes[k];out[slug].sizes[k]={price:x.pr.value,available:x.av.cb.checked,stock:x.st.value,stock_changed:x.st.value!==x.init};});});
      return call('save_products',{products:out});
    });
    return card;
  }

  function shippingCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Shipping rates'));
    card.appendChild(el('p','hint','Flat rate by total order weight. The first row whose weight is at or above the order weight applies. "Price" is for Ontario and Quebec. "West & Atlantic" is for BC, AB, SK, MB, NB, NS, PE and NL; leave it blank to use the Ontario price x 1.28. Territories email you for a quote. Orders heavier than the last row cannot check out online.'));
    var list=el('div','tiers');
    function addRow(t){
      var r=el('div','row'), w=inp('number',t?t.max_kg:'',{min:0,step:'0.01',inputmode:'decimal'}), p=inp('number',t?t.price:'',{min:0,step:'0.01',inputmode:'decimal'}), f=inp('number',t&&t.far_price!=null?t.far_price:'',{min:0,step:'0.01',inputmode:'decimal'}), x=el('button','x','Remove'); x.type='button';
      x.addEventListener('click',function(){r.remove();});
      r.appendChild(field('Up to (kg)',w)); r.appendChild(field('Price ON/QC ($)',p)); r.appendChild(field('West & Atlantic ($)',f)); r.appendChild(x); r.w=w; r.p=p; r.f=f; list.appendChild(r);
    }
    S.tiers.forEach(addRow); card.appendChild(list);
    var add=el('button','btn','Add row'); add.type='button'; add.addEventListener('click',function(){addRow(null);});
    var b=el('button','btn solid','Save shipping'); b.type='button'; var m=msgBox(), bar=el('div','bar'); bar.appendChild(add); bar.appendChild(b); bar.appendChild(m); card.appendChild(bar);
    saver(b,m,function(){return call('save_shipping',{tiers:Array.prototype.map.call(list.children,function(r){return{max_kg:r.w.value,price:r.p.value,far_price:r.f.value};})});});
    return card;
  }

  function discountsCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Discount codes'));
    card.appendChild(el('p','hint','Customers type the code in their cart. A percent code takes that % off the products. A dollar code takes that amount off the products. Neither changes shipping unless "Free shipping" is ticked. Set a Starts date to prepare a code ahead of time: it switches on that morning and off after the Expires date (Toronto time), as long as Active is ticked. The "Used" count goes up when a paid order uses the code. For a partner (commission) code, add their email and the % they earn: they can then log in at mariossupersoil.ca/partner/ and see their orders and earnings. Commission is worked out on the goods the customer paid for (after the discount, not shipping or tax) and refunds come off. Put what you have paid them so far in "Paid out so far".'));
    var list=el('div','codes'); function money(n){return '$'+Number(n||0).toFixed(2);}
    function addRow(d){
      d=d||{type:'percent',active:true,value:'',min_subtotal:'',starts:'',expires:'',max_uses:'',uses:0,affiliate_email:'',commission:'',paid_out:'',free_shipping:false,code:''};
      var r=el('div','row'), code=inp('text',d.code,{maxlength:30,autocapitalize:'characters',placeholder:'SPRING10'}), type=el('select'), val=inp('number',d.value,{min:0,step:'0.01',inputmode:'decimal'});
      [['percent','Percent off (%)'],['fixed','Dollars off ($)']].forEach(function(o){var op=el('option',null,o[1]);op.value=o[0];type.appendChild(op);}); type.value=d.type;
      var min=inp('number',d.min_subtotal||'',{min:0,step:'0.01',inputmode:'decimal',placeholder:'none'}), st=inp('date',d.starts||''), exp=inp('date',d.expires||''), mx=inp('number',d.max_uses||'',{min:1,step:'1',inputmode:'numeric',placeholder:'unlimited'});
      var aem=inp('email',d.affiliate_email||'',{maxlength:120,placeholder:'blank = not a partner code'}), com=inp('number',d.commission||'',{min:0,max:100,step:'0.01',inputmode:'decimal',placeholder:'0'}), paid=inp('number',d.paid_out||'',{min:0,step:'0.01',inputmode:'decimal',placeholder:'0'});
      var act=chk('Active',d.active), fs=chk('Free shipping',d.free_shipping), x=el('button','x','Delete'); x.type='button'; x.addEventListener('click',function(){r.remove();});
      r.appendChild(field('Code',code)); r.appendChild(field('Type',type)); r.appendChild(field('Amount',val)); r.appendChild(field('Minimum order ($)',min)); r.appendChild(field('Starts (blank = now)',st)); r.appendChild(field('Expires (last day)',exp)); r.appendChild(field('Max uses',mx));
      r.appendChild(field('Partner email (can log in at /partner/)',aem)); r.appendChild(field('Partner commission (%)',com)); r.appendChild(field('Paid out so far ($)',paid));
      if(d.stats&&d.stats.percent>0) r.appendChild(el('span','used','Partner: '+d.stats.orders+' orders, '+money(d.stats.sales)+' sales, earned '+money(d.stats.earned)+', owed '+money(d.stats.owed)));
      r.appendChild(act); r.appendChild(fs); r.appendChild(el('span','used','Used: '+(d.uses||0))); r.appendChild(x);
      r.f={aem:aem,com:com,paid:paid,code:code,type:type,val:val,min:min,st:st,exp:exp,mx:mx,act:act,fs:fs}; list.appendChild(r);
    }
    S.discounts.forEach(addRow); card.appendChild(list);
    var add=el('button','btn','Add a code'); add.type='button'; add.addEventListener('click',function(){addRow(null);});
    var b=el('button','btn solid','Save discount codes'); b.type='button'; var m=msgBox(), bar=el('div','bar'); bar.appendChild(add); bar.appendChild(b); bar.appendChild(m); card.appendChild(bar);
    saver(b,m,function(){return call('save_discounts',{discounts:Array.prototype.map.call(list.children,function(r){var f=r.f;return{code:f.code.value,type:f.type.value,value:f.val.value,min_subtotal:f.min.value,starts:f.st.value,expires:f.exp.value,max_uses:f.mx.value,affiliate_email:f.aem.value,commission:f.com.value,paid_out:f.paid.value,active:f.act.cb.checked,free_shipping:f.fs.cb.checked};})});});
    return card;
  }

  function salesCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Sales'));
    card.appendChild(el('p','hint','Put products on sale. The store shows the old price crossed out, the sale price and a Sale tag, and checkout charges the sale price. Leave the dates empty to run it until you turn it off. If two sales match, the lower price is used.'));
    var list=el('div','codes'), sizeNames={};
    Object.keys(S.catalog).forEach(function(s){Object.keys(S.catalog[s].sizes).forEach(function(k){sizeNames[k]=S.catalog[s].sizes[k].label.split('(')[0].trim();});});
    function opt(sel,v,l){var o=el('option',null,l);o.value=v;sel.appendChild(o);}
    function addRow(d){
      d=d||{label:'',product:'all',size:'all',type:'percent',value:'',starts:'',ends:'',active:true};
      var r=el('div','row'), lab=inp('text',d.label,{maxlength:40,placeholder:'Black Friday'}), prod=el('select'), size=el('select'), type=el('select'), val=inp('number',d.value,{min:0,step:'0.01',inputmode:'decimal'});
      opt(prod,'all','All products'); Object.keys(S.catalog).forEach(function(s){opt(prod,s,S.catalog[s].name);}); prod.value=d.product;
      opt(size,'all','All sizes'); Object.keys(sizeNames).forEach(function(k){opt(size,k,sizeNames[k]);}); size.value=d.size;
      opt(type,'percent','Percent off (%)'); opt(type,'fixed','Dollars off ($)'); type.value=d.type;
      var st=inp('date',d.starts||''), en=inp('date',d.ends||''), act=chk('On',d.active), x=el('button','x','Delete'); x.type='button'; x.addEventListener('click',function(){r.remove();});
      r.appendChild(field('Name (optional)',lab)); r.appendChild(field('Product',prod)); r.appendChild(field('Size',size)); r.appendChild(field('Type',type)); r.appendChild(field('Amount',val)); r.appendChild(field('Starts',st)); r.appendChild(field('Ends',en)); r.appendChild(act); r.appendChild(x);
      r.f={lab:lab,prod:prod,size:size,type:type,val:val,st:st,en:en,act:act}; list.appendChild(r);
    }
    (S.sales||[]).forEach(addRow); card.appendChild(list);
    var add=el('button','btn','Add a sale'); add.type='button'; add.addEventListener('click',function(){addRow(null);});
    var b=el('button','btn solid','Save sales'); b.type='button'; var m=msgBox(), bar=el('div','bar'); bar.appendChild(add); bar.appendChild(b); bar.appendChild(m); card.appendChild(bar);
    saver(b,m,function(){return call('save_sales',{sales:Array.prototype.map.call(list.children,function(r){var f=r.f;return{label:f.lab.value,product:f.prod.value,size:f.size.value,type:f.type.value,value:f.val.value,starts:f.st.value,ends:f.en.value,active:f.act.cb.checked};})});});
    return card;
  }

  function settingsCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Free gift and reminders'));
    var g=S.settings.gift, r=S.settings.reminders;
    card.appendChild(el('p','hint','Free gift: orders at or above the amount (before tax, shipping and discount codes, after sales) get the gift added automatically at checkout. The customer picks one of the gift choices at checkout, and your order email and the Stripe order show which one to pack. Gift stock counts all gifts together and is not taken from product stock.'));
    var row=el('div','row'); row.style.gridTemplateColumns='repeat(auto-fill,minmax(180px,1fr))';
    var gon=chk('Free gift is on',g.enabled), thr=inp('number',g.threshold,{min:1,step:'0.01',inputmode:'decimal'}), ch0=inp('text',(g.choices[0]||{}).name||'',{maxlength:80}), ch1=inp('text',(g.choices[1]||{}).name||'',{maxlength:80}), wt=inp('number',g.weight_kg,{min:0,step:'0.01',inputmode:'decimal'}), stk=inp('number',g.stock==null?'':g.stock,{min:0,step:'1',inputmode:'numeric',placeholder:'not tracked'});
    row.appendChild(gon); row.appendChild(field('Order amount ($)',thr)); row.appendChild(field('Gift choice 1',ch0)); row.appendChild(field('Gift choice 2 (optional)',ch1)); row.appendChild(field('Gift weight (kg)',wt)); row.appendChild(field('Gift stock',stk)); card.appendChild(row);
    card.appendChild(el('p','hint','Restock reminders: customers get one email this many days after an order, with links to reorder what they bought and an unsubscribe link. It sends when the daily job runs (see setup steps).'));
    var row2=el('div','row'); row2.style.gridTemplateColumns='repeat(auto-fill,minmax(180px,1fr))';
    var ron=chk('Restock reminders are on',r.enabled), days=inp('number',r.days,{min:7,max:365,step:'1',inputmode:'numeric'});
    row2.appendChild(ron); row2.appendChild(field('Days after the order',days)); card.appendChild(row2);
    card.appendChild(el('p','hint','Review requests: customers get one email this many days after their order ships, asking for a review of each product they bought. Reviews need a login with the email they ordered with, and only customers who bought that product can review it. Everyone who sends a review gets a one-use thank-you code by email (one per order, whatever the rating). Each order is asked once, and people who unsubscribed are skipped. It sends when the daily job runs.'));
    var rq=S.settings.review_requests||{enabled:true,days:7}, row4=el('div','row'); row4.style.gridTemplateColumns='repeat(auto-fill,minmax(180px,1fr))';
    var qon=chk('Review requests are on',rq.enabled), qdays=inp('number',rq.days,{min:3,max:30,step:'1',inputmode:'numeric'}), qstart=inp('date',rq.start_on||'',{}), qrw=inp('number',rq.reward==null?5:rq.reward,{min:0,max:50,step:'0.5',inputmode:'decimal'}), qrm=inp('number',rq.reward_min==null?40:rq.reward_min,{min:0,max:500,step:'1',inputmode:'numeric'});
    row4.appendChild(qon); row4.appendChild(field('Days after it ships',qdays)); row4.appendChild(field('Do not send before (blank = no wait)',qstart)); row4.appendChild(field('Thank-you code ($, 0 = none)',qrw)); row4.appendChild(field('Code needs an order of ($)',qrm)); card.appendChild(row4);
    card.appendChild(el('p','hint','Sales tax: when this is on, Stripe adds GST/HST on top of the price at checkout. Only turn it on after Stripe Tax is set up in your Stripe account.'));
    var tx=S.settings.tax||{enabled:true}, ton=chk('Charge tax at checkout (Stripe Tax)',tx.enabled);
    var row3=el('div','row'); row3.style.gridTemplateColumns='repeat(auto-fill,minmax(180px,1fr))'; row3.appendChild(ton); card.appendChild(row3);
    var tb=el('button','btn','Save tax setting'); tb.type='button'; var tm=msgBox(), tbar=el('div','bar'); tbar.appendChild(tb); tbar.appendChild(tm); card.appendChild(tbar);
    saver(tb,tm,function(){return call('save_tax',{enabled:ton.cb.checked});});
    var b=el('button','btn solid','Save'); b.type='button'; var m=msgBox(), bar=el('div','bar'); bar.appendChild(b); bar.appendChild(m); card.appendChild(bar);
    saver(b,m,function(){return call('save_settings',{gift:{enabled:gon.cb.checked,threshold:thr.value,choices:[{id:(g.choices[0]||{}).id||'level-up',name:ch0.value},{id:(g.choices[1]||{}).id||'flower-power',name:ch1.value}],weight_kg:wt.value,stock:stk.value},reminders:{enabled:ron.cb.checked,days:days.value},review_requests:{enabled:qon.cb.checked,days:qdays.value,start_on:qstart.value,reward:qrw.value,reward_min:qrm.value}});});
    return card;
  }

  function monthName(ym){var p=ym.split('-');return ['January','February','March','April','May','June','July','August','September','October','November','December'][(+p[1]||1)-1]+' '+p[0];}
  function ordersCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Orders'));
    card.appendChild(el('p','hint','New paid orders show up here, newest first. When you ship one, pick the carrier, add the tracking number, leave "Email the customer" ticked, and click Mark as shipped. The customer gets an email with the tracking link. Orders placed before this section existed are in Stripe.'));
    var list=el('div'), m=msgBox(), filt='todo', q='';
    var xb=el('div','bar'); xb.style.cssText='margin:6px 0 14px;display:flex;gap:8px;flex-wrap:wrap;align-items:center';
    var ms=el('select'); (S.order_months||[]).forEach(function(o){var op=el('option',null,monthName(o.ym)+' ('+o.count+' order'+(o.count===1?'':'s')+')');op.value=o.ym;ms.appendChild(op);});
    var dm=el('a','btn solid','Download this month (CSV)'), da=el('a','btn','Download all orders (CSV)'); da.href='/api/admin.php?action=export_orders&month=all';
    function setMonth(){dm.href='/api/admin.php?action=export_orders&month='+encodeURIComponent(ms.value||'');dm.style.display=ms.value?'':'none';} ms.addEventListener('change',setMonth); setMonth();
    xb.appendChild(el('strong',null,'Download order details:')); if((S.order_months||[]).length) xb.appendChild(ms); xb.appendChild(dm); xb.appendChild(da); card.appendChild(xb);
    var bar=el('div','row'); bar.style.gridTemplateColumns='repeat(auto-fill,minmax(180px,1fr))';
    var sel=el('select'); [['todo','To ship'],['shipped','Shipped'],['all','All orders']].forEach(function(o){var op=el('option',null,o[1]);op.value=o[0];sel.appendChild(op);});
    var sb=inp('text','',{placeholder:'Name, email or order number'});
    bar.appendChild(field('Show',sel)); bar.appendChild(field('Search',sb)); card.appendChild(bar);
    var tbox=el('details'); tbox.style.cssText='margin:10px 0;border:1px solid #3a3a3c;border-radius:12px;padding:10px 14px'; tbox.appendChild(el('summary',null,'Make a test order (nothing is charged) to try the emails and invoice'));
    var te=inp('email','',{placeholder:'your@email.com',maxlength:120}), tnm=inp('text','',{placeholder:'Customer name (optional)',maxlength:80});
    var tlines=el('div'), tm=msgBox(), tbtn=el('button','btn solid','Create test order'); tbtn.type='button';
    var tdis=inp('number','',{min:0,step:'0.01',placeholder:'0.00'}), tshp=inp('number','',{min:0,step:'0.01',placeholder:'0.00'}), ttax=inp('number','',{min:0,step:'0.01',placeholder:'0.00'}), tpk=chk('Local pickup order',false);
    function addLine(){
      var r=el('div','row'); r.style.gridTemplateColumns='2fr 2fr 1fr'; var ps=el('select'), ss=el('select'), qn=inp('number','1',{min:1,step:'1'});
      Object.keys(S.catalog).forEach(function(sl){var op=el('option',null,S.catalog[sl].name);op.value=sl;ps.appendChild(op);});
      function fill(){ss.innerHTML='';var sz=S.catalog[ps.value].sizes;Object.keys(sz).forEach(function(k){var pr=sz[k].sale_price||sz[k].price;var op=el('option',null,sz[k].label+(pr?' - $'+Number(pr).toFixed(2):''));op.value=k;ss.appendChild(op);});}
      ps.addEventListener('change',fill); fill(); r.appendChild(field('Product',ps)); r.appendChild(field('Size',ss)); r.appendChild(field('Qty',qn)); r._g=function(){return {slug:ps.value,size:ss.value,qty:parseInt(qn.value,10)||0};}; tlines.appendChild(r);
    }
    addLine();
    var tadd=el('button','btn','+ Add another item'); tadd.type='button'; tadd.addEventListener('click',addLine);
    var tg=el('div','row'); tg.style.gridTemplateColumns='repeat(auto-fill,minmax(150px,1fr))'; tg.appendChild(field('Discount $',tdis)); tg.appendChild(field('Shipping $',tshp)); tg.appendChild(field('Tax $',ttax));
    tbtn.addEventListener('click',function(){tbtn.disabled=true;var items=[].slice.call(tlines.children).map(function(r){return r._g();});
      call('order_test_add',{email:te.value,name:tnm.value,items:items,discount:tdis.value,shipping:tshp.value,tax:ttax.value,pickup:tpk.cb.checked}).then(function(){flash(tm,true,'Test order created at the top of the list (filter: To ship). Open it to download the invoice or send yourself the test email.');tbtn.disabled=false;return refresh();}).catch(function(e){tbtn.disabled=false;flash(tm,false,e.message);});});
    tbox.appendChild(field('Your email (the test email goes here)',te)); tbox.appendChild(field('Name',tnm)); tbox.appendChild(tlines); tbox.appendChild(tadd); tbox.appendChild(tg); tbox.appendChild(tpk);
    var tbar=el('div','bar'); tbar.appendChild(tbtn); tbar.appendChild(tm); tbox.appendChild(tbar); card.appendChild(tbox);
    var CARR=['Canada Post','Purolator','Canpar','UPS','FedEx','DHL','Other'];
    function money(n){return '$'+Number(n||0).toFixed(2);}
    function addr(a){a=a||{};var l=[a.line1,a.line2,[a.city,a.state].filter(Boolean).join(', '),a.postal_code,a.country].filter(Boolean);return l;}
    function refresh(){return call('state').then(function(j){S.orders=j.orders||[];draw();});}
    function invLink(o){var a=el('a','btn','Download invoice (PDF)');a.href='/api/admin.php?action=invoice&id='+encodeURIComponent(o.id);a.target='_blank';a.rel='noopener';return a;}
    function row(o){
      var d=el('div','ordrow'); d.style.cssText='border:1px solid #3a3a3c;border-radius:12px;padding:14px;margin:12px 0';
      var head=el('div'); head.style.cssText='display:flex;gap:10px;flex-wrap:wrap;justify-content:space-between;align-items:baseline';
      head.appendChild(el('strong',null,'#'+o.number+' \u00b7 '+(o.name||'(no name)')+' \u00b7 '+money(o.total)+(o.refunded>0?' \u00b7 refunded '+money(o.refunded):'')));
      var st=el('span',null,o.test?'TEST ORDER \u00b7 '+o.email:o.pickup?(o.status==='shipped'?'Ready for pickup '+(o.shipped_at||'').slice(0,10):'PICKUP \u00b7 '+o.date):(o.status==='shipped'?'Shipped '+(o.shipped_at||'').slice(0,10):'To ship \u00b7 '+o.date)); st.style.cssText='padding:3px 10px;border-radius:999px;font-size:14px;background:'+(o.status==='shipped'?'#2f5d2f':'#7a5a12')+';color:#fff'; head.appendChild(st); d.appendChild(head);
      if(o.test){var tul=el('ul'); tul.style.margin='8px 0'; (o.items||[]).forEach(function(i){tul.appendChild(el('li',null,i.qty+' x '+i.name+' - '+i.label));}); d.appendChild(tul); d.appendChild(el('p','hint','Paid '+money(o.total)+(o.discount?' \u00b7 discount -'+money(o.discount):'')+' \u00b7 shipping '+money(o.shipping)+' \u00b7 tax '+money(o.tax)+(o.pickup?' \u00b7 pickup':'')));
        var tem=el('button','btn solid','Send me the test email'); tem.type='button'; var tmm=msgBox(); tem.addEventListener('click',function(){tem.disabled=true;flash(tmm,true,'Sending...');call('order_test_email',{id:o.id}).then(function(r){tem.disabled=false;flash(tmm,true,'Sent to '+r.sent_to+' with the invoice PDF attached.');}).catch(function(e){tem.disabled=false;flash(tmm,false,e.message);});}); var tir=el('div','bar'); tir.appendChild(invLink(o)); tir.appendChild(tem); tir.appendChild(tmm); d.appendChild(tir);
      var tdel=el('button','btn','Delete this test order'); tdel.type='button'; var tdm=msgBox(); var tr=el('div','bar'); tr.appendChild(tdel); tr.appendChild(tdm); d.appendChild(tr);
        tdel.addEventListener('click',function(){tdel.disabled=true;call('order_test_delete',{id:o.id}).then(refresh).catch(function(e){tdel.disabled=false;flash(tdm,false,e.message);});}); return d;}
      head.appendChild(invLink(o));
      var ul=el('ul'); ul.style.margin='8px 0'; (o.items||[]).forEach(function(i){ul.appendChild(el('li',null,i.qty+' x '+i.name+' - '+i.label));});
      if(o.gift){var g=el('li',null,'FREE GIFT TO PACK: '+o.gift); g.style.fontWeight='700'; ul.appendChild(g);} d.appendChild(ul);
      var info=el('p','hint',''); info.style.whiteSpace='pre-line';
      info.textContent=[o.email+(o.phone?' \u00b7 '+o.phone:''),(o.pickup?'LOCAL PICKUP (no shipping address)':addr(o.address).join('\n')),'Paid '+money(o.total)+(o.discount?' \u00b7 discount -'+money(o.discount)+(o.code?' ('+o.code+')':''):'')+' \u00b7 shipping '+money(o.shipping)+' \u00b7 tax '+money(o.tax),'Stripe: '+o.id].join('\n');
      d.appendChild(info);
      var rf=el('div','row'); rf.style.gridTemplateColumns='repeat(auto-fill,minmax(180px,1fr))';
      var ra=inp('number',o.refunded>0?String(o.refunded):'',{min:0,step:'0.01',placeholder:'Amount refunded'});
      var rb=el('button','btn','Save refund'); rb.type='button'; var fb=el('button','btn','Full refund'); fb.type='button'; var rm=msgBox();
      function saveRefund(v){rb.disabled=fb.disabled=true;flash(rm,true,'Saving...');call('order_refund',{id:o.id,amount:v}).then(function(){return refresh();}).catch(function(e){rb.disabled=fb.disabled=false;flash(rm,false,e.message);});}
      rb.addEventListener('click',function(){saveRefund(parseFloat(ra.value)||0);}); fb.addEventListener('click',function(){saveRefund(o.total);});
      rf.appendChild(field('Refund you gave (record only, refund in Stripe first)',ra)); d.appendChild(rf);
      var rbar=el('div','bar'); rbar.appendChild(rb); rbar.appendChild(fb); rbar.appendChild(rm); d.appendChild(rbar);
      var f=el('div','row'); f.style.gridTemplateColumns='repeat(auto-fill,minmax(180px,1fr))';
      if(o.pickup){
        var pf=el('div','row'); var pn=el('textarea'); pn.rows=3; pn.maxLength=600; pn.style.width='100%'; pn.placeholder='Pickup address and times, e.g. 123 Main St, Mississauga. Weekdays 5-8 pm, text 647-839-7645 when you arrive.';
        try{pn.value=localStorage.getItem('pickup_note')||'';}catch(e){}
        var pnt=chk('Email the customer',!o.notified); pf.appendChild(field('Pickup details (emailed to the customer)',pn)); pf.appendChild(pnt); d.appendChild(pf);
        var pb=el('button','btn solid',o.status==='shipped'?'Save and resend email':'Mark ready for pickup'); pb.type='button'; var pm=msgBox(); var pr=el('div','bar'); pr.appendChild(pb);
        if(o.status==='shipped'){var pu=el('button','btn','Undo ready'); pu.type='button'; pu.addEventListener('click',function(){pu.disabled=true;call('order_unship',{id:o.id}).then(refresh).catch(function(e){pu.disabled=false;flash(pm,false,e.message);});}); pr.appendChild(pu);}
        pr.appendChild(pm); d.appendChild(pr);
        pb.addEventListener('click',function(){pb.disabled=true;flash(pm,true,'Saving...');try{localStorage.setItem('pickup_note',pn.value);}catch(e){}
          call('order_ship',{id:o.id,carrier:'Local pickup',tracking:'',note:pn.value,notify:pnt.cb.checked}).then(function(r){flash(pm,true,r.emailed?'Marked ready. Email sent to '+o.email+'.':'Marked ready.');return refresh();}).catch(function(e){pb.disabled=false;flash(pm,false,e.message);refresh();});});
        return d;
      }
      var cs=el('select'); CARR.forEach(function(c){var op=el('option',null,c);op.value=c;cs.appendChild(op);}); cs.value=o.carrier||'Canada Post';
      var tn=inp('text',o.tracking||'',{maxlength:40,placeholder:'Tracking number'});
      var nt=chk('Email the customer',!o.notified);
      f.appendChild(field('Carrier',cs)); f.appendChild(field('Tracking number',tn)); f.appendChild(nt); d.appendChild(f);
      var b=el('button','btn solid',o.status==='shipped'?'Save and resend email':'Mark as shipped'); b.type='button'; var mm=msgBox(); var br=el('div','bar'); br.appendChild(b);
      if(o.status==='shipped'){var u=el('button','btn','Undo shipped'); u.type='button'; u.addEventListener('click',function(){u.disabled=true;call('order_unship',{id:o.id}).then(refresh).catch(function(e){u.disabled=false;flash(mm,false,e.message);});}); br.appendChild(u);}
      br.appendChild(mm); d.appendChild(br);
      b.addEventListener('click',function(){
        b.disabled=true; flash(mm,true,'Saving...');
        call('order_ship',{id:o.id,carrier:cs.value,tracking:tn.value,notify:nt.cb.checked}).then(function(r){flash(mm,true,r.emailed?'Marked as shipped. Email sent to '+o.email+'.':'Marked as shipped.');return refresh();}).catch(function(e){b.disabled=false;flash(mm,false,e.message);refresh();});
      });
      return d;
    }
    function draw(){
      list.innerHTML=''; var n=0, qq=q.toLowerCase();
      (S.orders||[]).forEach(function(o){
        if(filt==='todo'&&o.status==='shipped') return; if(filt==='shipped'&&o.status!=='shipped') return;
        if(qq&&(o.name+' '+o.email+' #'+o.number).toLowerCase().indexOf(qq)<0) return;
        n++; list.appendChild(row(o));
      });
      if(!n) list.appendChild(el('p','hint',(S.orders||[]).length?'No orders match.':'No orders yet. New paid orders will appear here.'));
    }
    sel.addEventListener('change',function(){filt=sel.value;draw();}); sb.addEventListener('input',function(){q=sb.value.trim();draw();});
    card.appendChild(list); card.appendChild(m); draw(); return card;
  }

  function promoCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Deal of the month'));
    card.appendChild(el('p','hint','Shows a deal box on the home page, a small "deal" tab in the corner of every page, and a line in the sign-up pop-up. The code must already exist in Discount codes above. "Look" gives the deal its own festive style (snow, hearts, gold sparkle and so on); automatic reads it from the title, so a title with Christmas in it gets the Christmas look. Customers who click Shop now get the code applied automatically. It switches itself off after the end date.'));
    var pr=S.settings.promo||{};
    var row=el('div','row'); row.style.gridTemplateColumns='repeat(auto-fill,minmax(200px,1fr))';
    var on=chk('Show this deal on the site',pr.enabled), t=inp('text',pr.title||'',{maxlength:40}), x=inp('text',pr.text||'',{maxlength:100}), c=inp('text',pr.code||'',{maxlength:30}), e=inp('date',pr.ends||'');
    var th=el('select'); [['','Match the title (automatic)'],['christmas','Christmas: red, green and snow'],['winter','Winter: icy blue and snow'],['newyear','New Year: gold sparkle'],['blackfriday','Black Friday: bold yellow'],['valentine','Valentine\'s: pink hearts'],['spring','Spring: green and blossom'],['plain','Plain']].forEach(function(o){var op=el('option',null,o[1]);op.value=o[0];th.appendChild(op);}); th.value=pr.theme||'';
    row.appendChild(on); row.appendChild(field('Title',t)); row.appendChild(field('Short line',x)); row.appendChild(field('Discount code',c)); row.appendChild(field('Last day (blank = no end)',e)); row.appendChild(field('Look',th)); card.appendChild(row);
    var b=el('button','btn solid','Save'); b.type='button'; var m=msgBox(), bar=el('div','bar'); bar.appendChild(b); bar.appendChild(m); card.appendChild(bar);
    saver(b,m,function(){return call('save_promo',{enabled:on.cb.checked,title:t.value,text:x.value,code:c.value,ends:e.value,theme:th.value});});
    return card;
  }

  function reviewsCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Customer reviews'));
    card.appendChild(el('p','hint','New reviews wait here until you approve them. Only approve real reviews from real customers. You can also add a review a customer sent you by email, text or social media.'));
    var names={}; Object.keys(S.catalog).forEach(function(s){names[s]=S.catalog[s].name;});
    var list=el('div'); var m=msgBox();
    function act(id,op){call('review_action',{id:id,op:op}).then(function(){return call('state');}).then(function(j){S.reviews=j.reviews;draw();}).catch(function(e){flash(m,false,e.message);});}
    function draw(){
      list.innerHTML='';
      if(!S.reviews.length) list.appendChild(el('p','hint','No reviews yet.'));
      S.reviews.forEach(function(r){
        var d=el('div','row'); d.style.gridTemplateColumns='1fr'; 
        d.appendChild(el('strong',null,(r.status==='pending'?'WAITING: ':r.status==='rejected'?'Hidden: ':'Live: ')+names[r.slug]+' - '+r.rating+' stars - '+r.name+' ('+r.date+')'+(r.source==='owner'?' - added by you':'')));
        d.appendChild(el('span',null,(r.title?r.title+' - ':'')+r.text)); if(r.contact) d.appendChild(el('span','used','Email: '+r.contact));
        var bar=el('div','bar'); bar.style.marginTop='4px';
        if(r.status!=='approved'){var a=el('button','btn','Approve'); a.type='button'; a.onclick=function(){act(r.id,'approve');}; bar.appendChild(a);}
        if(r.status==='approved'){var h=el('button','btn','Hide'); h.type='button'; h.onclick=function(){act(r.id,'reject');}; bar.appendChild(h);}
        var x=el('button','x','Delete'); x.type='button'; x.onclick=function(){if(confirm('Delete this review?'))act(r.id,'delete');}; bar.appendChild(x);
        d.appendChild(bar); list.appendChild(d);
      });
    }
    draw(); card.appendChild(list); card.appendChild(m);
    card.appendChild(el('h3',null,'Add a review you received'));
    var f=el('div','row'); f.style.gridTemplateColumns='repeat(auto-fill,minmax(200px,1fr))';
    var prod=el('select'); Object.keys(names).forEach(function(s){var o=el('option',null,names[s]);o.value=s;prod.appendChild(o);});
    var nm=inp('text','',{maxlength:40}), rt=el('select'); [5,4,3,2,1].forEach(function(n){var o=el('option',null,n+' stars');o.value=n;rt.appendChild(o);});
    var ti=inp('text','',{maxlength:80}), tx=el('textarea'); tx.maxLength=1000; tx.style.cssText='width:100%;min-height:90px;background:#0e0e0f;color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:10px;font:400 16px var(--text)';
    f.appendChild(field('Product',prod)); f.appendChild(field('Customer name (first name and initial)',nm)); f.appendChild(field('Rating',rt)); f.appendChild(field('Headline (optional)',ti)); card.appendChild(f); card.appendChild(field('What they said (their own words)',tx));
    var b=el('button','btn solid','Add review'); b.type='button'; var m2=msgBox(), bar2=el('div','bar'); bar2.appendChild(b); bar2.appendChild(m2); card.appendChild(bar2);
    saver(b,m2,function(){return call('add_review',{slug:prod.value,name:nm.value,rating:rt.value,title:ti.value,text:tx.value}).then(function(){nm.value='';ti.value='';tx.value='';return call('state');}).then(function(j){S.reviews=j.reviews;draw();});});
    return card;
  }

  function leadsCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Wholesale applications'));
    var list=el('div'), m=msgBox();
    function act(id,op){call('lead_action',{id:id,op:op}).then(function(){return call('state');}).then(function(j){S.leads=j.leads;draw();}).catch(function(e){flash(m,false,e.message);});}
    function draw(){
      list.innerHTML=''; if(!S.leads.length) list.appendChild(el('p','hint','No applications yet. New ones are also emailed to you.'));
      S.leads.forEach(function(l){
        var d=el('div','row'); d.style.gridTemplateColumns='1fr';
        d.appendChild(el('strong',null,(l.status==='new'?'NEW: ':'Contacted: ')+l.business+' - '+l.contact+' ('+l.date+')'));
        d.appendChild(el('span',null,l.email+' | '+l.phone+' | '+(l.city||'')+' | '+(l.type||'')+' | '+(l.volume||'')+(l.website_url?' | '+l.website_url:'')));
        if(l.message) d.appendChild(el('span','used',l.message));
        if(l.referred_by){
          var rs=l.referral_status||'', yr=(new Date()).getFullYear()+'', n=0, who=l.referred_by.trim().toLowerCase();
          S.leads.forEach(function(o){if(o.referral_status&&(o.referral_status==='qualified'||o.referral_status==='rewarded')&&(o.referral_date||'').slice(0,4)===yr&&o.referred_by&&o.referred_by.trim().toLowerCase()===who)n++;});
          var box=el('div'); box.style.cssText='margin:6px 0;padding:8px 10px;border:1px dashed #8be36c;border-radius:8px';
          box.appendChild(el('strong',null,'Referred by: '+l.referred_by+(rs==='qualified'?'  -  QUALIFIED: rewards owed':rs==='rewarded'?'  -  rewards given'+(l.referral_rewarded_date?' ('+l.referral_rewarded_date+')':''):'  -  waiting for first order')));
          if(l.ref_customer) box.appendChild(el('p','hint','CUSTOMER referral (code belongs to '+l.ref_customer+'). When this store pays a first order of $300 or more, click the button: the customer is emailed a free 2 lb Super Starter Pack code automatically. The new store still gets 6 free 2 lb bags (3 Level Up + 3 Flower Power) as $0 lines on its invoice.'));
          else box.appendChild(el('p','hint','Deal: when this store pays a first order of $300 or more, give BOTH stores 6 free 2 lb bags (3 Level Up + 3 Flower Power): put them as $0 lines on this store\'s invoice and on '+l.referred_by+'\'s next invoice. '+l.referred_by+' has had '+n+' referral reward'+(n===1?'':'s')+' this year.'));
          var rb=el('div','bar');
          if(rs!=='qualified'&&rs!=='rewarded'){var q=el('button','btn solid',l.ref_customer?'First order $300+ paid: send the customer their pack code':'First order $300+ paid: rewards owed'); q.type='button'; q.onclick=function(){act(l.id,'ref_qualified');}; rb.appendChild(q);}
          if(rs==='qualified'&&!l.ref_customer){var g=el('button','btn solid','I gave both stores their 6 bags'); g.type='button'; g.onclick=function(){act(l.id,'ref_rewarded');}; rb.appendChild(g);}
          if(rs){var u=el('button','btn','Undo'); u.type='button'; u.onclick=function(){act(l.id,'ref_reset');}; rb.appendChild(u);}
          box.appendChild(rb); d.appendChild(box);
        }
        var bar=el('div','bar'); bar.style.marginTop='4px';
        var a=el('button','btn',l.status==='new'?'Mark contacted':'Mark new'); a.type='button'; a.onclick=function(){act(l.id,l.status==='new'?'contacted':'new');}; bar.appendChild(a);
        var x=el('button','x','Delete'); x.type='button'; x.onclick=function(){if(confirm('Delete this application?'))act(l.id,'delete');}; bar.appendChild(x);
        d.appendChild(bar); list.appendChild(d);
      });
    }
    draw(); card.appendChild(list); card.appendChild(m); return card;
  }

  function cartsCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Abandoned carts'));
    card.appendChild(el('p','hint','Shoppers who ticked the reminder box and went to checkout. A reminder email goes out about an hour later if they have not ordered. "Send now" emails one straight away.'));
    var list=el('div'), m=msgBox(), lab={pending:'Waiting (reminder due in an hour)',sent:'Reminder sent',paid:'Ordered',skipped:'Skipped',failed:'Email failed (will retry)',expired:'Too old'};
    function load(){call('carts_list',{}).then(function(j){list.innerHTML=''; if(!j.carts.length) list.appendChild(el('p','hint','No saved carts yet.'));
      j.carts.forEach(function(c){var d=el('div','row'); d.style.gridTemplateColumns='1fr';
        d.appendChild(el('strong',null,c.email+' - '+c.count+' item'+(c.count===1?'':'s')+' - '+c.when));
        d.appendChild(el('span','used',(lab[c.status]||c.status)+(c.why?': '+c.why:'')));
        var bar=el('div','bar'); bar.style.marginTop='4px'; var b=el('button','btn','Send reminder now'); b.type='button';
        b.onclick=function(){b.disabled=true;call('carts_send',{token:c.token}).then(function(r){flash(m,r.status==='sent',r.status==='sent'?'Reminder sent to '+c.email+'.':'Not sent: '+(r.why||r.status));load();}).catch(function(e){b.disabled=false;flash(m,false,e.message);});};
        bar.appendChild(b); d.appendChild(bar); list.appendChild(d);});
    }).catch(function(e){flash(m,false,e.message);});}
    load(); var rf=el('button','btn','Refresh'); rf.type='button'; rf.onclick=load; card.appendChild(rf); card.appendChild(list); card.appendChild(m); return card;
  }

  function emailCard(){
    var card=el('div','own-card'); card.appendChild(el('h2',null,'Email list, email test and backup'));
    card.appendChild(el('p','hint','Pop-up signups: '+S.subscribers+'. Customers with an email on a paid order: '+S.customers+'. The download has both, with unsubscribed people marked. Use it in an email tool such as Mailchimp to send newsletters.'));
    var bar=el('div','bar'); var dl=el('a','btn','Download email list (CSV)'); dl.href='/api/admin.php?action=export_subscribers'; bar.appendChild(dl);
    var t=el('button','btn','Send me a test email'); t.type='button'; var m=msgBox();
    t.addEventListener('click',function(){t.disabled=true;flash(m,true,'Sending...');call('test_mail',{}).then(function(j){flash(m,true,'Sent to '+j.to+'. Check your inbox and spam folder.');}).catch(function(e){flash(m,false,e.message);}).then(function(){t.disabled=false;});});
    var bk=el('button','btn','Back up now'); bk.type='button'; bk.addEventListener('click',function(){bk.disabled=true;flash(m,true,'Backing up...');call('backup_now',{}).then(function(j){flash(m,true,j.result);}).catch(function(e){flash(m,false,e.message);}).then(function(){bk.disabled=false;});});
    bar.appendChild(t); bar.appendChild(bk); card.appendChild(bar); card.appendChild(m);
    card.appendChild(el('p','hint','A backup of all your shop data (prices, stock, sales, codes, subscribers, reviews, leads) is saved and emailed to you every Sunday once the daily job is set up. Last backup week: '+(S.last_backup||'none yet')+'.'));
    return card;
  }

  function boot(){
    call('state').then(function(j){
      if(!j||j.auth!==true||!j.catalog){login();return;}
      S=j; csrf=j.csrf; root.innerHTML='';
      var top=el('p'); var out=el('button','btn','Log out'); out.type='button'; out.addEventListener('click',function(){call('logout',{}).then(function(){location.reload();});}); top.appendChild(out); root.appendChild(top);
      var n=0; try{n=Object.keys(S.catalog).length;}catch(e){}
      if(!n) root.appendChild(el('p','lede','No products were found in the shop catalog (api/prices.json may be missing on the server).'));
      [['Orders',ordersCard],['Products and prices',productsCard],['Sales',salesCard],['Shipping rates',shippingCard],['Discount codes',discountsCard],['Abandoned carts',cartsCard],['Deal of the month',promoCard],['Free gift and reminders',settingsCard],['Customer reviews',reviewsCard],['Wholesale applications',leadsCard],['Email list and backup',emailCard]].forEach(function(c){
        try{root.appendChild(c[1]());}catch(e){root.appendChild(el('p','lede','The "'+c[0]+'" section could not load: '+e.message));}
      });
    }).catch(function(e){ if(e.status===401) login(); else if(e.status===503){root.innerHTML='';root.appendChild(el('p','lede',e.message));} else login(e.message); });
  }
  function showFail(msg){root.innerHTML='';root.appendChild(el('p','lede','The admin page could not start: '+msg+' Please send this message to Claude.'));}
  window.addEventListener('error',function(e){showFail((e&&e.message)||'script error');});
  window.addEventListener('unhandledrejection',function(e){showFail((e&&e.reason&&e.reason.message)||'request failed');});
  (function(){var v=document.getElementById('own-ver'); if(v) v.textContent+=' \u00b7 script 15 running';})();
  try{boot();}catch(e){showFail(e.message);}
})();
