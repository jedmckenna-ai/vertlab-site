// ============================================================================
// VertLab Website — Interactive Hero Phones, Frame Check, Coach & Early Access
// ============================================================================

const GRAVITY = 9.80665;
const METERS_TO_INCHES = 39.37007874;

document.addEventListener('DOMContentLoaded', () => {
  initMobileNav();
  initHeroPhoneFocus();
  initPhysicsLab();
  initCoachDemo();
  initWaitlistForms();
  initContactModal();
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

function initCoachDemo() {
  const responses = {
    limiters: {
      question: "What's limiting my vertical right now?",
      lead: 'From your latest jump analysis:',
      bullets: [
        'Quicker turnaround out of your countermovement (78°)',
        'Drive through full hip extension at takeoff (166°)',
      ],
    },
    plyos: {
      question: 'How should I train plyos this week?',
      lead: 'For your current power block:',
      bullets: [
        'Box Jumps 4×5 + Depth Jumps 3×5 twice weekly when fresh',
        'Pair with Trap Bar Deadlifts (4×5) for explosive strength',
      ],
    },
    penultimate: {
      question: 'How do I improve my approach?',
      lead: 'From your latest running jump:',
      bullets: [
        'Elongate your penultimate stride and stay low into the plant',
        'Plant your block foot firmly to redirect speed upward',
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

function initWaitlistForms() {
  document.querySelectorAll('[data-waitlist-form]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const input = form.querySelector('input[type="email"]');
      const status =
        form.parentElement?.querySelector('[data-waitlist-status]') ?? null;
      const email = input ? input.value.trim() : '';
      if (!email || !email.includes('@')) {
        if (status) status.textContent = 'Please enter a valid email address.';
        return;
      }
      if (status) {
        status.textContent = `You're on the VertLab early access list (${email}). We'll email you on launch day.`;
      }
      form.reset();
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
      if (titleEl) titleEl.textContent = trigger.getAttribute('data-open-modal') || 'Contact VertLab';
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
    if (statusEl) statusEl.textContent = 'Message received! The VertLab team will follow up soon.';
    form.reset();
  });
}
