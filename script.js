// ============================================================================
// VertLab Website — Interactive Dual Phones, Physics Frame Lab & AI Coach Demo
// ============================================================================

const GRAVITY = 9.80665;
const METERS_TO_INCHES = 39.37007874;

document.addEventListener('DOMContentLoaded', () => {
  initMobileNav();
  initHeroPhoneFocus();
  initPhysicsLab();
  initCoachDemo();
  initTrialModal();
});

function initMobileNav() {
  const btn = document.getElementById('mobile-menu-toggle');
  const nav = document.getElementById('main-nav-links');
  if (!btn || !nav) return;

  btn.addEventListener('click', () => {
    const isOpen = nav.classList.toggle('mobile-open');
    btn.setAttribute('aria-expanded', String(isOpen));
    btn.textContent = isOpen ? 'Close' : 'Menu';
  });

  nav.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => {
      nav.classList.remove('mobile-open');
      btn.setAttribute('aria-expanded', 'false');
      btn.textContent = 'Menu';
    });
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

  function render() {
    const frameMs = 1000 / state.fps;
    const takeoffMs = state.takeoffFrame * frameMs;
    const landingMs = state.landingFrame * frameMs;
    const airtimeSec = Math.max(0.1, (landingMs - takeoffMs) / 1000);
    const meters = 0.125 * GRAVITY * airtimeSec * airtimeSec;
    const inches = meters * METERS_TO_INCHES;
    const cm = meters * 100;

    if (heightEl) heightEl.textContent = `${inches.toFixed(1)}"`;
    if (airtimeEl) airtimeEl.textContent = `${airtimeSec.toFixed(3)} s`;
    if (takeoffEl) takeoffEl.textContent = `fr ${state.takeoffFrame} (${Math.round(takeoffMs)}ms)`;
    if (landingEl) landingEl.textContent = `fr ${state.landingFrame} (${Math.round(landingMs)}ms)`;
    if (formulaEl) {
      formulaEl.textContent = `${state.fps} FPS · h = 1/8·g·(${airtimeSec.toFixed(
        3,
      )}s)² = ${inches.toFixed(1)}" (${cm.toFixed(1)} cm)`;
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

function initCoachDemo() {
  const responses = {
    limiters: {
      question: "What's limiting my vertical right now?",
      lead: 'From your 28.4" analysis:',
      bullets: [
        'Knee bend reversal (78°) — speed up eccentric turnaround',
        'Hip extension stalled at 166° (target 175°+)',
        'Arm swing index 72/100 — drive wrists higher at takeoff',
      ],
    },
    plyos: {
      question: 'How should I train plyos this week?',
      lead: 'For your 28.4" → 35" power block:',
      bullets: [
        'Box Jumps 4×5 + Depth Jumps 3×5 twice weekly when fresh',
        'Pair with Trap Bar Deadlifts (4×5) for concentric force',
        'Rest 2–3 min between sets for maximal jump intent',
      ],
    },
    penultimate: {
      question: 'How do I fix my penultimate step?',
      lead: 'Your running 2-foot plant measured 135°:',
      bullets: [
        'Elongate your second-to-last stride & drop hips lower',
        'Plant your block foot ahead of your hips to redirect upward',
        'Run 4×4 Penultimate Approach Drills before jump days',
      ],
    },
  };

  const qEl = document.getElementById('coach-demo-question');
  const leadEl = document.getElementById('coach-demo-lead');
  const listEl = document.getElementById('coach-demo-bullets');

  document.querySelectorAll('[data-coach-prompt]').forEach((chip) => {
    chip.addEventListener('click', () => {
      const key = chip.getAttribute('data-coach-prompt');
      const data = key ? responses[key] : null;
      if (!data) return;

      document
        .querySelectorAll('[data-coach-prompt]')
        .forEach((c) => c.classList.remove('active'));
      chip.classList.add('active');

      if (qEl) qEl.textContent = data.question;
      if (leadEl) leadEl.textContent = data.lead;
      if (listEl) {
        listEl.innerHTML = data.bullets.map((b) => `<li>${b}</li>`).join('');
      }
    });
  });
}

function initTrialModal() {
  const modal = document.getElementById('trial-modal');
  const closeBtn = document.getElementById('modal-close-btn');
  const titleEl = document.getElementById('modal-title');
  const form = document.getElementById('trial-form');
  const statusEl = document.getElementById('modal-status');

  function openModal(customTitle) {
    if (!modal) return;
    if (titleEl && customTitle) titleEl.textContent = customTitle;
    if (statusEl) statusEl.textContent = '';
    modal.classList.add('open');
  }

  function closeModal() {
    modal?.classList.remove('open');
  }

  document.querySelectorAll('[data-open-trial]').forEach((trigger) => {
    trigger.addEventListener('click', (e) => {
      e.preventDefault();
      const label = trigger.getAttribute('data-open-trial') || 'Start Your 3-Day Free Trial';
      openModal(label);
    });
  });

  closeBtn?.addEventListener('click', closeModal);
  modal?.addEventListener('click', (e) => {
    if (e.target === modal) closeModal();
  });

  form?.addEventListener('submit', (e) => {
    e.preventDefault();
    const emailInput = document.getElementById('trial-email');
    const platformInput = document.getElementById('trial-platform');
    const email = emailInput ? emailInput.value.trim() : '';
    const platform = platformInput ? platformInput.value : 'iOS';
    if (!email) return;

    if (statusEl) {
      statusEl.textContent = `You're in for VertLab ${platform} (${email}). Your 3-day free trial download link will arrive shortly.`;
    }
    form.reset();
  });
}
