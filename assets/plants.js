/* Soft plant silhouettes that fade in and out behind the page. Decorative only. */
(function(){
  if(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches)return;
  if(/^\/(admin|cart|order-complete)\//.test(location.pathname))return;
  var P=[
    '<path d="M50 118V54M50 80C30 78 18 64 16 44c20 0 32 12 34 36zM50 62C68 60 80 46 84 26c-20 2-32 16-34 36z"/>',
    '<path d="M50 118C50 80 50 50 50 12M50 100l-26-14M50 84L20 66M50 68L26 48M50 52L30 34M50 100l26-14M50 84l30-18M50 68l24-20M50 52l20-18"/>',
    '<path d="M50 118V70"/><path d="M50 72C34 74 20 64 16 46c18-2 32 6 34 26zM50 72c16 2 30-8 34-26-18-2-32 6-34 26z"/>',
    '<path d="M50 118V58"/><circle cx="50" cy="40" r="9"/><path d="M50 40m-9 0a9 9 0 0 1-22-8 9 9 0 0 1 14-9M50 31c0-14 22-14 22 2 0 6-8 8-13 7M50 49c-6 14-26 10-22-4M50 49c8 12 28 6 22-6"/>',
    '<path d="M30 118C30 90 26 70 14 46M44 118C44 84 44 60 40 26M58 118C58 84 66 62 78 40M72 118C72 98 76 84 90 66"/>',
    '<path d="M50 118V30M50 96C34 96 26 84 24 70c14 0 24 8 26 26zM50 76c16 0 24-12 26-26-14 0-24 8-26 26zM50 52C38 50 32 40 32 28c12 2 18 12 18 24z"/>'
  ];
  var C=['#8be36c','#ff6db4','#f2d95c','#4aa3ff'];
  var box=document.createElement('div');
  box.setAttribute('aria-hidden','true');
  box.style.cssText='position:absolute;top:0;left:0;width:100%;height:100%;z-index:0;pointer-events:none;overflow:hidden';
  document.body.style.position='relative';document.body.insertBefore(box,document.body.firstChild);
  var last=-1;
  function spawn(){
    var i,c;do{i=Math.floor(Math.random()*P.length)}while(i===last);last=i;
    c=C[Math.floor(Math.random()*C.length)];
    var s=document.createElementNS('http://www.w3.org/2000/svg','svg');
    s.setAttribute('viewBox','0 0 100 120');
    var size=140+Math.random()*180;
    s.setAttribute('width',size);s.setAttribute('height',size*1.2);
    s.innerHTML=P[i];
    var vw=document.documentElement.clientWidth,vh=window.innerHeight,top=(window.pageYOffset||0)+Math.random()*Math.max(0,vh-size*1.2),rot=Math.random()*50-25;
    s.style.cssText='position:absolute;fill:none;stroke:'+c+';stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;opacity:0;transform:rotate('+rot+'deg) scale(.88);transition:opacity 5s ease-in-out,transform 14s ease-out;'
      +'left:'+Math.random()*Math.max(0,vw-size)+'px;top:'+top+'px';
    box.appendChild(s);
    requestAnimationFrame(function(){requestAnimationFrame(function(){s.style.opacity='.2';s.style.transform='rotate('+rot+'deg) scale(1)'})});
    setTimeout(function(){s.style.opacity='0'},8500);
    setTimeout(function(){box.removeChild(s)},14500);
  }
  spawn();setInterval(spawn,7000);
})();

/* Home page: the top banner fades through every product colour. */
(function(){
  var bar=document.querySelector('.topbar[data-colors]');
  if(!bar||window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;
  var cols=bar.getAttribute('data-colors').split(','),fgs=bar.getAttribute('data-fgs').split(','),i=0;
  function go(){
    bar.style.background=cols[i];bar.style.setProperty('--tbfg',fgs[i]);
    i=(i+1)%cols.length;
  }
  setTimeout(function(){go();setInterval(go,3600)},1200);
})();
