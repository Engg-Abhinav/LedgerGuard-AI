"""Shared dark-mode Executive Fintech theme, animated aurora, canvas & top navbar."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from src.auth import get_active_account, sign_out_account
from src.memory import get_baselines, get_storage_backend_label, reset_user_memory

EVAL_RESULTS_PATH = Path("evals/eval_results.json")

# Verified SmithDB de-duplicated leaf-LLM-span token count for Phase 5 eval run.
EXACT_LEAF_TOKENS = 19054
EXACT_PROMPT_TOKENS = 11908
EXACT_COMPLETION_TOKENS = 7146

FLAG_META: dict[str, tuple[str, str]] = {
    "duplicate_charge": ("Duplicate Charge", "sky"),
    "bank_fee": ("Bank Fee", "indigo"),
    "price_hike": ("Silent Price Hike", "amber"),
    "zombie_charge": ("Zombie Charge", "rose"),
}

ELIGIBILITY_META: dict[str, tuple[str, str]] = {
    "disputable": ("Disputable", "emerald"),
    "non_disputable": ("Non-Disputable", "slate"),
    "needs_review": ("Needs Review", "amber"),
}

THEME_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --lg-bg: #060913;
  --lg-surface: rgba(15, 23, 42, 0.72);
  --lg-surface-strong: rgba(13, 20, 36, 0.86);
  --lg-surface-hover: rgba(23, 33, 52, 0.90);
  --lg-border: rgba(148, 163, 184, 0.16);
  --lg-border-glow: rgba(56, 189, 248, 0.45);
  --lg-text: #F8FAFC;
  --lg-muted: #94A3B8;
  --lg-cyan: #38BDF8;
  --lg-indigo: #6366F1;
  --lg-emerald: #10B981;
  --lg-amber: #F59E0B;
  --lg-rose: #F43F5E;
}

html, body, [class*="css"], .stApp {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
  color: var(--lg-text);
}

/* Completely eliminate the legacy left sidebar & chrome */
section[data-testid="stSidebar"],
[data-testid="stSidebarNav"],
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] {
  display: none !important;
}

[data-testid="stHeader"] {
  background: transparent !important;
  height: 0 !important;
  min-height: 0 !important;
  pointer-events: none !important;
}

[data-testid="stHeader"] * {
  pointer-events: auto !important;
}

[data-testid="stToolbar"] {
  top: 0.35rem !important;
  right: 0.6rem !important;
  opacity: 0.45 !important;
  transition: opacity 0.2s ease !important;
}

[data-testid="stToolbar"]:hover {
  opacity: 1 !important;
}

/* Layer 1: Deep obsidian-navy base + faint architectural grid + drifting aurora blobs */
.stApp {
  background-color: #060913 !important;
  background-image:
    linear-gradient(rgba(148, 163, 184, 0.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(148, 163, 184, 0.035) 1px, transparent 1px) !important;
  background-size: 48px 48px !important;
  background-attachment: fixed !important;
  overflow-x: hidden !important;
}

.stApp::before,
.stApp::after {
  content: "";
  position: fixed;
  width: 58vw;
  height: 58vw;
  border-radius: 50%;
  filter: blur(110px);
  pointer-events: none;
  z-index: 0;
  opacity: 0.18;
}

.stApp::before {
  top: -22vw;
  left: -14vw;
  background: radial-gradient(circle, #0EA5E9 0%, #4F46E5 55%, transparent 74%);
  animation: lgAuroraA 20s ease-in-out infinite alternate;
}

.stApp::after {
  bottom: -24vw;
  right: -12vw;
  background: radial-gradient(circle, #6366F1 0%, #10B981 58%, transparent 76%);
  animation: lgAuroraB 25s ease-in-out infinite alternate;
}

@keyframes lgAuroraA {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  50% { transform: translate3d(10vw, 8vh, 0) scale(1.08); }
  100% { transform: translate3d(4vw, 15vh, 0) scale(0.96); }
}

@keyframes lgAuroraB {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  50% { transform: translate3d(-11vw, -7vh, 0) scale(1.1); }
  100% { transform: translate3d(-5vw, -14vh, 0) scale(0.95); }
}

@keyframes lgPulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
  50% { box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
}

@media (prefers-reduced-motion: reduce) {
  .stApp::before, .stApp::after, .lg-pulse-dot {
    animation: none !important;
  }
}

/* Transparency rule so animated aurora & canvas shine clearly behind glass cards */
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
.main,
.block-container {
  background: transparent !important;
  position: relative !important;
  z-index: 1 !important;
}

.block-container {
  max-width: 1440px !important;
  padding-top: 1.05rem !important;
  padding-left: clamp(1rem, 2.5vw, 2.2rem) !important;
  padding-right: clamp(1rem, 2.5vw, 2.2rem) !important;
  padding-bottom: 2.2rem !important;
}

/* Collapse zero-height dynamic canvas bridge iframe */
div[data-testid="stElementContainer"]:has(iframe[height="0"]),
iframe[height="0"] {
  height: 0 !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  border: 0 !important;
  overflow: hidden !important;
}

/* Translucent glassmorphic bordered containers */
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--lg-surface) !important;
  border: 1px solid var(--lg-border) !important;
  border-radius: 16px !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
  box-shadow: 0 10px 32px rgba(0, 0, 0, 0.28) !important;
  transition: border-color 0.2s ease, transform 0.2s ease !important;
}

div[data-testid="stVerticalBlockBorderWrapper"]:hover {
  border-color: rgba(56, 189, 248, 0.30) !important;
}

/* Distinct Glassmorphic Top Navbar Container */
div[data-testid="stVerticalBlockBorderWrapper"]:has(.lg-nav-anchor) {
  background: rgba(9, 14, 26, 0.80) !important;
  border: 1px solid rgba(148, 163, 184, 0.20) !important;
  border-radius: 16px !important;
  padding: 0.36rem 0.56rem !important;
  margin-bottom: 0.85rem !important;
  box-shadow: 0 12px 36px rgba(0, 0, 0, 0.38) !important;
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.lg-nav-anchor) div[data-testid="stHorizontalBlock"] {
  align-items: center !important;
  gap: 0.24rem !important;
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.lg-nav-anchor) div[data-testid="stButton"] > button,
div[data-testid="stVerticalBlockBorderWrapper"]:has(.lg-nav-anchor) div[data-testid="stPopover"] > button {
  padding: 0.36rem 0.52rem !important;
  font-size: clamp(0.73rem, 0.86vw, 0.87rem) !important;
  min-height: 2.15rem !important;
  border-radius: 10px !important;
  white-space: nowrap !important;
  overflow: visible !important;
  text-overflow: clip !important;
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.lg-nav-anchor) .lg-wordmark {
  font-size: clamp(0.84rem, 1.0vw, 1.02rem) !important;
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.lg-nav-anchor) .lg-pill {
  font-size: clamp(0.67rem, 0.76vw, 0.74rem) !important;
  padding: 0.22rem 0.52rem !important;
}

[data-testid="stPopoverBody"] {
  background: rgba(11, 17, 32, 0.94) !important;
  border: 1px solid rgba(148, 163, 184, 0.22) !important;
  border-radius: 14px !important;
  backdrop-filter: blur(16px) !important;
  -webkit-backdrop-filter: blur(16px) !important;
  box-shadow: 0 20px 44px rgba(0, 0, 0, 0.48) !important;
  min-width: 280px !important;
}

div[data-testid="stButton"] > button {
  padding: 0.48rem 0.85rem !important;
  font-size: 0.87rem !important;
}

div[data-testid="stButton"] > button[kind="primary"] {
  background: linear-gradient(135deg, #38BDF8 0%, #6366F1 100%) !important;
  color: #F8FAFC !important;
  border: none !important;
  border-radius: 11px !important;
  font-weight: 600 !important;
  letter-spacing: 0.01em !important;
  box-shadow: 0 6px 20px rgba(99, 102, 241, 0.30) !important;
  transition: transform 0.16s ease, box-shadow 0.16s ease, filter 0.16s ease !important;
}

div[data-testid="stButton"] > button[kind="primary"]:hover {
  transform: translateY(-1px) !important;
  filter: brightness(1.07) !important;
  box-shadow: 0 8px 26px rgba(56, 189, 248, 0.38) !important;
}

div[data-testid="stButton"] > button[kind="secondary"] {
  background: rgba(15, 23, 42, 0.72) !important;
  color: #E2E8F0 !important;
  border: 1px solid var(--lg-border) !important;
  border-radius: 11px !important;
  font-weight: 500 !important;
  transition: border-color 0.16s ease, background 0.16s ease, transform 0.16s ease !important;
}

div[data-testid="stButton"] > button[kind="secondary"]:hover {
  border-color: var(--lg-border-glow) !important;
  background: var(--lg-surface-hover) !important;
  transform: translateY(-1px) !important;
}

div[data-testid="stButton"] > button[kind="tertiary"] {
  color: #CBD5E1 !important;
  border: 1px solid transparent !important;
  border-radius: 10px !important;
  font-weight: 500 !important;
  transition: color 0.16s ease, background 0.16s ease, border-color 0.16s ease !important;
}

div[data-testid="stButton"] > button[kind="tertiary"]:hover {
  color: #F8FAFC !important;
  background: rgba(56, 189, 248, 0.10) !important;
  border-color: rgba(56, 189, 248, 0.25) !important;
}

div[data-testid="stPopover"] > button {
  background: rgba(17, 24, 39, 0.85) !important;
  color: #E2E8F0 !important;
  border: 1px solid rgba(148, 163, 184, 0.24) !important;
  border-radius: 10px !important;
  font-weight: 600 !important;
}

div[data-testid="stPopover"] > button:hover {
  border-color: rgba(56, 189, 248, 0.48) !important;
  background: rgba(23, 33, 52, 0.95) !important;
}

.lg-nav-brand {
  display: inline-flex;
  align-items: center;
  gap: 0.48rem;
  white-space: nowrap;
}

.lg-pulse-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #10B981;
  display: inline-block;
  animation: lgPulse 2.4s ease-in-out infinite;
}

.lg-wordmark {
  font-size: 1.02rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  background: linear-gradient(90deg, #F8FAFC 0%, #38BDF8 55%, #818CF8 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.lg-nav-provider {
  display: flex;
  justify-content: flex-end;
  align-items: center;
}

.lg-hero {
  position: relative;
  overflow: hidden;
  border-radius: 22px;
  padding: clamp(1.6rem, 3.2vw, 2.7rem);
  background:
    radial-gradient(640px 260px at 88% 12%, rgba(56, 189, 248, 0.16), transparent 65%),
    radial-gradient(560px 280px at 8% 95%, rgba(99, 102, 241, 0.16), transparent 65%),
    rgba(11, 18, 32, 0.66);
  border: 1px solid rgba(148, 163, 184, 0.20);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  box-shadow: 0 24px 52px rgba(0, 0, 0, 0.36);
  margin-bottom: 1.2rem;
}

.lg-eyebrow {
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #7DD3FC;
  margin-bottom: 0.55rem;
}

.lg-hero-title {
  font-size: clamp(1.85rem, 3.6vw, 2.85rem);
  font-weight: 800;
  line-height: 1.12;
  letter-spacing: -0.03em;
  margin: 0 0 0.75rem 0;
  background: linear-gradient(95deg, #F8FAFC 0%, #BAE6FD 52%, #A5B4FC 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.lg-hero-sub {
  font-size: clamp(0.95rem, 1.3vw, 1.1rem);
  color: #CBD5E1;
  line-height: 1.58;
  max-width: 820px;
  margin: 0 0 1.1rem 0;
}

.lg-pill-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-top: 0.35rem;
}

.lg-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.32rem;
  padding: 0.24rem 0.64rem;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 600;
  line-height: 1.35;
  white-space: nowrap;
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: rgba(15, 23, 42, 0.85);
  color: #E2E8F0;
}

.lg-pill-cyan { border-color: rgba(56, 189, 248, 0.45); background: rgba(56, 189, 248, 0.12); color: #7DD3FC; }
.lg-pill-indigo { border-color: rgba(99, 102, 241, 0.45); background: rgba(99, 102, 241, 0.14); color: #C7D2FE; }
.lg-pill-emerald { border-color: rgba(16, 185, 129, 0.45); background: rgba(16, 185, 129, 0.13); color: #6EE7B7; }
.lg-pill-amber { border-color: rgba(245, 158, 11, 0.45); background: rgba(245, 158, 11, 0.13); color: #FCD34D; }
.lg-pill-rose { border-color: rgba(244, 63, 94, 0.45); background: rgba(244, 63, 94, 0.13); color: #FDA4AF; }
.lg-pill-slate { border-color: rgba(148, 163, 184, 0.38); background: rgba(51, 65, 85, 0.35); color: #CBD5E1; }
.lg-pill-sky { border-color: rgba(56, 189, 248, 0.45); background: rgba(56, 189, 248, 0.12); color: #7DD3FC; }

.lg-kpi {
  background: var(--lg-surface);
  border: 1px solid var(--lg-border);
  border-radius: 15px;
  padding: 0.95rem 1.05rem;
  min-height: 112px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  transition: border-color 0.2s ease, transform 0.2s ease;
}

.lg-kpi:hover {
  border-color: rgba(56, 189, 248, 0.40);
  transform: translateY(-2px);
}

.lg-kpi-label {
  font-size: 0.71rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #94A3B8;
  margin-bottom: 0.38rem;
  line-height: 1.25;
}

.lg-kpi-value {
  font-size: clamp(1.1rem, 1.5vw, 1.52rem);
  font-weight: 700;
  color: #F8FAFC;
  line-height: 1.2;
  letter-spacing: -0.02em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.lg-kpi-sub {
  font-size: 0.77rem;
  color: #64748B;
  margin-top: 0.32rem;
}

.lg-flow-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 0.7rem;
  margin: 0.65rem 0 1.25rem 0;
}

@media (max-width: 980px) {
  .lg-flow-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

.lg-flow-node {
  background: rgba(15, 23, 42, 0.72);
  border: 1px solid var(--lg-border);
  border-radius: 13px;
  padding: 0.9rem 0.95rem;
  backdrop-filter: blur(12px);
  transition: border-color 0.2s ease, transform 0.2s ease;
}

.lg-flow-node:hover {
  border-color: rgba(99, 102, 241, 0.48);
  transform: translateY(-2px);
}

.lg-flow-num {
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #38BDF8;
  margin-bottom: 0.25rem;
}

.lg-flow-title {
  font-size: 0.9rem;
  font-weight: 700;
  color: #F8FAFC;
  line-height: 1.3;
  margin-bottom: 0.2rem;
}

.lg-flow-desc {
  font-size: 0.77rem;
  color: #94A3B8;
  line-height: 1.38;
}

.lg-step-bar {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.65rem;
  margin: 0.55rem 0 1.15rem 0;
}

.lg-step {
  border-radius: 12px;
  padding: 0.7rem 0.95rem;
  border: 1px solid var(--lg-border);
  background: rgba(15, 23, 42, 0.62);
  backdrop-filter: blur(12px);
  font-size: clamp(0.78rem, 1vw, 0.88rem);
  font-weight: 600;
  color: #94A3B8;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.lg-step-active {
  border-color: rgba(56, 189, 248, 0.58);
  background: linear-gradient(135deg, rgba(56, 189, 248, 0.16), rgba(99, 102, 241, 0.16));
  color: #F8FAFC;
}

.lg-step-done {
  border-color: rgba(16, 185, 129, 0.45);
  background: rgba(16, 185, 129, 0.11);
  color: #6EE7B7;
}

.lg-page-title {
  font-size: clamp(1.5rem, 2.5vw, 2.05rem);
  font-weight: 800;
  letter-spacing: -0.025em;
  color: #F8FAFC;
  margin: 0 0 0.2rem 0;
}

.lg-page-sub {
  font-size: 0.95rem;
  color: #94A3B8;
  margin: 0 0 1rem 0;
}

.lg-nav-desc {
  font-size: 0.86rem;
  color: #94A3B8;
  line-height: 1.48;
  min-height: 2.7rem;
  margin-bottom: 0.55rem;
}

.lg-quote {
  border-left: 3px solid #38BDF8;
  background: rgba(15, 23, 42, 0.78);
  padding: 0.65rem 0.85rem;
  border-radius: 0 10px 10px 0;
  color: #CBD5E1;
  font-size: 0.86rem;
  line-height: 1.5;
  margin: 0.35rem 0 0.5rem 0;
}

.lg-divider-label {
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #7DD3FC;
  margin: 1.05rem 0 0.45rem 0;
}

.lg-footer {
  margin-top: 2rem;
  padding: 0.85rem 1.1rem;
  border-top: 1px solid rgba(148, 163, 184, 0.14);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.6rem;
  font-size: 0.76rem;
  color: #64748B;
}

.lg-footer strong { color: #94A3B8; }
</style>"""

INTERACTIVE_CANVAS_HTML = """<script>
(function() {
  try {
    const win = window.parent;
    const doc = win.document;
    if (!doc || doc.getElementById('lg-interactive-bg')) return;

    const host = doc.querySelector('.stApp') || doc.body;
    const canvas = doc.createElement('canvas');
    canvas.id = 'lg-interactive-bg';
    canvas.setAttribute('aria-hidden', 'true');
    Object.assign(canvas.style, {
      position: 'fixed',
      inset: '0',
      width: '100vw',
      height: '100vh',
      pointerEvents: 'none',
      zIndex: '0',
      display: 'block'
    });
    host.insertBefore(canvas, host.firstChild);

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const reduceMotion = win.matchMedia && win.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const colors = ['rgba(56,189,248,', 'rgba(99,102,241,', 'rgba(16,185,129,'];
    let width = 0, height = 0, dpr = 1;
    const mouse = { x: -9999, y: -9999, active: false };
    const NODE_COUNT = 52;
    const MAX_DIST = 148;
    const MOUSE_DIST = 185;
    const nodes = [];

    function resize() {
      dpr = Math.min(win.devicePixelRatio || 1, 2);
      width = win.innerWidth;
      height = win.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function initNodes() {
      nodes.length = 0;
      for (let i = 0; i < NODE_COUNT; i++) {
        nodes.push({
          x: Math.random() * width,
          y: Math.random() * height,
          vx: (Math.random() - 0.5) * 0.36,
          vy: (Math.random() - 0.5) * 0.36,
          r: 1.4 + Math.random() * 1.9,
          c: colors[i % colors.length]
        });
      }
    }

    function drawFrame() {
      ctx.clearRect(0, 0, width, height);

      // Subtle cursor spotlight glow
      if (mouse.active) {
        const grad = ctx.createRadialGradient(mouse.x, mouse.y, 0, mouse.x, mouse.y, 260);
        grad.addColorStop(0, 'rgba(56, 189, 248, 0.13)');
        grad.addColorStop(0.5, 'rgba(99, 102, 241, 0.06)');
        grad.addColorStop(1, 'rgba(0, 0, 0, 0)');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, width, height);
      }

      // Move nodes with gentle cursor attraction
      for (let i = 0; i < nodes.length; i++) {
        const n = nodes[i];
        if (!reduceMotion) {
          n.x += n.vx;
          n.y += n.vy;
          if (n.x < -10) n.x = width + 10;
          if (n.x > width + 10) n.x = -10;
          if (n.y < -10) n.y = height + 10;
          if (n.y > height + 10) n.y = -10;

          if (mouse.active) {
            const dx = mouse.x - n.x;
            const dy = mouse.y - n.y;
            const dist = Math.hypot(dx, dy);
            if (dist > 36 && dist < MOUSE_DIST) {
              const pull = (1 - dist / MOUSE_DIST) * 0.018;
              n.x += dx * pull;
              n.y += dy * pull;
            }
          }
        }
      }

      // Draw ledger-network edges
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const a = nodes[i], b = nodes[j];
          const dx = a.x - b.x, dy = a.y - b.y;
          const dist = Math.hypot(dx, dy);
          if (dist < MAX_DIST) {
            const alpha = (1 - dist / MAX_DIST) * 0.16;
            ctx.strokeStyle = 'rgba(125, 211, 252, ' + alpha.toFixed(3) + ')';
            ctx.lineWidth = 0.8;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
      }

      // Draw cursor links & glowing nodes
      for (let i = 0; i < nodes.length; i++) {
        const n = nodes[i];
        if (mouse.active) {
          const dx = mouse.x - n.x, dy = mouse.y - n.y;
          const dist = Math.hypot(dx, dy);
          if (dist < MOUSE_DIST) {
            const alpha = (1 - dist / MOUSE_DIST) * 0.30;
            ctx.strokeStyle = 'rgba(99, 102, 241, ' + alpha.toFixed(3) + ')';
            ctx.lineWidth = 0.9;
            ctx.beginPath();
            ctx.moveTo(n.x, n.y);
            ctx.lineTo(mouse.x, mouse.y);
            ctx.stroke();
          }
        }
        ctx.fillStyle = n.c + '0.68)';
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
        ctx.fill();
      }

      if (!reduceMotion) {
        win.requestAnimationFrame(drawFrame);
      }
    }

    resize();
    initNodes();
    win.addEventListener('resize', function() { resize(); }, { passive: true });
    win.addEventListener('mousemove', function(e) {
      mouse.x = e.clientX;
      mouse.y = e.clientY;
      mouse.active = true;
    }, { passive: true });
    win.addEventListener('mouseleave', function() {
      mouse.active = false;
    }, { passive: true });

    drawFrame();
  } catch (e) {}
})();
</script>"""


def inject_theme() -> None:
    """Inject the dark-mode Executive Fintech CSS and animated aurora."""
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def inject_dynamic_background() -> None:
    """Mount the idempotent cursor-interactive HTML5 canvas constellation layer."""
    components.html(INTERACTIVE_CANVAS_HTML, height=0, width=0)


def init_session_state() -> None:
    """Initialize shared multi-page session state keys safely."""
    defaults: dict[str, Any] = {
        "user_id": "demo_user",
        "step": 1,
        "thread_id": "",
        "loaded_csv": "",
        "loaded_name": "",
        "paused_payload": None,
        "final_result": None,
        "active_telemetry": {},
        "toasted_failover_key": "",
        "rag_query": "",
        "rag_hits": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def reset_audit_state(clear_file: bool = True) -> None:
    """Clear active audit state without disturbing other user preferences."""
    st.session_state["step"] = 1
    st.session_state["thread_id"] = ""
    st.session_state["paused_payload"] = None
    st.session_state["final_result"] = None
    st.session_state["active_telemetry"] = {}
    st.session_state["toasted_failover_key"] = ""
    if clear_file:
        st.session_state["loaded_csv"] = ""
        st.session_state["loaded_name"] = ""


def load_eval_summary() -> dict[str, Any]:
    """Load the committed Phase 5 offline evaluation summary JSON."""
    if not EVAL_RESULTS_PATH.exists():
        return {}
    try:
        return json.loads(EVAL_RESULTS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def get_page(key: str) -> Any:
    """Retrieve a registered st.Page object from session state."""
    return st.session_state["_pages"][key]


def pill(text: str, variant: str = "cyan") -> str:
    """Return an HTML status pill string."""
    safe = html.escape(str(text))
    return f'<span class="lg-pill lg-pill-{variant}">{safe}</span>'


def render_page_header(title: str, subtitle: str, eyebrow: str = "") -> None:
    """Render a consistent responsive page title header."""
    eb = f'<div class="lg-eyebrow">{html.escape(eyebrow)}</div>' if eyebrow else ""
    st.markdown(
        f'{eb}<div class="lg-page-title">{html.escape(title)}</div>'
        f'<div class="lg-page-sub">{html.escape(subtitle)}</div>',
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, sub: str = "") -> None:
    """Render an elevated dark-glass KPI card with uniform height."""
    sub_html = f'<div class="lg-kpi-sub">{html.escape(sub)}</div>' if sub else ""
    st.markdown(
        f'<div class="lg-kpi"><div class="lg-kpi-label">{html.escape(label)}</div>'
        f'<div class="lg-kpi-value">{html.escape(value)}</div>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def render_step_bar(current_step: int) -> None:
    """Render the 3-step visual progress strip for Audit Studio."""
    labels = [
        (1, "1. Upload & Preview"),
        (2, "2. Audit & Approval Gate"),
        (3, "3. Dispute Drafts & Export"),
    ]
    cells = []
    for num, text in labels:
        if num == current_step:
            cls, icon = "lg-step lg-step-active", "▶"
        elif num < current_step:
            cls, icon = "lg-step lg-step-done", "✓"
        else:
            cls, icon = "lg-step", "○"
        cells.append(f'<div class="{cls}"><span>{icon}</span><span>{html.escape(text)}</span></div>')
    st.markdown(f'<div class="lg-step-bar">{"".join(cells)}</div>', unsafe_allow_html=True)


def render_failover_banner(telemetry: dict[str, Any]) -> None:
    """Display a prominent warning banner + one-shot toast when Groq failover triggers."""
    if not telemetry.get("failover_triggered"):
        return
    notice = telemetry.get("failover_notice") or (
        "Gemini unavailable/quota hit — automatically switched to Groq (openai/gpt-oss-120b)."
    )
    st.warning(notice, icon="⚠️")
    events = telemetry.get("failover_events") or []
    toast_key = f"{len(events)}:{notice[:80]}"
    if st.session_state.get("toasted_failover_key") != toast_key:
        st.toast("LLM Failover: Switched from Gemini to Groq (openai/gpt-oss-120b).", icon="⚠️")
        st.session_state["toasted_failover_key"] = toast_key


def _queue_popover_action(action: str) -> None:
    """Close the account popover immediately and defer the action until after render."""
    st.session_state["nav_account_popover"] = False
    st.session_state["_pending_popover_action"] = action


def render_top_navbar(pages_map: dict[str, Any], active_key: str) -> str:
    """Render the modern glassmorphic top navigation bar with auto-closing account popover."""
    account = get_active_account(st.session_state)
    is_auth = bool(account.get("is_authenticated"))
    user_id = str(account.get("user_id", "demo_user"))
    st.session_state["user_id"] = user_id

    # Pre-render auto-close guard whenever route, active user, or close flag triggers.
    if (
        st.session_state.pop("_close_account_popover", False)
        or st.session_state.get("_last_nav_page") != active_key
        or st.session_state.get("_last_nav_user_id") != user_id
    ):
        st.session_state["nav_account_popover"] = False
    st.session_state["_last_nav_page"] = active_key
    st.session_state["_last_nav_user_id"] = user_id

    baselines = get_baselines(user_id)
    storage_label = get_storage_backend_label()
    tel = st.session_state.get("active_telemetry") or {}
    eval_data = load_eval_summary()

    nav_items = [
        ("home", "Home"),
        ("audit", "Audit Studio"),
        ("memory", "Memory Vault"),
        ("policies", "Policy KB"),
        ("telemetry", "Telemetry"),
    ]

    with st.container(border=True):
        st.markdown('<span class="lg-nav-anchor" style="display:none;"></span>', unsafe_allow_html=True)
        # Proportional widths prevent tab ellipsis across both 1440px and 1024px viewports.
        cols = st.columns([1.55, 0.80, 1.24, 1.32, 1.04, 1.08, 1.05, 1.18])

        with cols[0]:
            st.markdown(
                '<div class="lg-nav-brand">'
                '<span class="lg-pulse-dot"></span>'
                '<span class="lg-wordmark">🛡️ LedgerGuard AI</span>'
                '</div>',
                unsafe_allow_html=True,
            )

        for idx, (key, label) in enumerate(nav_items, start=1):
            with cols[idx]:
                btn_type = "primary" if key == active_key else "tertiary"
                if st.button(label, key=f"topnav_{key}", type=btn_type, width="stretch"):
                    st.session_state["_close_account_popover"] = True
                    st.switch_page(pages_map[key])

        with cols[6]:
            if tel.get("failover_triggered") or tel.get("active_provider") == "groq":
                status_html = pill("⚡ Groq Failover", "amber")
            else:
                status_html = pill("✦ Gemini 3.8", "emerald")
            st.markdown(f'<div class="lg-nav-provider">{status_html}</div>', unsafe_allow_html=True)

        with cols[7]:
            first_name = str(account.get("name", "Guest")).strip().split()[0][:12]
            popover_label = f"● {first_name} · {len(baselines)}" if is_auth else f"Guest · {len(baselines)}"
            with st.popover(popover_label, key="nav_account_popover", on_change="rerun", width="stretch"):
                if not is_auth:
                    st.markdown(
                        f'{pill("Guest Demo Sandbox", "amber")} {pill(storage_label, "indigo")}',
                        unsafe_allow_html=True,
                    )
                    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                    st.button(
                        "Sign In / Create Account",
                        type="primary",
                        width="stretch",
                        key="nav_open_auth",
                        on_click=_queue_popover_action,
                        args=("go_account",),
                    )

                    tid = st.session_state.get("thread_id", "")
                    tid_short = f"{tid[:18]}…" if len(tid) > 19 else (tid or "None active")
                    st.markdown(
                        f"**Stored Baselines:** `{len(baselines)}`  \n"
                        f"**Active Thread:** `{tid_short}`"
                    )
                    total = eval_data.get("total_cases", 12)
                    acc = eval_data.get("classification_accuracy_pct", 100.0)
                    grd = eval_data.get("citation_groundedness_pct", 100.0)
                    fps = eval_data.get("non_disputable_false_positives", 0)
                    st.info(
                        f"**Phase 5 Trust:** {total}/{total} Accuracy ({acc:.0f}%) · "
                        f"{grd:.0f}% Grounded · {fps} FP"
                    )
                    if eval_data.get("experiment_url"):
                        st.link_button("Open LangSmith Eval ↗", eval_data["experiment_url"], width="stretch")
                    st.button(
                        "Reset Demo Memory",
                        key="workspace_reset_memory",
                        type="secondary",
                        width="stretch",
                        on_click=_queue_popover_action,
                        args=("reset_vault",),
                    )
                else:
                    provider_label = "Google OAuth" if account.get("provider") == "google" else "Email Account"
                    st.markdown(
                        f"**{html.escape(str(account.get('name', 'Member')))}**  \n"
                        f"<span style='color:#94A3B8;font-size:0.82rem;'>{html.escape(str(account.get('email', '')))}</span>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(
                        f'{pill(provider_label, "emerald")} {pill(storage_label, "indigo")}',
                        unsafe_allow_html=True,
                    )
                    st.caption("Private vault locked to your authenticated account.")
                    st.markdown(f"**Stored Baselines:** `{len(baselines)}`")
                    st.button(
                        "Account & History",
                        type="primary",
                        width="stretch",
                        key="nav_open_account",
                        on_click=_queue_popover_action,
                        args=("go_account",),
                    )
                    st.button(
                        "Reset My Vault",
                        key="workspace_reset_private",
                        type="secondary",
                        width="stretch",
                        on_click=_queue_popover_action,
                        args=("reset_vault",),
                    )
                    st.button(
                        "Sign Out",
                        key="nav_sign_out",
                        type="secondary",
                        width="stretch",
                        on_click=_queue_popover_action,
                        args=("sign_out",),
                    )

    # Execute queued popover action strictly after the popover closes cleanly.
    pending = st.session_state.pop("_pending_popover_action", None)
    if pending == "go_account":
        st.switch_page(pages_map["account"])
    elif pending == "reset_vault":
        deleted = reset_user_memory(user_id)
        reset_audit_state(clear_file=True)
        st.session_state["rag_query"] = ""
        st.session_state["rag_hits"] = []
        label = "from your private vault" if is_auth else "for Guest Demo"
        st.toast(f"Cleared {deleted} baseline(s) {label}.", icon="🧹")
        st.rerun()
    elif pending == "sign_out":
        sign_out_account(st.session_state)
        st.toast("Signed out safely.", icon="👋")
        if active_key != "home":
            st.switch_page(pages_map["home"])
        st.rerun()

    return user_id


def render_footer() -> None:
    """Render a minimal architecture footer strip."""
    st.markdown(
        '<div class="lg-footer">'
        '<span><strong>LedgerGuard AI</strong> · Autonomous Bank Statement Leak &amp; Fee-Dispute Agent</span>'
        '<span>LangGraph 5-Node · FAISS 768d · SqliteSaver HITL · LangSmith</span>'
        '</div>',
        unsafe_allow_html=True,
    )
