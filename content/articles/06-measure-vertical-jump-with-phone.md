---
title: "How to Measure Your Vertical Jump With Your Phone"
description: "Step-by-step guide to filming a vertical jump on your smartphone, capturing accurate takeoff and landing frames, calculating height from airtime, and avoiding common errors."
slug: "measure-vertical-jump-with-phone"
pillar: "vertical-jump-measurement"
---

# How to Measure Your Vertical Jump With Your Phone

You can estimate your vertical jump height accurately with a smartphone by recording a high-frame-rate video and measuring the exact **flight time** between takeoff and landing. Getting trustworthy, repeatable numbers does not require lab hardware—it requires a clean camera setup, consistent jump mechanics, and accurate frame selection.

A 2023 meta-analytic review of 21 peer-reviewed studies involving 839 participants (*Gençoğlu et al., Scientific Reports*) confirmed that smartphone video flight-time measurement demonstrates strong validity and test-retest reliability when compared against laboratory criterion systems—provided takeoff and landing moments are captured cleanly and jump posture stays consistent.

## 1. Set Up Your Smartphone Camera Correctly

Most phone measurement errors happen before you even leave the ground. Follow this five-point setup checklist every time you test:

1. **Use slow-motion capture (120 or 240 FPS):** Standard 30 or 60 FPS video introduces coarse timing steps and motion blur around the feet. Almost all modern smartphones support 120 or 240 FPS slow-motion video.
2. **Stabilize the phone on a tripod or solid stand:** Handheld filming introduces subtle vertical drift and makes ground contact harder to judge frame by frame.
3. **Position the camera low and perpendicular:** Place the phone roughly 6 to 10 feet away, near ankle-to-knee height (or waist height if also reviewing full-body mechanics), aimed squarely at the side of your jump zone.
4. **Keep both feet and the floor line clearly visible:** Avoid cropping out the floor or shooting through clutter, dark shadows, or dim gym corners. High contrast between your shoes and the floor makes takeoff and landing obvious.
5. **Avoid digital zoom and extreme wide-angle distortion:** Use the phone's primary 1× lens so perspective remains clean.

## 2. Identify Exact Takeoff and Landing Frames

Scroll frame by frame through your recording to isolate two exact events:

- **Takeoff frame:** The first frame in which **both feet have completely lost contact** with the floor (immediately after the final toe-off frame).
- **Landing frame:** The very first frame in which **either foot touches back down** onto the floor.

> Always calculate elapsed flight time using the video's **true capture frame rate** (for example, 120 or 240 FPS) or embedded video timestamps—never the slowed-down playback timer. If your phone records variable frame rate (VFR) clips, using exact frame timestamps prevents drift.

## 3. Calculate Jump Height From Flight Time

Once you have elapsed flight time (`t`) in seconds, physics gives the idealized center-of-mass rise during flight:

`Height (metres) = (g × t²) / 8` where `g = 9.80665 m/s²`

Use the quick reference table below or enter your exact seconds or frame count into our interactive [Airtime Calculator](/tools/airtime-calculator/):

| Flight Time (s) | Frames at 120 FPS | Frames at 240 FPS | Estimated Height (cm) | Estimated Height (in) |
|---|---|---|---|---|
| 0.40 s | 48 frames | 96 frames | 19.6 cm | 7.7 in |
| 0.50 s | 60 frames | 120 frames | 30.6 cm | 12.1 in |
| 0.60 s | 72 frames | 144 frames | 44.1 cm | 17.4 in |
| 0.65 s | 78 frames | 156 frames | 51.8 cm | 20.4 in |
| 0.70 s | 84 frames | 168 frames | 60.1 cm | 23.6 in |
| 0.75 s | 90 frames | 180 frames | 69.0 cm | 27.1 in |
| 0.80 s | 96 frames | 192 frames | 78.5 cm | 30.9 in |
| 0.85 s | 102 frames | 204 frames | 88.6 cm | 34.9 in |

### Why Frame Rate Matters So Much

Because height scales with the **square** of flight time (`t²`), small timing errors grow faster on higher jumps:

| Frame Rate | Time Per Frame | Impact of a ±1 Frame Error on a 0.65 s (~20.4") Jump |
|---|---|---|
| 30 FPS | 33.3 ms | ±2.1 in (±5.4 cm) — too noisy for progress tracking |
| 60 FPS | 16.7 ms | ±1.05 in (±2.7 cm) — noticeable error margin |
| 120 FPS | 8.3 ms | ±0.52 in (±1.3 cm) — practical for regular tracking |
| 240 FPS | 4.2 ms | ±0.26 in (±0.67 cm) — crisp, reliable timing resolution |

## 4. Prevent the Biggest Flight-Time Measurement Errors

The flight-time equation assumes your body's center of mass is at the **exact same vertical height at takeoff and at landing** (*Linthorne, American Journal of Physics, 2001*). In real jumps, athletes leave the ground with ankles pointed (plantarflexed) and knees extended. If landing mechanics change that geometry, the estimate drifts upward:

- **Do not tuck your knees in mid-air:** Pulling your feet upward delays floor contact and artificially inflates airtime—often adding 2 to 4 fake inches to the calculation.
- **Land naturally on the balls of your feet:** Never land stiff-legged just to chase a cleaner measurement. Absorb the landing smoothly *after* initial forefoot contact so knees and ankles stay protected.
- **Reject messy clips immediately:** If one foot clips out of frame, lighting blurs your shoe edge, or you land awkwardly off-balance, discard the trial and repeat after 60–90 seconds of rest.
- **Do not mix phone flight-time scores with wall-test scores:** Research (*Yingling et al., PeerJ, 2018*) shows flight-time phone measurements and jump-and-reach devices track progress well individually, but do not produce identical absolute numbers because reach tests include arm elevation.

For a full comparison of phone testing versus wall tests, jump mats, and force plates, read [How to Measure Your Vertical Jump Accurately](/blog/vertical-jump-measurement/how-to-measure-vertical-jump/).

## 5. Pair Measurement With Visual Technique Review

One major advantage of filming your vertical jump on a phone—compared to a chalk wall or contact mat—is that the exact same video clip lets you audit your mechanics. From a side view, check:

- **Arm-swing timing:** Are your arms swinging down during the dip and driving aggressively upward before takeoff?
- **Countermovement smoothness:** Do you pause at the bottom, or transition cleanly into upward extension?
- **Takeoff alignment:** Are your hips, knees, and ankles extending cleanly without leaking momentum forward?

Review our guide on [How to Improve Your Vertical Jump Technique](/blog/jump-biomechanics/improve-vertical-jump-technique/) to turn your test videos into actionable coaching cues.

## 6. Automated Smartphone Measurement With VertLab

Manually scrubbing slow-motion frames works well, but it slows down testing sessions—especially when you want to log multiple jumps and review mechanics over months of training.

Modern video analysis can automate takeoff and landing detection while pose tracking highlights key movement checkpoints across your jump. It is important to be transparent about scientific evidence: peer-reviewed validation of established flight-time smartphone methods (*Gençoğlu et al., 2023*) confirms the underlying approach is sound, while any new software tool still requires independent validation across devices, lighting conditions, and jump styles.

**VertLab** is being built specifically to pair physics-based takeoff/landing flight-time measurement with actionable technique feedback and personalized jump training—right from your phone camera. Join VertLab Early Access below to follow development and be first in line at launch.

## Explore More in This Pillar

- [How to Measure Your Vertical Jump Accurately](/blog/vertical-jump-measurement/how-to-measure-vertical-jump/)
- [What Is a Good Vertical Jump? Benchmarks by Age and Gender](/blog/vertical-jump-measurement/what-is-a-good-vertical-jump/)
- [Airtime Calculator (Seconds & Video FPS)](/tools/airtime-calculator/)
- [The Science of Vertical Jumping: A Biomechanics Guide](/blog/jump-biomechanics/science-of-vertical-jumping/)

## Research references

- https://pmc.ncbi.nlm.nih.gov/articles/PMC10656545/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5912202/
- https://pubs.aip.org/aapt/ajp/article/69/11/1198/529369/Analysis-of-standing-vertical-jumps-using-a-force
