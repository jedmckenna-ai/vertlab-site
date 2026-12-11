(() => {
 const key='vertlab_analytics_consent_v1';
 function start(){
  window.dataLayer=window.dataLayer||[];window.gtag=function(){window.dataLayer.push(arguments);};
  window.gtag('js',new Date());window.gtag('config','G-ZSNW5ZJGZ2',{allow_google_signals:false,allow_ad_personalization_signals:false});
  const s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id=G-ZSNW5ZJGZ2';document.head.appendChild(s);
 }
 document.addEventListener('DOMContentLoaded',()=>{
  let consent;try{consent=localStorage.getItem(key);}catch{}
  if(consent==='accepted'){start();return;}if(consent==='declined')return;
  const banner=document.createElement('div');banner.setAttribute('role','region');banner.setAttribute('aria-label','Analytics preferences');
  banner.style.cssText='position:fixed;bottom:16px;left:16px;right:16px;z-index:9999;background:white;color:#202020;padding:16px;border:1px solid #ddd;border-radius:12px;box-shadow:0 3px 20px #0002;display:flex;gap:12px;align-items:center;flex-wrap:wrap;font:14px system-ui';
  const text=document.createElement('span');text.textContent='Allow Google Analytics to help us understand visits and improve VertLab? ';banner.append(text);
  const link=document.createElement('a');link.href='/privacy/';link.textContent='Privacy policy';banner.append(link);
  for(const [label,value] of [['Allow analytics','accepted'],['No thanks','declined']]){const b=document.createElement('button');b.textContent=label;b.style.cssText='padding:10px 14px;border:1px solid #bbb;border-radius:6px;background:#fff;color:#111;cursor:pointer';b.onclick=()=>{try{localStorage.setItem(key,value);}catch{}banner.remove();if(value==='accepted')start();};banner.append(b);}
  document.body.append(banner);
 });
})();
