// FitStyle Butler v2 - Alarm Sound Engine
// Bikin bunyi beep pakai Web Audio API oscillator, tanpa perlu file .mp3 eksternal.

let audioCtx: AudioContext | null = null;
let beepIntervalId: ReturnType<typeof setInterval> | null = null;

function getContext(): AudioContext {
  if (!audioCtx) {
    const AC = window.AudioContext || (window as any).webkitAudioContext;
    audioCtx = new AC();
  }
  return audioCtx;
}

function beepOnce() {
  const ctx = getContext();
  if (ctx.state === 'suspended') ctx.resume();

  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();

  osc.type = 'sine';
  osc.frequency.setValueAtTime(880, now);
  osc.frequency.setValueAtTime(660, now + 0.15);

  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(0.4, now + 0.02);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.28);

  osc.connect(gain);
  gain.connect(ctx.destination);

  osc.start(now);
  osc.stop(now + 0.3);
}

export function startAlarmSound() {
  if (beepIntervalId) return; // sudah jalan
  beepOnce();
  beepIntervalId = setInterval(beepOnce, 700);
}

export function stopAlarmSound() {
  if (beepIntervalId) {
    clearInterval(beepIntervalId);
    beepIntervalId = null;
  }
}
