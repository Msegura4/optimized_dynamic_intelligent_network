"use strict";

const ORB_STATES = { IDLE: "idle", LISTENING: "listening", PROCESSING: "processing", RESPONSE: "response" };

const ACCENT   = [185, 166, 240];   // #B9A6F0
const PEACH    = [255, 205, 190];   // #FFCDBE
const BLUE_ICE = [205, 228, 255];   // #CDE4FF
const WHITE    = [255, 255, 255];

const RING_COLOR = mixColors(ACCENT, WHITE, 0.65);  // #E7E0FA

const PARTICLE_COUNT = 1500;
const RING_COUNT     = 9;
const RING_STEPS     = 90;
const SPARK_COUNT    = 30;

const SPIN_SPEEDS = { idle: 0.12, listening: 0.35, processing: 2.2, response: 0.3 };

function mixColors(a, b, t) {
  return a.map((c, i) => c + (b[i] - c) * t);
}

function toRgba([r, g, b], alpha) {
  return `rgba(${Math.round(r)},${Math.round(g)},${Math.round(b)},${alpha.toFixed(2)})`;
}

class OrbRenderer {
  constructor(canvas) {
    const size = Math.min(680, Math.round(Math.min(window.innerWidth, window.innerHeight) * 0.85));
    this.size   = size;
    this.center = size / 2;
    this.baseR  = size * 0.285;

    const dpr = window.devicePixelRatio || 1;
    canvas.style.width  = `${size}px`;
    canvas.style.height = `${size}px`;
    canvas.width  = size * dpr;
    canvas.height = size * dpr;

    this.ctx = canvas.getContext("2d");
    this.ctx.scale(dpr, dpr);

    const haloEl = document.getElementById("orb-halo");
    if (haloEl) {
      const haloSize = Math.round(this.baseR * 1.7 * 2);
      haloEl.style.width  = `${haloSize}px`;
      haloEl.style.height = `${haloSize}px`;
      this.haloEl = haloEl;
    }

    this.mode              = ORB_STATES.IDLE;
    this.level             = 0.1;
    this.rotation          = 0;
    this.readMeasuredLevel = () => 0;
    this.particles         = this._buildParticles();
    this.lastFrameTime     = performance.now();

    requestAnimationFrame(t => this._frame(t));
  }

  _buildParticles() {
    const phi = Math.PI * (3 - Math.sqrt(5));
    return Array.from({ length: PARTICLE_COUNT }, (_, i) => {
      const yNorm = 1 - ((i + 0.5) * 2) / PARTICLE_COUNT;
      const r     = Math.sqrt(1 - yNorm * yNorm);
      const angle = phi * i;
      const k     = (yNorm + 1) / 2;  // 0 = bas, 1 = haut

      const baseColor = k < 0.5
        ? mixColors(PEACH, ACCENT, k * 2)
        : mixColors(ACCENT, BLUE_ICE, (k - 0.5) * 2);

      return {
        x: Math.cos(angle) * r,
        y: yNorm,
        z: Math.sin(angle) * r,
        seed: ((i * 7919) % 97) / 97,
        baseColor,
      };
    });
  }

  _targetLevel(sec) {
    if (this.mode === ORB_STATES.LISTENING)   return Math.max(0.15, this.readMeasuredLevel());
    if (this.mode === ORB_STATES.RESPONSE)    return Math.max(0.20, this.readMeasuredLevel());
    if (this.mode === ORB_STATES.PROCESSING)  return 0.30 + 0.16 * Math.abs(Math.sin(sec * 5));
    return 0.10 + 0.04 * Math.sin(sec * 1.2);
  }

  _frame(now) {
    const dt  = Math.min(0.05, (now - this.lastFrameTime) / 1000);
    const sec = now / 1000;
    this.lastFrameTime = now;

    const levelSmoothing = this.mode === ORB_STATES.PROCESSING ? 20 : 10;
    this.level    += (this._targetLevel(sec) - this.level) * Math.min(1, dt * levelSmoothing);
    this.rotation += (SPIN_SPEEDS[this.mode] || SPIN_SPEEDS.idle) * dt;

    if (this.haloEl) {
      this.haloEl.style.opacity = (0.85 + 0.15 * this.level).toFixed(3);
    }

    const radius = this.baseR * (1 + this.level * 0.12);
    this.ctx.clearRect(0, 0, this.size, this.size);
    this._drawRings(radius, sec);
    this._drawParticles(radius, sec);
    this._drawSparks(radius, sec);

    requestAnimationFrame(t => this._frame(t));
  }

  _drawRings(radius, sec) {
    const boost = this.mode === ORB_STATES.PROCESSING ? 0.2 : 0;
    this.ctx.lineWidth   = 1.2;
    this.ctx.strokeStyle = toRgba(RING_COLOR, 0.45 + 0.2 * this.level + boost);

    for (let ri = 0; ri < RING_COUNT; ri++) {
      const dir = ri % 2 ? 1 : -1;
      this.ctx.beginPath();
      for (let si = 0; si <= RING_STEPS; si++) {
        const a    = (si / RING_STEPS) * Math.PI * 2;
        const wave = 1.14
          + 0.05 * Math.sin(3 * a + sec * 0.7 + ri * 0.9)
          + 0.03 * Math.sin(7 * a - sec * 1.3 + ri)
          + this.level * 0.14 * Math.sin(5 * a + sec * 4 + ri * 1.7);
        const ra = a + this.rotation * 0.3 * dir;
        const px = this.center + Math.cos(ra) * radius * wave;
        const py = this.center + Math.sin(ra) * radius * wave * (0.95 + 0.05 * Math.sin(ri));
        si === 0 ? this.ctx.moveTo(px, py) : this.ctx.lineTo(px, py);
      }
      this.ctx.closePath();
      this.ctx.stroke();
    }
  }

  _drawParticles(radius, sec) {
    const cosR = Math.cos(this.rotation), sinR = Math.sin(this.rotation);
    const cosT = Math.cos(0.35),          sinT = Math.sin(0.35);

    for (const p of this.particles) {
      const noise = Math.sin(3*p.x + sec*1.1) * Math.cos(2.5*p.y - sec*0.9)
                  + 0.6 * Math.sin(4*p.z + 2*p.y + sec*1.7);
      let dist = 1 + 0.07*noise + this.level*0.22*noise;
      if (p.seed > 0.86) dist += this.level * (0.25 + 0.5*Math.abs(Math.sin(sec*3 + p.seed*40)));

      const sx = p.x*dist, sy = p.y*dist, sz = p.z*dist;
      const tx = sx*cosR - sz*sinR, tz = sx*sinR + sz*cosR;
      const ty = sy*cosT - tz*sinT, fz = sy*sinT + tz*cosT;
      const persp  = 3 / (3 - fz);
      const depth  = Math.max(0, Math.min(1, (fz + 1.3) / 2.6));

      const color  = mixColors(p.baseColor, WHITE, 0.25 + 0.35 * depth);
      const alpha  = 0.45 + 0.55 * depth;
      const ptSize = 0.8 + 1.4 * depth;

      this.ctx.fillStyle = toRgba(color, alpha);
      this.ctx.beginPath();
      this.ctx.arc(
        this.center + tx * radius * persp,
        this.center - ty * radius * persp,
        ptSize, 0, Math.PI * 2
      );
      this.ctx.fill();
    }
  }

  _drawSparks(radius, sec) {
    for (let si = 0; si < SPARK_COUNT; si++) {
      const angle = si * 2.39996 + this.rotation * 0.3;
      const sr    = radius * (1.12 + 0.06 * Math.sin(si * 1.7 + sec));
      const alpha = 0.25 + 0.60 * Math.abs(Math.sin(sec * 2 + si));
      this.ctx.fillStyle = toRgba(WHITE, alpha);
      this.ctx.beginPath();
      this.ctx.arc(
        this.center + Math.cos(angle) * sr,
        this.center + Math.sin(angle) * sr,
        1.4, 0, Math.PI * 2
      );
      this.ctx.fill();
    }
  }
}
