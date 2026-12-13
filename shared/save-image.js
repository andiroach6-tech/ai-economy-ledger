/* Adds a "Download image" button to a ledger page. It saves the page as it is
   drawn right now (filters, selections and open rows included) as a PNG, at the
   full width of the chart even where the screen has to scroll it.
   Needs shared/html-to-image.js loaded first. */
(function(){
  'use strict';
  var page=(location.pathname.replace(/\/index\.html$/,'').replace(/\/$/,'').split('/').pop()||'ledger');
  var css=document.createElement('style');
  css.textContent=
    '.save-img{position:fixed;right:16px;bottom:16px;z-index:20;background:var(--bg,#000);color:var(--fg,#fff);'+
    'border:1.5px solid var(--fg,#fff);border-radius:999px;padding:9px 16px;font:inherit;font-size:13px;font-weight:600;cursor:pointer}'+
    '.save-img:hover,.save-img:focus-visible{background:var(--fg,#fff);color:var(--bg,#000)}'+
    '.save-img[disabled]{opacity:.6;cursor:progress}'+
    'html.saving .scroller{overflow:visible !important}'+
    'html.saving .tip{display:none !important}'+
    '@media print{.save-img{display:none}}';
  document.head.appendChild(css);

  var btn=document.createElement('button');
  btn.type='button'; btn.className='save-img'; btn.textContent='Download image';
  btn.setAttribute('aria-label','Download this view as an image');
  document.body.appendChild(btn);

  function frame(){ return new Promise(function(r){ requestAnimationFrame(function(){ requestAnimationFrame(r); }); }); }
  function stamp(){ var d=new Date(), p=function(n){return String(n).padStart(2,'0');}; return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate()); }

  async function save(){
    if(!window.htmlToImage){ alert('The image tool did not load. Reload the page and try again.'); return; }
    var html=document.documentElement, body=document.body, label=btn.textContent;
    var prev={w:body.style.width, mw:body.style.minWidth, x:window.scrollX, y:window.scrollY};
    btn.disabled=true; btn.textContent='Preparing…';
    try{
      // Lay the page out at the full width of its widest chart, so nothing is cut off at the scroll edge.
      var need=body.clientWidth;
      document.querySelectorAll('.scroller').forEach(function(s){
        if(s.offsetParent===null) return;
        var cs=getComputedStyle(body), pad=parseFloat(cs.paddingLeft)+parseFloat(cs.paddingRight);
        need=Math.max(need, s.scrollWidth+pad);
      });
      html.classList.add('saving');
      body.style.width=need+'px'; body.style.minWidth=need+'px';
      if(document.fonts&&document.fonts.ready) await document.fonts.ready;
      await frame();
      var w=Math.ceil(body.scrollWidth), h=Math.ceil(body.scrollHeight);
      // Twice the screen resolution, reduced for very large views so browsers do not refuse the canvas.
      var ratio=Math.min(2, 14000/Math.max(w,h), Math.sqrt(60e6/(w*h)));
      var opts={width:w, height:h, pixelRatio:ratio,
        backgroundColor:getComputedStyle(body).backgroundColor||'#000000',
        style:{margin:'0'},
        filter:function(n){ return !(n.classList&&(n.classList.contains('save-img')||n.classList.contains('tip'))); }};
      await window.htmlToImage.toCanvas(body, opts);        // first pass warms fonts and images (Safari needs it)
      var blob=await window.htmlToImage.toBlob(body, opts);
      if(!blob) throw new Error('empty image');
      var a=document.createElement('a');
      a.href=URL.createObjectURL(blob); a.download='ai-economy-ledger-'+page+'-'+stamp()+'.png';
      a.addEventListener('click', function(ev){ ev.stopPropagation(); });
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function(){ URL.revokeObjectURL(a.href); }, 4000);
    }catch(e){
      console.error(e);
      alert('Could not make the image in this browser. Try Chrome, Edge or Firefox, or take a screenshot.');
    }finally{
      html.classList.remove('saving');
      body.style.width=prev.w; body.style.minWidth=prev.mw;
      window.scrollTo(prev.x, prev.y);
      btn.disabled=false; btn.textContent=label;
    }
  }
  // Pages clear a selection when the background is clicked; a click on this button is not one of those.
  btn.addEventListener('click', function(ev){ ev.stopPropagation(); save(); });
})();
