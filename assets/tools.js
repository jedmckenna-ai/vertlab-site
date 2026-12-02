// ============================================================================
// VertLab Free Interactive SEO Calculators & Tools Engine
// Deterministic equations with transparent assumptions & units support.
// ============================================================================

const VERTLAB_G = 9.80665;
const IN_TO_CM = 2.54;
const LB_TO_KG = 0.45359237;

document.addEventListener('DOMContentLoaded', () => {
  initVerticalJumpCalculator();
  initDunkCalculator();
  initAirtimeCalculator();
  initPercentileCalculator();
  initStandingReachCalculator();
  initProgramGenerator();
  initJumpPowerCalculator();
});

function numVal(id, fallback = 0) {
  const el = document.getElementById(id);
  if (!el) return fallback;
  const v = parseFloat(el.value);
  return Number.isFinite(v) ? v : fallback;
}

function setText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
}

/* ---------- 1. Vertical Jump Calculator ---------- */
function initVerticalJumpCalculator() {
  const root = document.getElementById('tool-vertical-jump');
  if (!root) return;

  let unit = 'imperial';
  const unitBtns = root.querySelectorAll('[data-unit]');
  const reachLabel = document.getElementById('vj-reach-label');
  const touchLabel = document.getElementById('vj-touch-label');
  const reachInput = document.getElementById('vj-reach');
  const touchInput = document.getElementById('vj-touch');

  function compute() {
    const reachRaw = numVal('vj-reach', 0);
    const touchRaw = numVal('vj-touch', 0);
    const diff = Math.max(0, touchRaw - reachRaw);

    const inches = unit === 'imperial' ? diff : diff / IN_TO_CM;
    const cm = unit === 'imperial' ? diff * IN_TO_CM : diff;
    const meters = cm / 100;
    const estAirtime = meters > 0 ? Math.sqrt((8 * meters) / VERTLAB_G) : 0;
    const takeoffVel = meters > 0 ? Math.sqrt(2 * VERTLAB_G * meters) : 0;

    setText('vj-res-main', unit === 'imperial' ? `${inches.toFixed(1)}"` : `${cm.toFixed(1)} cm`);
    setText(
      'vj-res-sub',
      unit === 'imperial'
        ? `${cm.toFixed(1)} cm (${meters.toFixed(2)} m)`
        : `${inches.toFixed(1)} inches (${meters.toFixed(2)} m)`,
    );
    setText('vj-res-airtime', `${estAirtime.toFixed(2)} s`);
    setText('vj-res-vel', `${takeoffVel.toFixed(2)} m/s`);

    const rimGap = 120 - (unit === 'imperial' ? touchRaw : touchRaw / IN_TO_CM);
    if (rimGap <= 0) {
      setText(
        'vj-res-note',
        `Your max touch is ${Math.abs(rimGap).toFixed(1)}" above a standard 10-foot (120") basketball rim.`,
      );
    } else {
      setText(
        'vj-res-note',
        `You are ${rimGap.toFixed(1)}" below a standard 10-foot (120") basketball rim. Re-test every 2–4 weeks under identical conditions.`,
      );
    }
  }

  unitBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const next = btn.getAttribute('data-unit');
      if (!next || next === unit) return;
      unitBtns.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (next === 'metric') {
        reachInput.value = (numVal('vj-reach', 94) * IN_TO_CM).toFixed(1);
        touchInput.value = (numVal('vj-touch', 120) * IN_TO_CM).toFixed(1);
        if (reachLabel) reachLabel.textContent = 'Standing Reach (cm)';
        if (touchLabel) touchLabel.textContent = 'Max Jump Touch (cm)';
      } else {
        reachInput.value = (numVal('vj-reach', 238.8) / IN_TO_CM).toFixed(1);
        touchInput.value = (numVal('vj-touch', 304.8) / IN_TO_CM).toFixed(1);
        if (reachLabel) reachLabel.textContent = 'Standing Reach (inches)';
        if (touchLabel) touchLabel.textContent = 'Max Jump Touch (inches)';
      }
      unit = next;
      compute();
    });
  });

  ['vj-reach', 'vj-touch'].forEach((id) =>
    document.getElementById(id)?.addEventListener('input', compute),
  );
  compute();
}

/* ---------- 2. Dunk Calculator ---------- */
function initDunkCalculator() {
  const root = document.getElementById('tool-dunk');
  if (!root) return;

  function compute() {
    const reachIn = numVal('dunk-reach', 96);
    const rimFt = numVal('dunk-rim', 10);
    const clearanceIn = numVal('dunk-clearance', 6);
    const currentVertIn = numVal('dunk-current', 25);

    const rimIn = rimFt * 12;
    const touchRimReq = Math.max(0, rimIn - reachIn);
    const dunkReq = Math.max(0, rimIn + clearanceIn - reachIn);
    const remainingGap = dunkReq - currentVertIn;

    setText('dunk-res-req', `${dunkReq.toFixed(1)}"`);
    setText(
      'dunk-res-sub',
      `${(dunkReq * IN_TO_CM).toFixed(1)} cm required with ${clearanceIn.toFixed(1)}" ball clearance above a ${rimFt.toFixed(1)} ft rim`,
    );
    setText('dunk-res-rim', `${touchRimReq.toFixed(1)}"`);
    setText(
      'dunk-res-gap',
      remainingGap <= 0
        ? `+${Math.abs(remainingGap).toFixed(1)}" surplus`
        : `${remainingGap.toFixed(1)}" to go`,
    );

    setText(
      'dunk-res-note',
      remainingGap <= 0
        ? 'Your current jump height meets this planning target. Focus on ball control, gather timing, and controlled rim finishes.'
        : `Under this ${clearanceIn.toFixed(1)}" clearance assumption, you need roughly ${remainingGap.toFixed(1)}" more approach vertical. Hand size, ball control, and one-hand vs. two-hand finish style can shift required clearance.`,
    );
  }

  ['dunk-reach', 'dunk-rim', 'dunk-clearance', 'dunk-current'].forEach((id) =>
    document.getElementById(id)?.addEventListener('input', compute),
  );
  compute();
}

/* ---------- 3. Airtime Calculator ---------- */
function initAirtimeCalculator() {
  const root = document.getElementById('tool-airtime');
  if (!root) return;

  let mode = 'seconds';
  const secGroup = document.getElementById('air-sec-group');
  const frameGroup = document.getElementById('air-frame-group');

  function compute() {
    let t = 0;
    let frameNote = 'Assumes equal centre-of-mass height at takeoff and landing.';

    if (mode === 'seconds') {
      t = Math.max(0, numVal('air-seconds', 0.72));
    } else {
      const frames = Math.max(0, numVal('air-frames', 86));
      const fps = Math.max(1, numVal('air-fps', 120));
      t = frames / fps;
      const errSec = 1 / fps;
      const hHigh = (0.125 * VERTLAB_G * Math.pow(t + errSec, 2)) * 39.37007874;
      const hLow = (0.125 * VERTLAB_G * Math.pow(Math.max(0, t - errSec), 2)) * 39.37007874;
      frameNote = `At ${fps} FPS, a ±1 frame timing difference shifts this estimate by roughly ±${((hHigh - hLow) / 2).toFixed(1)}".`;
    }

    const meters = 0.125 * VERTLAB_G * t * t;
    const inches = meters * 39.37007874;
    const cm = meters * 100;
    const takeoffVel = 0.5 * VERTLAB_G * t;

    setText('air-res-in', `${inches.toFixed(1)}"`);
    setText('air-res-cm', `${cm.toFixed(1)} cm (${meters.toFixed(3)} m)`);
    setText('air-res-time', `${t.toFixed(3)} s`);
    setText('air-res-vel', `${takeoffVel.toFixed(2)} m/s`);
    setText('air-res-note', frameNote);
  }

  root.querySelectorAll('[data-air-mode]').forEach((btn) => {
    btn.addEventListener('click', () => {
      mode = btn.getAttribute('data-air-mode') || 'seconds';
      root.querySelectorAll('[data-air-mode]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (secGroup) secGroup.style.display = mode === 'seconds' ? 'block' : 'none';
      if (frameGroup) frameGroup.style.display = mode === 'frames' ? 'block' : 'none';
      compute();
    });
  });

  ['air-seconds', 'air-frames', 'air-fps'].forEach((id) =>
    document.getElementById(id)?.addEventListener('input', compute),
  );
  compute();
}

/* ---------- 4. Vertical Jump Percentile Calculator ---------- */
function initPercentileCalculator() {
  const root = document.getElementById('tool-percentile');
  if (!root) return;

  // Illustrative reference cohorts grounded in published sport-science summaries
  // (clearly labeled with cohort, test protocol, and uncertainty caveats)
  const cohorts = {
    adult_male_rec: {
      label: 'Recreation-Active Adult Men (Standing Jump-and-Reach)',
      mean: 20.5,
      sd: 4.0,
      note: 'Approximate reference distribution for healthy recreationally active adult men performing a standing countermovement jump-and-reach. Not a clinical population norm.',
    },
    adult_female_rec: {
      label: 'Recreation-Active Adult Women (Standing Jump-and-Reach)',
      mean: 15.0,
      sd: 3.2,
      note: 'Approximate reference distribution for healthy recreationally active adult women performing a standing countermovement jump-and-reach.',
    },
    hs_basketball_m: {
      label: 'Competitive High School Boys Basketball (Standing CMJ)',
      mean: 24.5,
      sd: 3.8,
      note: 'Selected trained youth basketball cohort; standing jump results are typically lower than running approach jump-and-reach scores.',
    },
    hs_basketball_f: {
      label: 'Competitive High School Girls Basketball / Volleyball (Standing CMJ)',
      mean: 18.0,
      sd: 3.0,
      note: 'Selected trained youth court-sport cohort; compare using identical jump style and measurement device.',
    },
    college_court_m: {
      label: 'Collegiate Men Court Athletes (Standing Vertical)',
      mean: 29.0,
      sd: 3.6,
      note: 'Highly selected collegiate athlete reference range. Running approach vertical scores are typically higher than standing scores.',
    },
    college_court_f: {
      label: 'Collegiate Women Court Athletes (Standing Vertical)',
      mean: 21.5,
      sd: 3.1,
      note: 'Highly selected collegiate female athlete reference range.',
    },
  };

  function normalCdf(z) {
    // Abramowitz & Stegun 7.1.26 approximation
    const t = 1 / (1 + 0.2316419 * Math.abs(z));
    const d = 0.3989423 * Math.exp((-z * z) / 2);
    let prob =
      d *
      t *
      (0.3193815 +
        t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
    if (z > 0) prob = 1 - prob;
    return Math.max(1, Math.min(99, Math.round(prob * 100)));
  }

  function compute() {
    const key = document.getElementById('pct-cohort')?.value || 'adult_male_rec';
    const cohort = cohorts[key] || cohorts.adult_male_rec;
    const val = numVal('pct-height', 24);
    const unit = document.getElementById('pct-unit')?.value || 'in';
    const inches = unit === 'cm' ? val / IN_TO_CM : val;

    const z = (inches - cohort.mean) / cohort.sd;
    const pct = normalCdf(z);
    const tier =
      pct >= 90
        ? 'Elite within cohort'
        : pct >= 75
          ? 'Above average'
          : pct >= 45
            ? 'Solid / average'
            : 'Developing base';

    setText('pct-res-val', `${pct}th Percentile`);
    setText('pct-res-sub', `${tier} · ${cohort.label}`);
    setText('pct-res-avg', `${cohort.mean.toFixed(1)}" (${(cohort.mean * IN_TO_CM).toFixed(0)} cm)`);
    setText('pct-res-diff', `${inches >= cohort.mean ? '+' : ''}${(inches - cohort.mean).toFixed(1)}" vs. midpoint`);
    setText('pct-res-note', cohort.note);
  }

  ['pct-cohort', 'pct-height', 'pct-unit'].forEach((id) =>
    document.getElementById(id)?.addEventListener('input', compute),
  );
  document.getElementById('pct-cohort')?.addEventListener('change', compute);
  document.getElementById('pct-unit')?.addEventListener('change', compute);
  compute();
}

/* ---------- 5. Standing Reach Calculator ---------- */
function initStandingReachCalculator() {
  const root = document.getElementById('tool-standing-reach');
  if (!root) return;

  function compute() {
    const feet = numVal('sr-feet', 6);
    const inchesExtra = numVal('sr-inches', 0);
    const wingspanRaw = document.getElementById('sr-wingspan')?.value.trim() || '';

    const heightIn = Math.max(48, feet * 12 + inchesExtra);
    // Typical standing reach ≈ 1.315 * height; longer wingspan shifts reach by ~0.5 * (wingspan - height)
    let estimateIn = heightIn * 1.315;
    let uncertainty = 2.5;
    let methodNote =
      'Estimated from height alone (typical ratio ~1.30–1.33× height). Shoulder breadth and arm length create meaningful individual variation — verify against a flat wall.';

    if (wingspanRaw !== '') {
      const ws = parseFloat(wingspanRaw);
      if (Number.isFinite(ws) && ws >= 48 && ws <= 105) {
        estimateIn = heightIn * 1.315 + (ws - heightIn) * 0.45;
        uncertainty = 1.8;
        methodNote =
          'Adjusted using your wingspan relative to height. Still an estimate (±1.8") — always confirm with a direct wall measurement before setting dunk targets.';
      }
    }

    const lowIn = estimateIn - uncertainty;
    const highIn = estimateIn + uncertainty;
    const ftWhole = Math.floor(estimateIn / 12);
    const remIn = (estimateIn % 12).toFixed(1);

    setText('sr-res-main', `${estimateIn.toFixed(1)}"`);
    setText(
      'sr-res-sub',
      `${ftWhole}' ${remIn}" · ${(estimateIn * IN_TO_CM).toFixed(1)} cm`,
    );
    setText('sr-res-range', `${lowIn.toFixed(1)}" – ${highIn.toFixed(1)}"`);
    setText('sr-res-rim', `${Math.max(0, 120 - estimateIn).toFixed(1)}" to touch 10' rim`);
    setText('sr-res-note', methodNote);
  }

  ['sr-feet', 'sr-inches', 'sr-wingspan'].forEach((id) =>
    document.getElementById(id)?.addEventListener('input', compute),
  );
  compute();
}

/* ---------- 6. Vertical Jump Program Generator ---------- */
function initProgramGenerator() {
  const root = document.getElementById('tool-program-gen');
  if (!root) return;

  const output = document.getElementById('pg-output');

  function generate() {
    const exp = document.getElementById('pg-exp')?.value || 'intermediate';
    const equip = document.getElementById('pg-equip')?.value || 'full_gym';
    const goal = document.getElementById('pg-goal')?.value || 'dunking';
    const days = parseInt(document.getElementById('pg-days')?.value || '2', 10);

    const setsMod = exp === 'beginner' ? 3 : exp === 'advanced' ? 4 : 3;
    const isGym = equip === 'full_gym';
    const isHome = equip === 'home_weights';

    const mainSquat = isGym
      ? `Back Squat or Trap Bar Deadlift — ${setsMod} × 5 (2–3 RIR)`
      : isHome
        ? `Goblet or Dumbbell Squat — ${setsMod} × 8`
        : `Tempo Split Squat — ${setsMod} × 8 / leg`;

    const mainHinge = isGym
      ? `Romanian Deadlift — 3 × 6–8`
      : isHome
        ? `Dumbbell Romanian Deadlift — 3 × 8`
        : `Single-Leg Glute Bridge — 3 × 10 / leg`;

    const primaryJump =
      goal === 'dunking'
        ? `Short-Approach Jump — ${setsMod} × 2–3 (full rest)`
        : goal === 'standing'
          ? `Countermovement Jump — ${setsMod} × 3 (full rest)`
          : `Box Jump (step down) — ${setsMod} × 3`;

    const secondaryJump =
      exp === 'beginner'
        ? 'Low Pogo Hops — 2 × 10 (light, crisp contacts)'
        : goal === 'dunking'
          ? 'Penultimate Two-Step Approach Drill — 3 × 3'
          : 'Standing Broad Jump — 3 × 3';

    const sessions = [
      {
        title: 'Day 1 — Explosive Takeoff & Lower-Body Strength',
        items: [
          'Dynamic warm-up + 3 submaximal prep jumps (8 min)',
          primaryJump,
          mainSquat,
          mainHinge,
          'Standing Calf Raise — 3 × 10–12',
        ],
      },
      {
        title: 'Day 2 — Elasticity, Unilateral Power & Approach',
        items: [
          'Dynamic warm-up + ankle prep (8 min)',
          secondaryJump,
          exp === 'advanced' ? 'Low-Box Depth Jump (12–16") — 3 × 3' : 'Squat Jump (paused) — 3 × 3',
          isGym || isHome
            ? 'Bulgarian Split Squat — 3 × 6 / leg'
            : 'Rear-Foot Elevated Split Squat — 3 × 8 / leg',
          'Nordic Lower or Hamstring Slider — 3 × 6',
        ],
      },
    ];

    if (days >= 3) {
      sessions.push({
        title: 'Day 3 — Optional Speed-Strength & Mechanics (Only if Fresh)',
        items: [
          'Dynamic warm-up (8 min)',
          goal === 'dunking'
            ? 'Controlled Approach Rim / Target Touches — 4 × 2'
            : 'Countermovement Jump (arm swing focus) — 4 × 2',
          isGym ? 'Light Explosive Trap Bar Pull — 3 × 3' : 'Explosive Step-Up — 3 × 5 / leg',
          'Seated Calf Raise — 2 × 12–15',
        ],
      });
    }

    setText(
      'pg-summary',
      `${days} sessions/week · ${exp.charAt(0).toUpperCase() + exp.slice(1)} · ${equip.replace('_', ' ')}`,
    );

    if (output) {
      output.innerHTML = sessions
        .map(
          (s) =>
            `<div class="program-day-card"><h4>${s.title}</h4><ul style="margin:0;padding-left:18px;font-size:13.5px;color:var(--ink-2);">${s.items
              .map((it) => `<li style="margin-bottom:5px;">${it}</li>`)
              .join('')}</ul></div>`,
        )
        .join('');
    }
  }

  ['pg-exp', 'pg-equip', 'pg-goal', 'pg-days'].forEach((id) =>
    document.getElementById(id)?.addEventListener('change', generate),
  );
  generate();
}

/* ---------- 7. Jump Power Calculator (Sayers 1999 & Harman 1991) ---------- */
function initJumpPowerCalculator() {
  const root = document.getElementById('tool-jump-power');
  if (!root) return;

  let unit = 'imperial';
  const unitBtns = root.querySelectorAll('[data-unit]');
  const hLabel = document.getElementById('jp-height-label');
  const wLabel = document.getElementById('jp-weight-label');
  const hInput = document.getElementById('jp-height');
  const wInput = document.getElementById('jp-weight');

  function compute() {
    const hRaw = numVal('jp-height', 0);
    const wRaw = numVal('jp-weight', 0);

    const hCm = unit === 'imperial' ? hRaw * IN_TO_CM : hRaw;
    const wKg = unit === 'imperial' ? wRaw * LB_TO_KG : wRaw;

    // Sayers et al. (1999): Peak Power (W) = 60.7 * height(cm) + 45.3 * mass(kg) - 2055
    const sayersPeakW = Math.max(0, 60.7 * hCm + 45.3 * wKg - 2055);
    // Harman et al. (1991): Peak Power (W) = 61.9 * height(cm) + 36.0 * mass(kg) + 1822
    const harmanPeakW = Math.max(0, 61.9 * hCm + 36.0 * wKg + 1822);
    // Harman Average Power (W) = 21.2 * height(cm) + 23.0 * mass(kg) - 1393
    const harmanAvgW = Math.max(0, 21.2 * hCm + 23.0 * wKg - 1393);
    const relPower = wKg > 0 ? sayersPeakW / wKg : 0;

    setText('jp-res-sayers', `${Math.round(sayersPeakW).toLocaleString()} W`);
    setText('jp-res-rel', `${relPower.toFixed(1)} W/kg relative peak power (Sayers et al., 1999)`);
    setText('jp-res-harman-peak', `${Math.round(harmanPeakW).toLocaleString()} W`);
    setText('jp-res-harman-avg', `${Math.round(harmanAvgW).toLocaleString()} W`);
  }

  unitBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const next = btn.getAttribute('data-unit');
      if (!next || next === unit) return;
      unitBtns.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (next === 'metric') {
        hInput.value = (numVal('jp-height', 28) * IN_TO_CM).toFixed(1);
        wInput.value = (numVal('jp-weight', 180) * LB_TO_KG).toFixed(1);
        if (hLabel) hLabel.textContent = 'Jump Height (cm)';
        if (wLabel) wLabel.textContent = 'Body Weight (kg)';
      } else {
        hInput.value = (numVal('jp-height', 71.1) / IN_TO_CM).toFixed(1);
        wInput.value = (numVal('jp-weight', 81.6) / LB_TO_KG).toFixed(1);
        if (hLabel) hLabel.textContent = 'Jump Height (inches)';
        if (wLabel) wLabel.textContent = 'Body Weight (lbs)';
      }
      unit = next;
      compute();
    });
  });

  ['jp-height', 'jp-weight'].forEach((id) =>
    document.getElementById(id)?.addEventListener('input', compute),
  );
  compute();
}
