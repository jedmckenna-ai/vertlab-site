// Optional analytics; do not send email addresses, form contents or URL query strings.
(() => {
  const id = 'G-ZSNW5ZJGZ2';
  const key = 'vertlab_analytics_consent_v1';
  let started = false;
  const read = () => { try { return localStorage.getItem(key); } catch { return null; } };
  const save = value => { try { localStorage.setItem(key, value); } catch {} };
  const allowed = () => read() === 'accepted' && !navigator.globalPrivacyControl;
  window.vertlabAnalytics = {
    trackLead: location => {
      if (!allowed() || !window.gtag) return;
      window.gtag('event', 'generate_lead', { method: 'waitlist', form_location: location === 'footer' ? 'footer' : 'hero' });
    }
  };
  function start() {
    if (started || !allowed()) return;
    started = true;
    window['ga-disable-' + id] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('consent', 'default', { analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
    window.gtag('js', new Date());
    window.gtag('config', id, {
      allow_google_signals: false, allow_ad_personalization_signals: false,
      page_location: location.origin + location.pathname,
      page_referrer: (() => { try { return document.referrer ? new URL(document.referrer).origin + '/' : ''; } catch { return ''; } })()
    });
    const script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
    document.head.appendChild(script);
  }
  function decline() {
    save('declined');
    window['ga-disable-' + id] = true;
    if (window.gtag) window.gtag('consent', 'update', { analytics_storage: 'denied' });
    document.cookie.split(';').forEach(part => {
      const name = part.split('=')[0].trim();
      if (!/^_ga(?:_|$)/.test(name)) return;
      ['', ';domain=' + location.hostname, ';domain=.vertlab.app'].forEach(domain => {
        document.cookie = name + '=;max-age=0;path=/' + domain + ';SameSite=Lax';
      });
    });
  }
  function choices() {
    if (document.getElementById('analytics-choice')) return;
    const panel = document.createElement('section');
    panel.id = 'analytics-choice';
    panel.setAttribute('aria-label', 'Cookie choices');
    panel.style.cssText = 'position:fixed;bottom:16px;left:16px;right:16px;margin:auto;max-width:560px;padding:20px;background:#fff;color:#26352e;border:1px solid #d4ddd6;border-radius:16px;box-shadow:0 4px 24px #0002;z-index:10000;font:16px/1.5 system-ui';
    panel.innerHTML = '<p style="margin:0 0 12px">We use optional analytics cookies to improve this website. <a href="/privacy/">Privacy policy</a></p><div style="display:flex;gap:12px;flex-wrap:wrap"><button type="button" data-choice="accept">Accept</button><button type="button" data-choice="decline">Decline</button></div>';
    panel.querySelectorAll('button').forEach(button => {
      button.style.cssText = 'padding:10px 16px;border:1px solid #607c67;border-radius:8px;background:#fff;color:#26352e;cursor:pointer;font:inherit';
      button.addEventListener('click', () => {
        if (button.dataset.choice === 'accept') {
          save('accepted'); window['ga-disable-' + id] = false;
          if (started && window.gtag && !navigator.globalPrivacyControl) window.gtag('consent', 'update', { analytics_storage: 'granted' });
          start();
        } else decline();
        panel.remove();
      });
    });
    document.body.appendChild(panel);
  }
  function init() {
    document.querySelectorAll('[data-cookie-settings]').forEach(control => control.addEventListener('click', choices));
    if (navigator.globalPrivacyControl) decline();
    else if (allowed()) start();
    else if (!read()) choices();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
  else init();
})();
