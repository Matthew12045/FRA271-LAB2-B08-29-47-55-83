"""Reproduce the TIM20 STEP-pulse glitch of motorxplorer.bin at f = 170 MHz / 65535 ~ 2594 Hz.

The firmware source is not available; the code below is a faithful re-implementation of what the
binary does, decompiled from Scripts/motorxplorer.bin (sha1 43c03edb...):

  MX_TIM20_Init (0x08002C9C):  htim20.Init.Prescaler = 0; Period = 0xFFFF;
                               htim20.Init.AutoReloadPreload = 0   <-- TIM_AUTORELOAD_PRELOAD_DISABLE (ARPE = 0)

  PWM_write(self, float freq, float duty) (0x080012B0), called by the stepper set function at
  0x0800125C with duty 50 % once per received command (1 kHz). (0x080014B8 is a twin with the same
  PSC/ARR logic, used by the other motor driver.)
      period = (uint32_t)(clk / freq);
      psc    = (uint16_t)((period + 65534) / 65535) - 1;     // ceil(period / 65535) - 1
      arr    = (uint16_t)(clk / (psc + 1) / freq - 1.0f);
      ccr    = (uint16_t)(arr * duty / 100.0);
      TIMx->PSC = psc;        // 0x08001412  str [TIM, #0x28]  -> buffered, applied at next update event
      TIMx->ARR = arr;        // 0x0800141E  str [TIM, #0x2C]  -> ARPE = 0, so applied IMMEDIATELY
      TIMx->CCRx = ccr;       // no EGR / no UG, no ARPE check

STM32 timer rules used by the simulator (RM0440 sec. 28.3.1-28.3.2):
  * PSC is always shadow-buffered: a new PSC only takes effect at the next update event (UEV).
  * ARR is shadow-buffered only when CR1.ARPE = 1; with ARPE = 0 a write changes the live compare at once.
  * Up-counting: UEV when CNT == ARR; if ARR is written below the current CNT, CNT runs on to 0xFFFF,
    wraps to 0 and only then reaches ARR (one very long period).
  * PWM mode 1 on CH3 (PC8): the rising STEP edge is at every UEV (CNT -> 0).

Run:  python3 tim20_psc_glitch_repro.py   (writes tim20_psc_glitch_repro.png next to this file)
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

CLK = np.float32(170e6)
TS = 1e-3  # host command period (Simulink Ts = 1 ms)


def firmware_regs(freq: float) -> tuple[int, int]:
    """PSC, ARR exactly as PWM_write computes them (float32 arithmetic, C truncation)."""
    f = np.float32(freq)
    period = int(np.uint32(CLK / f))
    psc = ((period + 65534) // 65535 - 1) & 0xFFFF
    arr = int(np.float32(CLK / np.float32(psc + 1) / f) - np.float32(1.0)) & 0xFFFF
    return psc, arr


def fixed_psc_regs(freq: float, psc: int = 12) -> tuple[int, int]:
    """Proposed fix B: constant prescaler, only ARR changes."""
    arr = int(round(float(CLK) / (psc + 1) / freq)) - 1
    return psc, max(1, min(0xFFFF, arr))


class Tim20:
    """Event-level model of a 16-bit up-counting STM32 timer (times in 170 MHz ticks)."""

    def __init__(self, arpe: bool):
        self.arpe = arpe
        self.psc = self.psc_pre = 0
        self.arr = self.arr_pre = 0xFFFF
        self.t_uev = 0          # tick of last update event (CNT = 0 there)
        self.wrap = False       # CNT passed ARR and must roll over 0xFFFF first

    def _next_uev(self) -> int:
        n = self.arr + 1 + (65536 if self.wrap else 0)
        return self.t_uev + n * (self.psc + 1)

    def run_until(self, t: int, edges: list[int]) -> None:
        while (nxt := self._next_uev()) <= t:
            edges.append(nxt)
            self.t_uev = nxt
            self.wrap = False
            self.psc = self.psc_pre                 # PSC shadow load
            if self.arpe:
                self.arr = self.arr_pre             # ARR shadow load

    def write(self, t: int, psc: int, arr: int) -> None:
        self.psc_pre = psc
        if self.arpe:
            self.arr_pre = arr
        else:
            cnt = (t - self.t_uev) // (self.psc + 1)
            self.arr = arr
            self.wrap = cnt > arr                   # ARR fell under CNT -> roll over 0xFFFF


def simulate(f_cmd, regs_fn, arpe: bool):
    """f_cmd: array of commanded Hz at each 1 ms host sample. Returns STEP edge times (s)."""
    tim = Tim20(arpe)
    edges: list[int] = []
    tick_per_ts = int(round(float(CLK) * TS))
    for k, f in enumerate(f_cmd):
        t = k * tick_per_ts
        tim.run_until(t, edges)
        tim.write(t, *regs_fn(f))
    tim.run_until(len(f_cmd) * tick_per_ts, edges)
    return np.asarray(edges, dtype=np.float64) / float(CLK)


def r8_ramp(accel: float, f_max: float = 8000.0) -> np.ndarray:
    """Experiment Scheduler mode 5: 0.5 s lock at 200 Hz, then 200 -> f_max at accel Hz/s, 1 s hold."""
    t_ramp = (f_max - 200.0) / accel
    t = np.arange(0.0, 0.5 + t_ramp + 1.0, TS)
    return np.where(t < 0.5, 200.0, np.minimum(f_max, 200.0 + accel * (t - 0.5)))


def glitches(edges: np.ndarray, f_cmd: np.ndarray, tol: float = 0.25):
    """Pulse periods that deviate > tol from the commanded period at that moment."""
    per = np.diff(edges)
    t_mid = edges[1:]
    fc = f_cmd[np.minimum((t_mid / TS).astype(int), len(f_cmd) - 1)]
    ratio = per * fc
    bad = np.abs(ratio - 1.0) > tol
    return t_mid[bad], fc[bad], ratio[bad], t_mid, fc, ratio


def main() -> None:
    accel = 4000.0
    f_cmd = r8_ramp(accel)
    t_cmd = np.arange(len(f_cmd)) * TS
    expected = np.concatenate([[0.0], np.cumsum(f_cmd) * TS])  # ideal STEP count

    cases = {
        "as shipped (ARPE=0)": simulate(f_cmd, firmware_regs, arpe=False),
        "fix A: ARPE=1": simulate(f_cmd, firmware_regs, arpe=True),
        "fix B: fixed PSC=12, ARPE=1": simulate(f_cmd, fixed_psc_regs, arpe=True),
    }

    print(f"R8 ramp 200 -> 8000 Hz at {accel:.0f} Hz/s, host update every {TS*1e3:.0f} ms\n")
    print("PSC switch points of PWM_write:")
    prev = firmware_regs(200.0)[0]
    for f in np.arange(200.0, 8000.0, 0.01):
        p = firmware_regs(f)[0]
        if p != prev:
            print(f"  {f:8.2f} Hz : PSC {prev} -> {p}")
            prev = p
    print()
    for name, e in cases.items():
        tb, fb, rb, *_ = glitches(e, f_cmd)
        lost = expected[-1] - len(e)
        print(f"{name:30s} edges={len(e):6d}  abnormal periods={len(tb):3d}  "
              f"lag vs command at end = {lost:+.1f} steps")
        for t, f, r in list(zip(tb, fb, rb))[:8]:
            print(f"    t={t:7.4f} s  f_cmd={f:7.1f} Hz  period = {r:5.2f} x nominal")
    print()

    # ---- figure ---------------------------------------------------------------
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    for (name, e), c in zip(cases.items(), ["#c0392b", "#2471a3", "#1e8449"]):
        _, _, _, tm, fc, ratio = glitches(e, f_cmd)
        axs[0].plot(fc, ratio, ".", ms=2.5, color=c, label=name)
        n_act = np.searchsorted(e, t_cmd, side="right")
        axs[1].plot(f_cmd, expected[:-1] - n_act, lw=1.4, color=c, label=name)
    for ax in axs:
        for fx in (170e6 / 65535 / 3, 170e6 / 65535 / 2, 170e6 / 65535):
            ax.axvline(fx, color="0.6", ls="--", lw=0.8)
        ax.grid(alpha=0.3)
    axs[0].set_ylabel("STEP period / commanded period")
    axs[0].set_ylim(0.5, 2.3)
    axs[0].set_title(f"TIM20 STEP pulses during R8 ramp ({accel:.0f} Hz/s) - firmware model")
    axs[0].annotate("PSC 1→0, ARR loaded early:\none period ×2 at 2594 Hz",
                    xy=(170e6 / 65535, 2.0), xytext=(3600, 1.9), arrowprops=dict(arrowstyle="->"))
    axs[1].set_ylabel("pulses behind command")
    axs[1].set_xlabel("commanded STEP frequency (Hz)")
    axs[1].set_xlim(200, 8000)
    axs[1].legend(loc="upper left")
    fig.tight_layout()
    out = Path(__file__).with_suffix(".png")
    fig.savefig(out, dpi=150)
    print("figure:", out)


if __name__ == "__main__":
    main()
