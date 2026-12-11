// ============================================================================
// VertLab Website — Interactive Hero Phones, Physics Demo, LeCoach, Waitlist & Support
// ============================================================================

const GRAVITY = 9.80665;
const METERS_TO_INCHES = 39.37007874;
const SUPPORT_EMAIL = 'support@vertlab.app';
const WAITLIST_STORAGE_KEY = 'vertlab_waitlist_email_v1';

document.addEventListener('DOMContentLoaded', () => {
  initMobileNav();
  initHeroPhoneFocus();
  initPhysicsLab();
  initLeCoachDemo();
  initWaitlistForms();
  initContactModal();
  initSupportForm();
  initCopyEmailButtons();
});

function initMobileNav() {
  const btn = document.getElementById('mobile-menu-toggle');
  const drawer = document.getElementById('mobile-drawer');
  if (btn && drawer) {
    btn.addEventListener('click', () => {
      const isOpen = drawer.classList.toggle('open');
      btn.setAttribute('aria-expanded', String(isOpen));
    });

    drawer.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => {
        drawer.classList.remove('open');
        btn.setAttribute('aria-expanded', 'false');
      });
    });
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && drawer?.classList.contains('open')) {
      drawer.classList.remove('open');
      btn?.setAttribute('aria-expanded', 'false');
    }
  });
}

function initHeroPhoneFocus() {
  const phones = document.querySelectorAll('.hero-visual .phone');
  phones.forEach((phone) => {
    phone.addEventListener('click', () => {
      phones.forEach((p) => p.classList.remove('front'));
      phone.classList.add('front');
    });
  });
}

function initPhysicsLab() {
  const presets = {
    standing_2ft: { takeoffFrame: 78, landingFrame: 170, fps: 120 },
    running_2ft: { takeoffFrame: 154, landingFrame: 348, fps: 240 },
    running_1ft: { takeoffFrame: 162, landingFrame: 364, fps: 240 },
  };

  let state = { ...presets.standing_2ft };

  const heightEl = document.getElementById('lab-height');
  const airtimeEl = document.getElementById('lab-airtime');
  const takeoffEl = document.getElementById('lab-takeoff-frame');
  const landingEl = document.getElementById('lab-landing-frame');
  const formulaEl = document.getElementById('lab-formula');

  if (!heightEl) return;

  function render() {
    const frameMs = 1000 / state.fps;
    const takeoffMs = state.takeoffFrame * frameMs;
    const landingMs = state.landingFrame * frameMs;
    const airtimeSec = Math.max(0.1, (landingMs - takeoffMs) / 1000);
    const meters = 0.125 * GRAVITY * airtimeSec * airtimeSec;
    const inches = meters * METERS_TO_INCHES;
    const cm = meters * 100;

    heightEl.textContent = `${inches.toFixed(1)}"`;
    if (airtimeEl) airtimeEl.textContent = `${airtimeSec.toFixed(3)} s`;
    if (takeoffEl) takeoffEl.textContent = `fr ${state.takeoffFrame} (${Math.round(takeoffMs)}ms)`;
    if (landingEl) landingEl.textContent = `fr ${state.landingFrame} (${Math.round(landingMs)}ms)`;
    if (formulaEl) {
      formulaEl.textContent = `Interactive demo · ${inches.toFixed(1)}" (${cm.toFixed(1)} cm) from ${airtimeSec.toFixed(3)} s airtime`;
    }
  }

  document.querySelectorAll('[data-jump-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const key = btn.getAttribute('data-jump-preset');
      if (!key || !presets[key]) return;
      document
        .querySelectorAll('[data-jump-preset]')
        .forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state = { ...presets[key] };
      render();
    });
  });

  document.getElementById('takeoff-minus')?.addEventListener('click', () => {
    state.takeoffFrame = Math.max(10, state.takeoffFrame - 1);
    render();
  });
  document.getElementById('takeoff-plus')?.addEventListener('click', () => {
    if (state.takeoffFrame < state.landingFrame - 10) {
      state.takeoffFrame += 1;
      render();
    }
  });
  document.getElementById('landing-minus')?.addEventListener('click', () => {
    if (state.landingFrame > state.takeoffFrame + 10) {
      state.landingFrame -= 1;
      render();
    }
  });
  document.getElementById('landing-plus')?.addEventListener('click', () => {
    state.landingFrame += 1;
    render();
  });

  render();
}

function initLeCoachDemo() {
  const reports = {
    standing: {
      score: '27.1"',
      delta: '↑ +2.3" (+9.3%)',
      badge: 'Standing 2-Ft',
      weakness: 'Shallow dip, early arm swing, limited hip extension',
      improvement: '+2.3" in 4 weeks, sharper takeoff speed and knee drive',
      focus: 'Build eccentric strength and explosive hip extension',
    },
    approach: {
      score: '31.6"',
      delta: '↑ +2.8" (+9.7%)',
      badge: 'Running 1-Ft',
      weakness: 'Short penultimate stride reducing horizontal-to-vertical transfer',
      improvement: 'Cleaner block-foot plant and higher peak airtime',
      focus: 'Penultimate rhythm drills paired with reactive pogo bounds',
    },
    power: {
      score: '29.4"',
      delta: '↑ +1.9" (+6.9%)',
      badge: 'Power Block',
      weakness: 'Slower turnaround at the bottom of the countermovement',
      improvement: 'Higher jump consistency across weekly retests',
      focus: 'Contrast strength + crisp depth jumps 3 sessions/week',
    },
  };

  const scoreEl = document.getElementById('lecoach-score');
  const deltaEl = document.getElementById('lecoach-delta');
  const badgeEl = document.getElementById('lecoach-badge');
  const weakEl = document.getElementById('lecoach-weakness');
  const impEl = document.getElementById('lecoach-improvement');
  const focusEl = document.getElementById('lecoach-focus');

  if (!weakEl) return;

  document.querySelectorAll('[data-lecoach-report]').forEach((chip) => {
    chip.addEventListener('click', () => {
      const key = chip.getAttribute('data-lecoach-report');
      const data = key ? reports[key] : null;
      if (!data) return;

      document
        .querySelectorAll('[data-lecoach-report]')
        .forEach((c) => c.classList.remove('active'));
      chip.classList.add('active');

      if (scoreEl) scoreEl.textContent = data.score;
      if (deltaEl) deltaEl.textContent = data.delta;
      if (badgeEl) badgeEl.textContent = data.badge;
      if (weakEl) weakEl.textContent = data.weakness;
      if (impEl) impEl.textContent = data.improvement;
      if (focusEl) focusEl.textContent = data.focus;
    });
  });
}

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email);
}

function initWaitlistForms() {
  document.querySelectorAll('[data-waitlist-form]').forEach((form, index) => {
    const status = form.parentElement?.querySelector('[data-waitlist-status]');
    // Old versions only stored an email locally; never treat that as a saved signup.
    if (status) status.textContent = '';
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const input = form.querySelector('input[type="email"]');
      const button = form.querySelector('button[type="submit"]');
      const email = input?.value.trim() || '';
      if (!isValidEmail(email)) {
        if (status) status.textContent = 'Please enter a valid email address.';
        input?.focus(); return;
      }
      button.disabled = true;
      if (status) status.textContent = 'Saving your email...';
      try {
        const response = await fetch('https://oetgsxxbolrhhhesagae.supabase.co/functions/v1/website-waitlist', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({email, source: index === 0 ? 'hero' : 'footer', website: form.querySelector('[name="website"]')?.value || ''})
        });
        const result = await response.json();
        if (!response.ok || !result.ok) throw new Error(result.error || 'Could not save your email. Please try again.');
        if (status) status.textContent = "You're on the VertLab early access list. We'll email you on launch day.";
        window.gtag?.('event', 'generate_lead', {method:'waitlist',form_location:index === 0 ? 'hero' : 'footer'});
        form.reset();
      } catch (error) {
        if (status) status.textContent = error.message || 'Could not save your email. Please try again.';
      } finally {button.disabled = false;}
    });
  });
}

function initContactModal() {
  const modal = document.getElementById('contact-modal');
  const closeBtn = document.getElementById('modal-close-btn');
  const titleEl = document.getElementById('modal-title');
  const form = document.getElementById('modal-contact-form');
  const statusEl = document.getElementById('modal-status');

  document.querySelectorAll('[data-open-modal]').forEach((trigger) => {
    trigger.addEventListener('click', (e) => {
      e.preventDefault();
      if (titleEl) titleEl.textContent = trigger.getAttribute('data-open-modal') || 'Contact VertLab Support';
      if (statusEl) statusEl.textContent = '';
      modal?.classList.add('open');
    });
  });

  closeBtn?.addEventListener('click', () => modal?.classList.remove('open'));
  modal?.addEventListener('click', (e) => {
    if (e.target === modal) modal.classList.remove('open');
  });

  form?.addEventListener('submit', (e) => {
    e.preventDefault();
    const emailInput = document.getElementById('modal-email');
    const msgInput = document.getElementById('modal-message');
    const email = emailInput ? emailInput.value.trim() : '';
    const message = msgInput ? msgInput.value.trim() : '';
    if (!isValidEmail(email) || !message) {
      if (statusEl) statusEl.textContent = 'Please enter a valid email and message.';
      return;
    }
    const subject = encodeURIComponent(titleEl?.textContent || 'VertLab Support');
    const body = encodeURIComponent(`From: ${email}\n\n${message}`);
    window.location.href = `mailto:${SUPPORT_EMAIL}?subject=${subject}&body=${body}`;
    if (statusEl) {
      statusEl.textContent = `Opening your email client to send to ${SUPPORT_EMAIL}.`;
    }
  });
}

function initSupportForm() {
  const form = document.getElementById('support-page-form');
  if (!form) return;
  const statusEl = document.getElementById('support-form-status');

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const topicEl = document.getElementById('support-topic');
    const emailEl = document.getElementById('support-email');
    const msgEl = document.getElementById('support-message');
    const topic = topicEl ? topicEl.value : 'General Support';
    const email = emailEl ? emailEl.value.trim() : '';
    const message = msgEl ? msgEl.value.trim() : '';

    if (!isValidEmail(email) || !message) {
      if (statusEl) statusEl.textContent = 'Please enter a valid email address and describe how we can help.';
      return;
    }

    const subject = encodeURIComponent(`VertLab Support — ${topic}`);
    const body = encodeURIComponent(`Reply-To: ${email}\nTopic: ${topic}\n\n${message}`);
    window.location.href = `mailto:${SUPPORT_EMAIL}?subject=${subject}&body=${body}`;
    if (statusEl) {
      statusEl.textContent = `Opening your email app addressed to ${SUPPORT_EMAIL}. You can also email us directly anytime.`;
    }
  });
}

function initCopyEmailButtons() {
  document.querySelectorAll('[data-copy-email]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const email = btn.getAttribute('data-copy-email') || SUPPORT_EMAIL;
      try {
        await navigator.clipboard.writeText(email);
        const orig = btn.textContent;
        btn.textContent = 'Copied!';
        setTimeout(() => {
          btn.textContent = orig;
        }, 1800);
      } catch {
        window.location.href = `mailto:${email}`;
      }
    });
  });
}
