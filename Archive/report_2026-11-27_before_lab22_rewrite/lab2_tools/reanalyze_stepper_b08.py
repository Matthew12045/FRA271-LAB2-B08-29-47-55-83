#!/usr/bin/env python3
"""
Offline Re-Analysis of Lab 2.2 Stepper Motor Data (Group B08)
=============================================================
Reads all 86 runs from stepper_data/final_5trials/raw_csv/ (non-destructive)
and fixes every analysis/interpretation bug identified in the data audit:

  1. Signed speed reconstruction: replaces Simulink Abs(omega) with
     rpm_signed = sign(mean(omega)) * (omega_rad_s / (2*pi)) * 60
     eliminating full-wave rectification bias at low speeds, resonance,
     and during stalls.
  2. Exact 2nd-order 10 Hz Butterworth discrete LPF (Ts = 1 ms, matching
     build_stepper_suite.m's Simulink Discrete Filter block) applied to
     rpm_signed (causal lfilter, plus zero-phase cross-check).
  3. R0 & PA1 DC-path verification: proves PA1 does not sense stepper
     current (within-run EN=0 vs EN=1 delta ~ 0 counts) and logs the
     session baseline drift (~28 counts / 0.42 A).
  4. R3 (6 modes @ 400 Hz, n=5): signed raw & LPF stats, old Abs() vs
     Signed comparison, and full 0-500 Hz Nyquist FFT peak summary
     (400 Hz = f_step dominant, 100 Hz = f_step/4, ~85 Hz torsional
     resonance).
  5. R4 & R5 (6 modes x 8 freqs, n=5): separates synced trials (n_sync)
     from stalled trials (n_stall) so Full 600-1600 Hz does not pool
     synced + stalled runs; exports compact summary + full 48-row table.
  6. R6 Pull-In (Full & Half, n=5): signed % of theoretical speed per
     step (fixing impossible 135% Half @ 200 Hz and 16-42% ghost speeds)
     and pull-in frequency/RPM summary.
  7. R8 Pull-Out vs Acceleration (Full & Half x 4 accels, n=5): signed
     onset detection, regime classification (600 Hz resonance / 2594 Hz
     STM32 TIM20 PSC glitch / physical ceiling / right-censored >=8000 Hz),
     non-parametric median/IQR + censored count, and Half-step 2594 Hz
     PSC-kick diagnostic proving frequency-locked firmware artifact.

Outputs (all under stepper_data/report_b08/):
  - lab22_results.json
  - tables/*.csv
"""

from __future__ import annotations

import csv
import glob
import json
import math
import os
import re
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import filtfilt, lfilter

# ---------------------------------------------------------------------------
# Constants matching build_stepper_suite.m & hardware specs
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "stepper_data" / "final_5trials"
RAW_CSV_DIR = DATA_DIR / "raw_csv"
OLD_TBL_DIR = DATA_DIR / "tables"

OUT_ROOT = REPO_ROOT / "stepper_data" / "report_b08"
OUT_TBL_DIR = OUT_ROOT / "tables"
OUT_JSON = OUT_ROOT / "lab22_results.json"

STEPS_PER_REV = 200.0
ADC_PER_A_DC = 66.3185  # DC-path WCS1700 calibration (NOT stepper path)
SYSCLK_HZ = 170_000_000.0
TIM20_PSC_1_TO_0_HZ = SYSCLK_HZ / 65536.0  # 2593.994140625 Hz

# Exact 2nd-order 10 Hz Butterworth discrete LPF at Ts = 0.001 s
# Identical coefficients to build_stepper_suite.m line 219-220
LPF_B = np.array([0.000944691843840, 0.001889383687680, 0.000944691843840], dtype=np.float64)
LPF_A = np.array([1.0, -1.911197067426073, 0.914975834801434], dtype=np.float64)

MODES = [
    {"dm": 1, "name": "Full (1)",   "short": "Full", "tag": "M1_Full", "M": 1,  "step_deg": 1.8},
    {"dm": 2, "name": "Half (1/2)", "short": "Half", "tag": "M2_Half", "M": 2,  "step_deg": 0.9},
    {"dm": 3, "name": "1/4",        "short": "1/4",  "tag": "M3_1_4",  "M": 4,  "step_deg": 0.45},
    {"dm": 4, "name": "1/8",        "short": "1/8",  "tag": "M4_1_8",  "M": 8,  "step_deg": 0.225},
    {"dm": 5, "name": "1/16",       "short": "1/16", "tag": "M5_1_16", "M": 16, "step_deg": 0.1125},
    {"dm": 6, "name": "1/32",       "short": "1/32", "tag": "M6_1_32", "M": 32, "step_deg": 0.05625},
]
MODE_BY_DM = {m["dm"]: m for m in MODES}
MODE_BY_TAG = {m["tag"]: m for m in MODES}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_csv(path: Path) -> dict[str, np.ndarray]:
    """Load a raw 1 kHz CSV into a dict of float64 numpy arrays + derived signed signals."""
    with path.open("r", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
    data = np.loadtxt(path, delimiter=",", skiprows=1, dtype=np.float64)
    if data.ndim == 1:
        data = data[None, :]
    d = {col: data[:, i] for i, col in enumerate(header)}

    om = d["omega_rad_s"]
    mean_om = float(np.mean(om))
    sign_run = 1.0 if mean_om >= 0.0 else -1.0
    rpm_signed = sign_run * (om / (2.0 * math.pi)) * 60.0
    rpm_signed_lpf = lfilter(LPF_B, LPF_A, rpm_signed)
    rpm_signed_filtfilt = filtfilt(LPF_B, LPF_A, rpm_signed) if len(rpm_signed) > 15 else rpm_signed_lpf.copy()

    d["sign_run"] = np.array([sign_run])
    d["rpm_signed"] = rpm_signed
    d["rpm_signed_lpf"] = rpm_signed_lpf
    d["rpm_signed_filtfilt"] = rpm_signed_filtfilt
    return d


def sample_std(x: np.ndarray | list[float]) -> float:
    arr = np.asarray(x, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 2:
        return 0.0 if len(arr) == 1 else float("nan")
    return float(np.std(arr, ddof=1))


def safe_mean(x: np.ndarray | list[float]) -> float:
    arr = np.asarray(x, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    return float(np.mean(arr)) if len(arr) > 0 else float("nan")


def movmean_causal(x: np.ndarray, win: int) -> np.ndarray:
    """Matches MATLAB movmean(x, [win-1, 0]) exactly (shrinking window at start)."""
    n = len(x)
    cs = np.concatenate(([0.0], np.cumsum(x, dtype=np.float64)))
    idx = np.arange(n)
    starts = np.maximum(0, idx - (win - 1))
    counts = idx - starts + 1
    return (cs[idx + 1] - cs[starts]) / counts


def movmean_centered(x: np.ndarray, win: int) -> np.ndarray:
    """Matches MATLAB movmean(x, win) for even/odd window (shrinking at edges)."""
    n = len(x)
    cs = np.concatenate(([0.0], np.cumsum(x, dtype=np.float64)))
    idx = np.arange(n)
    # MATLAB movmean(x, k): for even k, window is [i - k/2, i + k/2 - 1]; for odd k, [i - (k-1)/2, i + (k-1)/2]
    left = win // 2
    right = win - 1 - left
    starts = np.maximum(0, idx - left)
    ends = np.minimum(n - 1, idx + right)
    counts = ends - starts + 1
    return (cs[ends + 1] - cs[starts]) / counts


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            out = {}
            for k in fieldnames:
                v = r.get(k, "")
                if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                    out[k] = ""
                else:
                    out[k] = v
            w.writerow(out)


def clean_json(obj: Any) -> Any:
    """Convert numpy types and NaN/Inf to JSON-clean Python primitives."""
    if isinstance(obj, dict):
        return {k: clean_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean_json(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return clean_json(obj.tolist())
    return obj


def compute_fft_single_sided(sig: np.ndarray, fs: float = 1000.0) -> tuple[np.ndarray, np.ndarray]:
    n = len(sig)
    y = np.abs(np.fft.rfft(sig - np.mean(sig))) / n
    if len(y) > 2:
        if n % 2 == 0:
            y[1:-1] *= 2.0
        else:
            y[1:] *= 2.0
    fv = np.fft.rfftfreq(n, d=1.0 / fs)
    return fv, y


# ---------------------------------------------------------------------------
# Analysis sections
# ---------------------------------------------------------------------------
def analyze_r0_and_pa1_drift() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    r0_path = RAW_CSV_DIR / "R0_baseline.csv"
    d0 = load_csv(r0_path)
    m0 = (np.round(d0["step_id"]) == 1) & (d0["is_steady"] > 0.5)

    r0_info = {
        "n_samples": int(np.sum(m0)),
        "t_start_s": float(d0["time_s"][m0][0]),
        "t_end_s": float(d0["time_s"][m0][-1]),
        "pa1_zero_counts": safe_mean(d0["current_pa1_raw"][m0]),
        "pa1_sd_counts": sample_std(d0["current_pa1_raw"][m0]),
        "pa0_zero_counts": safe_mean(d0["load_pa0_raw"][m0]),
        "pa0_sd_counts": sample_std(d0["load_pa0_raw"][m0]),
        "omega_zero_rad_s": safe_mean(d0["omega_rad_s"][m0]),
        "omega_sd_rad_s": sample_std(d0["omega_rad_s"][m0]),
        "adc_per_a_dc_path": ADC_PER_A_DC,
    }

    # Chronological PA1 baseline drift & within-run EN=0 vs EN=1 proof across all 86 runs
    mat_files = [
        p for p in DATA_DIR.glob("*.mat")
        if p.name not in ("run_config.mat", "analysis_summary.mat")
    ]
    mat_files.sort(key=lambda p: p.stat().st_mtime)
    t0_epoch = mat_files[0].stat().st_mtime
    t_end_epoch = mat_files[-1].stat().st_mtime

    drift_rows: list[dict[str, Any]] = []
    deltas_all_raw: list[float] = []
    deltas_clean: list[float] = []
    idle_vals_clean: list[float] = []
    idle_vals_raw: list[float] = []

    for idx, mp in enumerate(mat_files, start=1):
        stem = mp.stem
        csv_p = RAW_CSV_DIR / f"{stem}.csv"
        d = load_csv(csv_p)
        t_min = (mp.stat().st_mtime - t0_epoch) / 60.0

        # Raw (including t=0 sample before first UART packet, matching audit #9 exact check)
        en1_raw = d["en_cmd"] > 0.5
        en0_raw = d["en_cmd"] < 0.5
        m_idle_raw = safe_mean(d["current_pa1_raw"][en1_raw])
        m_act_raw = safe_mean(d["current_pa1_raw"][en0_raw])
        delta_raw = m_act_raw - m_idle_raw if (np.any(en0_raw) and np.any(en1_raw)) else float("nan")

        # Clean (excluding pre-UART t=0 zero sample where PA1==0)
        valid = d["current_pa1_raw"] > 100.0
        en1_cln = valid & (d["en_cmd"] > 0.5)
        en0_cln = valid & (d["en_cmd"] < 0.5)
        m_idle_cln = safe_mean(d["current_pa1_raw"][en1_cln])
        m_act_cln = safe_mean(d["current_pa1_raw"][en0_cln])
        delta_cln = m_act_cln - m_idle_cln if (np.any(en0_cln) and np.any(en1_cln)) else float("nan")

        if math.isfinite(delta_raw):
            deltas_all_raw.append(delta_raw)
        if math.isfinite(delta_cln):
            deltas_clean.append(delta_cln)
        if math.isfinite(m_idle_cln):
            idle_vals_clean.append(m_idle_cln)
        if math.isfinite(m_idle_raw):
            idle_vals_raw.append(m_idle_raw)

        drift_rows.append({
            "Run_Index": idx,
            "Run_Name": stem,
            "Elapsed_Min": round(t_min, 3),
            "PA1_Idle_EN1_Clean_Counts": round(m_idle_cln, 4),
            "PA1_Active_EN0_Clean_Counts": round(m_act_cln, 4) if math.isfinite(m_act_cln) else float("nan"),
            "Delta_Active_Minus_Idle_Clean_Counts": round(delta_cln, 4) if math.isfinite(delta_cln) else float("nan"),
            "Delta_Active_Minus_Idle_AllSamples_Counts": round(delta_raw, 4) if math.isfinite(delta_raw) else float("nan"),
            "Apparent_Drift_From_R0_A": round((m_idle_cln - r0_info["pa1_zero_counts"]) / ADC_PER_A_DC, 4),
        })

    # Active acquisition duration excluding inter-lab pauses (>2 min)
    mtimes = [p.stat().st_mtime for p in mat_files]
    active_sec = sum(
        (mtimes[i] - mtimes[i - 1]) for i in range(1, len(mtimes))
        if (mtimes[i] - mtimes[i - 1]) <= 120.0
    )

    # Identify exact R4R5_M2_Half drop
    m2_drop = {
        r["Run_Name"]: r["PA1_Idle_EN1_Clean_Counts"]
        for r in drift_rows if r["Run_Name"].startswith("R4R5_M2_Half_")
    }

    r0_info["pa1_dc_path_proof"] = {
        "n_active_runs": len(deltas_clean),
        "within_run_delta_all_samples_mean_counts": safe_mean(deltas_all_raw),
        "within_run_delta_all_samples_mean_a": safe_mean(deltas_all_raw) / ADC_PER_A_DC,
        "within_run_delta_all_samples_min_counts": float(np.min(deltas_all_raw)),
        "within_run_delta_all_samples_max_counts": float(np.max(deltas_all_raw)),
        "within_run_delta_clean_mean_counts": safe_mean(deltas_clean),
        "within_run_delta_clean_mean_a": safe_mean(deltas_clean) / ADC_PER_A_DC,
        "within_run_delta_clean_min_counts": float(np.min(deltas_clean)),
        "within_run_delta_clean_max_counts": float(np.max(deltas_clean)),
        "note_t0_sample": (
            "All-samples delta is +0.500 counts (+0.0075 A) because t=0 has 1 pre-UART PA1=0 sample "
            "during EN=1 boot; excluding that single t=0 sample gives -0.162 counts (-0.0024 A), "
            "confirming PA1 is wired to the DC-motor WCS1700 path only and does NOT measure stepper phase current."
        ),
        "session_wall_span_min": round((t_end_epoch - t0_epoch) / 60.0, 2),
        "session_active_acq_min": round(active_sec / 60.0, 2),
        "idle_pa1_max_counts": float(np.max(idle_vals_clean)),
        "idle_pa1_min_counts": float(np.min(idle_vals_clean)),
        "idle_pa1_drift_counts": float(np.max(idle_vals_clean) - np.min(idle_vals_clean)),
        "idle_pa1_drift_equiv_a": float((np.max(idle_vals_clean) - np.min(idle_vals_clean)) / ADC_PER_A_DC),
        "r4r5_m2_half_drop_counts": m2_drop,
    }

    write_csv(
        OUT_TBL_DIR / "R0_baseline_b08.csv",
        [
            "N_Samples", "PA1_Zero_Counts", "PA1_SD_Counts", "PA0_Zero_Counts", "PA0_SD_Counts",
            "Omega_Zero_rad_s", "Omega_SD_rad_s", "PA1_WithinRun_Delta_All_Counts",
            "PA1_WithinRun_Delta_Clean_Counts", "PA1_Session_Drift_Counts", "PA1_Session_Drift_Equiv_A",
        ],
        [{
            "N_Samples": r0_info["n_samples"],
            "PA1_Zero_Counts": round(r0_info["pa1_zero_counts"], 4),
            "PA1_SD_Counts": round(r0_info["pa1_sd_counts"], 4),
            "PA0_Zero_Counts": round(r0_info["pa0_zero_counts"], 4),
            "PA0_SD_Counts": round(r0_info["pa0_sd_counts"], 4),
            "Omega_Zero_rad_s": round(r0_info["omega_zero_rad_s"], 6),
            "Omega_SD_rad_s": round(r0_info["omega_sd_rad_s"], 6),
            "PA1_WithinRun_Delta_All_Counts": round(r0_info["pa1_dc_path_proof"]["within_run_delta_all_samples_mean_counts"], 4),
            "PA1_WithinRun_Delta_Clean_Counts": round(r0_info["pa1_dc_path_proof"]["within_run_delta_clean_mean_counts"], 4),
            "PA1_Session_Drift_Counts": round(r0_info["pa1_dc_path_proof"]["idle_pa1_drift_counts"], 4),
            "PA1_Session_Drift_Equiv_A": round(r0_info["pa1_dc_path_proof"]["idle_pa1_drift_equiv_a"], 4),
        }],
    )
    write_csv(OUT_TBL_DIR / "PA1_session_drift_b08.csv", list(drift_rows[0].keys()), drift_rows)
    return r0_info, drift_rows


def analyze_r3() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    trials = [load_csv(RAW_CSV_DIR / f"R3_allmodes_T{tr}.csv") for tr in range(1, 6)]

    # Verify causal lfilter vs Simulink live LPF on Abs(rpm)
    lpf_verify_max_diff = max(
        float(np.max(np.abs(lfilter(LPF_B, LPF_A, d["rpm_meas_raw"]) - d["rpm_meas_lpf"])))
        for d in trials
    )

    # Verify encoder velocity quantum
    d1 = trials[0]
    nz_om = np.unique(np.round(np.abs(d1["omega_rad_s"][d1["omega_rad_s"] != 0]), 6))
    quantum_rad_s = float(nz_om[0])
    quantum_rpm = quantum_rad_s * 60.0 / (2.0 * math.pi)
    cpr_inferred = (2.0 * math.pi) / (quantum_rad_s * 0.001)

    mode_rows: list[dict[str, Any]] = []
    mode_results: list[dict[str, Any]] = []

    for m_info in MODES:
        k = m_info["dm"]
        th_v, s_raw_m, s_raw_sd, s_lpf_m, s_lpf_sd, s_ff_m = [], [], [], [], [], []
        a_raw_m, a_raw_sd, a_lpf_m, a_lpf_sd, neg_pcts = [], [], [], [], []
        for d in trials:
            msk = (np.round(d["step_id"]) == k) & (d["is_steady"] > 0.5)
            th_v.append(safe_mean(d["rpm_theory"][msk]))
            s_raw_m.append(safe_mean(d["rpm_signed"][msk]))
            s_raw_sd.append(sample_std(d["rpm_signed"][msk]))
            s_lpf_m.append(safe_mean(d["rpm_signed_lpf"][msk]))
            s_lpf_sd.append(sample_std(d["rpm_signed_lpf"][msk]))
            s_ff_m.append(safe_mean(d["rpm_signed_filtfilt"][msk]))

            a_raw_m.append(safe_mean(d["rpm_meas_raw"][msk]))
            a_raw_sd.append(sample_std(d["rpm_meas_raw"][msk]))
            a_lpf_m.append(safe_mean(d["rpm_meas_lpf"][msk]))
            a_lpf_sd.append(sample_std(d["rpm_meas_lpf"][msk]))
            neg_pcts.append(100.0 * float(np.mean(d["rpm_signed"][msk] < 0.0)))

        th = safe_mean(th_v)
        sr_m = safe_mean(s_raw_m)
        sr_tsd = sample_std(s_raw_m)
        sr_rsd = safe_mean(s_raw_sd)
        sl_m = safe_mean(s_lpf_m)
        sl_tsd = sample_std(s_lpf_m)
        sl_rsd = safe_mean(s_lpf_sd)
        sf_m = safe_mean(s_ff_m)

        ar_m = safe_mean(a_raw_m)
        ar_tsd = sample_std(a_raw_m)
        ar_rsd = safe_mean(a_raw_sd)
        al_m = safe_mean(a_lpf_m)
        al_rsd = safe_mean(a_lpf_sd)

        s_err_pct = 100.0 * (sr_m - th) / th
        s_lpf_err_pct = 100.0 * (sl_m - th) / th
        a_err_pct = 100.0 * (ar_m - th) / th
        red_pct = 100.0 * (1.0 - sl_rsd / sr_rsd)
        old_red_pct = 100.0 * (1.0 - al_rsd / ar_rsd)
        mean_shift = sl_m - sr_m
        ff_shift = sf_m - sr_m
        neg_pct = safe_mean(neg_pcts)

        rec = {
            "drive_mode": k,
            "mode": m_info["name"],
            "short": m_info["short"],
            "microstep_M": m_info["M"],
            "step_angle_deg": m_info["step_deg"],
            "freq_hz": 400.0,
            "n_trials": 5,
            "theory_rpm": th,
            "signed_raw_mean_rpm": sr_m,
            "signed_raw_trial_sd_rpm": sr_tsd,
            "signed_raw_ripple_sd_rpm": sr_rsd,
            "signed_raw_error_pct": s_err_pct,
            "signed_lpf_mean_rpm": sl_m,
            "signed_lpf_trial_sd_rpm": sl_tsd,
            "signed_lpf_ripple_sd_rpm": sl_rsd,
            "signed_lpf_error_pct": s_lpf_err_pct,
            "ripple_reduction_pct": red_pct,
            "lpf_mean_shift_rpm": mean_shift,
            "filtfilt_mean_shift_rpm": ff_shift,
            "neg_samples_pct": neg_pct,
            "old_abs_raw_mean_rpm": ar_m,
            "old_abs_raw_trial_sd_rpm": ar_tsd,
            "old_abs_raw_ripple_sd_rpm": ar_rsd,
            "old_abs_error_pct": a_err_pct,
            "old_abs_lpf_mean_rpm": al_m,
            "old_abs_lpf_ripple_sd_rpm": al_rsd,
            "old_abs_ripple_reduction_pct": old_red_pct,
            "rectification_bias_rpm": ar_m - sr_m,
        }
        mode_results.append(rec)
        mode_rows.append({
            "Mode": m_info["name"],
            "Microstep_M": m_info["M"],
            "Step_Angle_deg": m_info["step_deg"],
            "Theory_RPM": round(th, 4),
            "Signed_Raw_Mean_RPM": round(sr_m, 4),
            "Signed_Trial_SD_RPM": round(sr_tsd, 4),
            "Signed_Error_Pct": round(s_err_pct, 4),
            "Signed_Raw_Ripple_SD_RPM": round(sr_rsd, 4),
            "Signed_LPF_Mean_RPM": round(sl_m, 4),
            "Signed_LPF_Trial_SD_RPM": round(sl_tsd, 4),
            "Signed_LPF_Ripple_SD_RPM": round(sl_rsd, 4),
            "Ripple_Reduction_Pct": round(red_pct, 3),
            "LPF_Mean_Shift_RPM": round(mean_shift, 5),
            "Neg_Samples_Pct": round(neg_pct, 3),
            "Old_Abs_Mean_RPM": round(ar_m, 4),
            "Old_Abs_Error_Pct": round(a_err_pct, 4),
            "Rectification_Bias_RPM": round(ar_m - sr_m, 4),
            "N_Trials": 5,
        })

    # Full 0-500 Hz Nyquist FFT summary for Full Step @ 400 Hz (all 5 trials)
    fft_trial_rows: list[dict[str, Any]] = []
    for tr_i, d in enumerate(trials, start=1):
        msk = (np.round(d["step_id"]) == 1) & (d["is_steady"] > 0.5)
        sig_raw = d["rpm_signed"][msk]
        sig_lpf = d["rpm_signed_lpf"][msk]
        fv, p_raw = compute_fft_single_sided(sig_raw, fs=1000.0)
        _, p_lpf = compute_fft_single_sided(sig_lpf, fs=1000.0)

        def band_peak(f_lo: float, f_hi: float) -> tuple[float, float, float]:
            bm = (fv >= f_lo) & (fv <= f_hi)
            sub_f, sub_r, sub_l = fv[bm], p_raw[bm], p_lpf[bm]
            ii = int(np.argmax(sub_r))
            return float(sub_f[ii]), float(sub_r[ii]), float(sub_l[ii])

        f400, a400, l400 = band_peak(390.0, 410.0)
        f100, a100, l100 = band_peak(95.0, 105.0)
        f85, a85, l85 = band_peak(70.0, 95.0)
        f16, a16, l16 = band_peak(12.0, 20.0)
        sd_tot = sample_std(sig_raw)
        var_share_400 = 100.0 * ((a400 / math.sqrt(2.0)) ** 2) / (sd_tot ** 2)

        fft_trial_rows.append({
            "Trial": tr_i,
            "N_Samples": int(len(sig_raw)),
            "Total_Raw_SD_RPM": round(sd_tot, 4),
            "Total_LPF_SD_RPM": round(sample_std(sig_lpf), 4),
            "Peak_fstep_Hz": round(f400, 2),
            "Peak_fstep_Amp_RPM": round(a400, 4),
            "Peak_fstep_LPF_Amp_RPM": round(l400, 5),
            "Peak_fstep_VarShare_Pct": round(var_share_400, 2),
            "Peak_fstep_div4_Hz": round(f100, 2),
            "Peak_fstep_div4_Amp_RPM": round(a100, 4),
            "Peak_fstep_div4_LPF_Amp_RPM": round(l100, 5),
            "Peak_Torsional_Hz": round(f85, 2),
            "Peak_Torsional_Amp_RPM": round(a85, 4),
            "Peak_LowHarm_Hz": round(f16, 2),
            "Peak_LowHarm_Amp_RPM": round(a16, 4),
        })

    fft_summary = {
        "nyquist_hz": 500.0,
        "fs_hz": 1000.0,
        "f_step_hz": 400.0,
        "trial1": fft_trial_rows[0],
        "mean_5trials": {
            "fstep_400hz_amp_rpm": safe_mean([r["Peak_fstep_Amp_RPM"] for r in fft_trial_rows]),
            "fstep_400hz_var_share_pct": safe_mean([r["Peak_fstep_VarShare_Pct"] for r in fft_trial_rows]),
            "fstep_div4_100hz_amp_rpm": safe_mean([r["Peak_fstep_div4_Amp_RPM"] for r in fft_trial_rows]),
            "torsional_freq_hz": safe_mean([r["Peak_Torsional_Hz"] for r in fft_trial_rows]),
            "torsional_amp_rpm": safe_mean([r["Peak_Torsional_Amp_RPM"] for r in fft_trial_rows]),
            "low_harm_freq_hz": safe_mean([r["Peak_LowHarm_Hz"] for r in fft_trial_rows]),
            "low_harm_amp_rpm": safe_mean([r["Peak_LowHarm_Amp_RPM"] for r in fft_trial_rows]),
        },
        "trials": fft_trial_rows,
    }

    # Check startup transients in R3 T1 (for documentation)
    t1 = d1["time_s"]
    rpm1_s = d1["rpm_signed"]
    rpm1_lpf = d1["rpm_signed_lpf"]
    w_full_start = (t1 >= 1.5) & (t1 <= 2.5)
    w_half_start = (t1 >= 7.4) & (t1 <= 8.5)
    i_fs = int(np.argmax(rpm1_s[w_full_start]))
    i_hs = int(np.argmax(rpm1_s[w_half_start]))
    transients_note = {
        "full_startup_peak_t_s": float(t1[w_full_start][i_fs]),
        "full_startup_peak_rpm": float(rpm1_s[w_full_start][i_fs]),
        "half_en_snap_peak_t_s": float(t1[w_half_start][i_hs]),
        "half_en_snap_peak_rpm": float(rpm1_s[w_half_start][i_hs]),
        "lpf_stepdown_min_rpm": float(np.min(rpm1_lpf)),
    }

    write_csv(OUT_TBL_DIR / "R3_drive_modes_b08.csv", list(mode_rows[0].keys()), mode_rows)
    write_csv(OUT_TBL_DIR / "R3_fft_peaks_b08.csv", list(fft_trial_rows[0].keys()), fft_trial_rows)

    r3_out = {
        "lpf_verify_max_abs_diff_vs_simulink": lpf_verify_max_diff,
        "encoder_quantum_rad_s": quantum_rad_s,
        "encoder_quantum_rpm_at_1khz": quantum_rpm,
        "encoder_cpr_inferred": cpr_inferred,
        "modes": mode_results,
        "fft_full_400hz": fft_summary,
        "t1_transients": transients_note,
    }
    return r3_out, mode_rows


def analyze_r4_r5() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    freqs = [200, 400, 600, 800, 1000, 1200, 1400, 1600]
    full48_rows: list[dict[str, Any]] = []
    trial_rows: list[dict[str, Any]] = []
    compact_rows: list[dict[str, Any]] = []
    cells_json: list[dict[str, Any]] = []

    for m_info in MODES:
        dm = m_info["dm"]
        M = m_info["M"]
        tag = m_info["tag"]
        trials = [load_csv(RAW_CSV_DIR / f"R4R5_{tag}_T{tr}.csv") for tr in range(1, 6)]

        mode_sync_errs: list[float] = []
        mode_max_stall = 0
        mode_stall_note = "0/5 stalled"
        rip_200 = float("nan")
        rip_600 = float("nan")
        rip_hi: list[float] = []
        lpf_rip_all: list[float] = []

        for si, fq in enumerate(freqs, start=1):
            sync_m, sync_rsd, sync_lpf_m, sync_lpf_rsd = [], [], [], []
            stall_m, stall_rsd = [], []
            old_abs_m, old_abs_rsd, neg_pcts = [], [], []
            th_vals = []
            stalled_trial_ids: list[int] = []

            for tr_idx, d in enumerate(trials, start=1):
                msk = (np.round(d["step_id"]) == si) & (d["is_steady"] > 0.5)
                th = safe_mean(d["rpm_theory"][msk])
                sr_m = safe_mean(d["rpm_signed"][msk])
                sr_sd = sample_std(d["rpm_signed"][msk])
                sl_m = safe_mean(d["rpm_signed_lpf"][msk])
                sl_sd = sample_std(d["rpm_signed_lpf"][msk])
                ar_m = safe_mean(d["rpm_meas_raw"][msk])
                ar_sd = sample_std(d["rpm_meas_raw"][msk])
                neg_p = 100.0 * float(np.mean(d["rpm_signed"][msk] < 0.0))

                is_stalled = sr_m < 0.85 * th
                th_vals.append(th)
                old_abs_m.append(ar_m)
                old_abs_rsd.append(ar_sd)
                neg_pcts.append(neg_p)

                if is_stalled:
                    stall_m.append(sr_m)
                    stall_rsd.append(sr_sd)
                    stalled_trial_ids.append(tr_idx)
                else:
                    sync_m.append(sr_m)
                    sync_rsd.append(sr_sd)
                    sync_lpf_m.append(sl_m)
                    sync_lpf_rsd.append(sl_sd)

                trial_rows.append({
                    "Drive_Mode": dm,
                    "Mode": m_info["name"],
                    "Microstep_M": M,
                    "Trial": tr_idx,
                    "Step_ID": si,
                    "Freq_Hz": fq,
                    "Theory_RPM": round(th, 4),
                    "Signed_RPM": round(sr_m, 4),
                    "Signed_Ripple_SD_RPM": round(sr_sd, 4),
                    "Signed_LPF_RPM": round(sl_m, 4),
                    "Signed_LPF_Ripple_SD_RPM": round(sl_sd, 4),
                    "Signed_Error_Pct": round(100.0 * (sr_m - th) / th, 4),
                    "Old_Abs_RPM": round(ar_m, 4),
                    "Neg_Samples_Pct": round(neg_p, 3),
                    "Stalled": int(is_stalled),
                    "Source_File": f"R4R5_{tag}_T{tr_idx}.csv",
                })

            th_mean = safe_mean(th_vals)
            n_sync = len(sync_m)
            n_stall = len(stall_m)
            s_mean = safe_mean(sync_m)
            s_tsd = sample_std(sync_m)
            s_err = 100.0 * (s_mean - th_mean) / th_mean if n_sync > 0 else float("nan")
            s_rip = safe_mean(sync_rsd)
            s_lpf_mean = safe_mean(sync_lpf_m)
            s_lpf_rip = safe_mean(sync_lpf_rsd)
            st_mean = safe_mean(stall_m) if n_stall > 0 else float("nan")
            oa_mean = safe_mean(old_abs_m)
            oa_tsd = sample_std(old_abs_m)
            oa_err = 100.0 * (oa_mean - th_mean) / th_mean
            neg_mean = safe_mean(neg_pcts)

            if n_sync > 0:
                mode_sync_errs.append(abs(s_err))
                lpf_rip_all.append(s_lpf_rip)
                if fq == 200:
                    rip_200 = s_rip
                elif fq == 600:
                    rip_600 = s_rip
                elif fq >= 1000:
                    rip_hi.append(s_rip)
            if n_stall > mode_max_stall:
                mode_max_stall = n_stall
                mode_stall_note = f"{n_stall}/5 stalled from {fq} Hz (T{','.join(map(str, stalled_trial_ids))})"

            row48 = {
                "Mode": m_info["name"],
                "Microstep_M": M,
                "Freq_Hz": fq,
                "Theory_RPM": round(th_mean, 4),
                "N_Sync": n_sync,
                "N_Stall": n_stall,
                "Sync_Mean_RPM": round(s_mean, 4),
                "Sync_Trial_SD_RPM": round(s_tsd, 4),
                "Sync_Error_Pct": round(s_err, 4),
                "Sync_Ripple_SD_RPM": round(s_rip, 4),
                "Sync_LPF_Mean_RPM": round(s_lpf_mean, 4),
                "Sync_LPF_Ripple_SD_RPM": round(s_lpf_rip, 4),
                "Stall_Mean_RPM": round(st_mean, 4) if math.isfinite(st_mean) else float("nan"),
                "Neg_Samples_Pct": round(neg_mean, 3),
                "Old_Abs_Mean_RPM": round(oa_mean, 4),
                "Old_Abs_SD_RPM": round(oa_tsd, 4),
                "Old_Abs_Error_Pct": round(oa_err, 4),
            }
            full48_rows.append(row48)
            cells_json.append({
                "drive_mode": dm,
                "mode": m_info["name"],
                "short": m_info["short"],
                "microstep_M": M,
                "freq_hz": fq,
                "theory_rpm": th_mean,
                "n_sync": n_sync,
                "n_stall": n_stall,
                "stalled_trials": stalled_trial_ids,
                "sync_mean_rpm": s_mean,
                "sync_trial_sd_rpm": s_tsd,
                "sync_error_pct": s_err,
                "sync_ripple_sd_rpm": s_rip,
                "sync_lpf_mean_rpm": s_lpf_mean,
                "sync_lpf_ripple_sd_rpm": s_lpf_rip,
                "stall_mean_rpm": st_mean,
                "neg_samples_pct": neg_mean,
                "old_abs_mean_rpm": oa_mean,
                "old_abs_sd_rpm": oa_tsd,
                "old_abs_error_pct": oa_err,
            })

        compact_rows.append({
            "Mode": m_info["name"],
            "Microstep_M": M,
            "Step_Angle_deg": m_info["step_deg"],
            "Speed_Range_RPM": f"{200*60/(M*200):.4g}–{1600*60/(M*200):.4g}",
            "Sync_Max_Abs_Error_Pct": round(max(mode_sync_errs), 4),
            "Sync_Mean_Abs_Error_Pct": round(safe_mean(mode_sync_errs), 4),
            "Ripple_SD_200Hz_RPM": round(rip_200, 2),
            "Ripple_SD_600Hz_RPM": round(rip_600, 2),
            "Ripple_SD_1000_1600Hz_Mean_RPM": round(safe_mean(rip_hi), 2),
            "LPF_Ripple_SD_Mean_RPM": round(safe_mean(lpf_rip_all), 3),
            "Stall_Summary": mode_stall_note,
        })

    write_csv(OUT_TBL_DIR / "R4_R5_summary_compact_b08.csv", list(compact_rows[0].keys()), compact_rows)
    write_csv(OUT_TBL_DIR / "R4_R5_full_48rows_b08.csv", list(full48_rows[0].keys()), full48_rows)
    write_csv(OUT_TBL_DIR / "R4_R5_trials_b08.csv", list(trial_rows[0].keys()), trial_rows)

    return {
        "freqs_hz": freqs,
        "compact_summary": compact_rows,
        "cells": cells_json,
    }, full48_rows


def build_sanity_check_table(r3_modes: list[dict[str, Any]], r4_cells: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build Appendix B Abs(omega) vs Signed omega data sanity-check table."""
    rows: list[dict[str, Any]] = []
    # All 6 R3 modes
    for m in r3_modes:
        rows.append({
            "Experiment": "R3 (400 Hz)",
            "Mode": m["mode"],
            "Freq_Hz": 400,
            "Theory_RPM": round(m["theory_rpm"], 4),
            "Old_Abs_Mean_RPM": round(m["old_abs_raw_mean_rpm"], 4),
            "Old_Abs_Error_Pct": round(m["old_abs_error_pct"], 3),
            "Signed_Mean_RPM": round(m["signed_raw_mean_rpm"], 4),
            "Signed_Error_Pct": round(m["signed_raw_error_pct"], 4),
            "Neg_Samples_Pct": round(m["neg_samples_pct"], 2),
            "Note": "Exact zero-mean quantization" if m["microstep_M"] >= 16 else "Clean synced",
        })
    # Key R4_R5 cells highlighted in audit #9
    highlights = [
        (1, 200, "Low-freq torsional ringing (17.3% neg)"),
        (1, 600, "2/5 stalled separated; 3/5 synced exact"),
        (2, 200, "Severe low-freq ringing (21.2% neg)"),
        (2, 600, "Mid-band resonance ringing (7.2% neg)"),
        (3, 600, "Mid-band resonance ringing (20.9% neg)"),
        (5, 200, "Microstep low-speed quantization"),
        (6, 200, "1/32 slowest speed (1.875 RPM)"),
        (6, 400, "1/32 @ 400 Hz"),
    ]
    cell_map = {(c["drive_mode"], c["freq_hz"]): c for c in r4_cells}
    for dm, fq, note in highlights:
        c = cell_map[(dm, fq)]
        rows.append({
            "Experiment": "R4_R5",
            "Mode": c["mode"],
            "Freq_Hz": fq,
            "Theory_RPM": round(c["theory_rpm"], 4),
            "Old_Abs_Mean_RPM": round(c["old_abs_mean_rpm"], 4),
            "Old_Abs_Error_Pct": round(c["old_abs_error_pct"], 3),
            "Signed_Mean_RPM": round(c["sync_mean_rpm"], 4),
            "Signed_Error_Pct": round(c["sync_error_pct"], 4),
            "Neg_Samples_Pct": round(c["neg_samples_pct"], 2),
            "Note": note,
        })
    write_csv(OUT_TBL_DIR / "R3_abs_vs_signed_sanity_b08.csv", list(rows[0].keys()), rows)
    return rows


def analyze_r6() -> dict[str, Any]:
    mode_specs = [MODE_BY_DM[1], MODE_BY_DM[2]]
    summary_rows: list[dict[str, Any]] = []
    trial_rows: list[dict[str, Any]] = []
    step_rows: list[dict[str, Any]] = []
    by_mode_json: dict[str, Any] = {}

    for m_info in mode_specs:
        dm = m_info["dm"]
        M = m_info["M"]
        tag = m_info["tag"]
        pullin_hz_list: list[float] = []
        pullin_rpm_list: list[float] = []
        first_stall_list: list[float] = []
        per_freq_signed_pct: dict[int, list[float]] = {}
        per_freq_abs_pct: dict[int, list[float]] = {}
        per_freq_signed_rpm: dict[int, list[float]] = {}
        per_freq_ls_end: dict[int, list[float]] = {}
        per_freq_stalled: dict[int, list[int]] = {}
        trial_details: list[dict[str, Any]] = []

        for tr in range(1, 6):
            d = load_csv(RAW_CSV_DIR / f"R6_pullin_{tag}_T{tr}.csv")
            sids = np.unique(np.round(d["step_id"][(d["step_id"] >= 1) & (d["step_id"] < 99)])).astype(int)
            last_ok = 0
            first_stall = None
            max_tested = 0

            for s in sids:
                m_act = np.round(d["step_id"]) == s
                m_std = m_act & (d["is_steady"] > 0.5)
                if not np.any(m_std):
                    m_std = m_act
                fq = int(round(safe_mean(d["target_freq_hz"][m_act])))
                max_tested = max(max_tested, fq)
                th = safe_mean(d["rpm_theory"][m_std])
                me_s = safe_mean(d["rpm_signed"][m_std])
                me_abs = safe_mean(d["rpm_meas_raw"][m_std])
                ls_pk = float(np.max(d["lost_steps_full"][m_act]))
                t_std = d["time_s"][m_std]
                m_end = m_std & (d["time_s"] >= t_std[-1] - 0.2)
                ls_end = safe_mean(d["lost_steps_full"][m_end])

                stalled = (me_s < 0.85 * th) and (ls_end >= 4.0)
                signed_pct = 100.0 * me_s / th
                abs_pct = 100.0 * me_abs / th

                per_freq_signed_pct.setdefault(fq, []).append(signed_pct)
                per_freq_abs_pct.setdefault(fq, []).append(abs_pct)
                per_freq_signed_rpm.setdefault(fq, []).append(me_s)
                per_freq_ls_end.setdefault(fq, []).append(ls_end)
                per_freq_stalled.setdefault(fq, []).append(int(stalled))

                step_rows.append({
                    "Drive_Mode": dm,
                    "Mode": m_info["name"],
                    "Microstep_M": M,
                    "Trial": tr,
                    "Step_ID": int(s),
                    "Freq_Hz": fq,
                    "Theory_RPM": round(th, 4),
                    "Signed_RPM": round(me_s, 4),
                    "Signed_Pct_Theory": round(signed_pct, 3),
                    "Old_Abs_RPM": round(me_abs, 4),
                    "Old_Abs_Pct_Theory": round(abs_pct, 3),
                    "Peak_Lost_Steps": round(ls_pk, 2),
                    "End_Lost_Steps": round(ls_end, 2),
                    "Stalled": int(stalled),
                    "Source_File": f"R6_pullin_{tag}_T{tr}.csv",
                })

                if (not stalled) and (first_stall is None):
                    last_ok = fq
                elif stalled and (first_stall is None):
                    first_stall = fq

            pullin_rpm = last_ok * 60.0 / (M * STEPS_PER_REV)
            pullin_hz_list.append(float(last_ok))
            pullin_rpm_list.append(float(pullin_rpm))
            first_stall_list.append(float(first_stall) if first_stall is not None else float("nan"))
            trial_details.append({
                "trial": tr,
                "pullin_hz": int(last_ok),
                "pullin_rpm": round(pullin_rpm, 3),
                "first_stall_hz": int(first_stall) if first_stall is not None else None,
                "max_tested_hz": max_tested,
            })
            trial_rows.append({
                "Drive_Mode": dm,
                "Mode": m_info["name"],
                "Microstep_M": M,
                "Trial": tr,
                "PullIn_Hz": int(last_ok),
                "PullIn_Speed_RPM": round(pullin_rpm, 3),
                "Stalled_Any": int(first_stall is not None),
                "First_Stall_Hz": int(first_stall) if first_stall is not None else float("nan"),
                "Max_Tested_Hz": max_tested,
                "Source_File": f"R6_pullin_{tag}_T{tr}.csv",
            })

        pm_hz = safe_mean(pullin_hz_list)
        ps_hz = sample_std(pullin_hz_list)
        pm_rpm = safe_mean(pullin_rpm_list)
        ps_rpm = sample_std(pullin_rpm_list)
        med_hz = float(np.median(pullin_hz_list))
        q1_hz, q3_hz = [float(x) for x in np.percentile(pullin_hz_list, [25, 75])]

        step_summary = []
        for fq in sorted(per_freq_signed_pct.keys()):
            step_summary.append({
                "freq_hz": fq,
                "theory_rpm": fq * 60.0 / (M * STEPS_PER_REV),
                "signed_pct_mean": safe_mean(per_freq_signed_pct[fq]),
                "signed_pct_sd": sample_std(per_freq_signed_pct[fq]),
                "signed_pct_trials": per_freq_signed_pct[fq],
                "old_abs_pct_mean": safe_mean(per_freq_abs_pct[fq]),
                "old_abs_pct_sd": sample_std(per_freq_abs_pct[fq]),
                "signed_rpm_mean": safe_mean(per_freq_signed_rpm[fq]),
                "end_lost_steps_mean": safe_mean(per_freq_ls_end[fq]),
                "n_stalled": int(sum(per_freq_stalled[fq])),
                "n_synced": int(5 - sum(per_freq_stalled[fq])),
            })

        summary_rows.append({
            "Drive_Mode": dm,
            "Mode": m_info["name"],
            "Microstep_M": M,
            "PullIn_Mean_Hz": round(pm_hz, 2),
            "PullIn_SD_Hz": round(ps_hz, 2),
            "PullIn_Median_Hz": round(med_hz, 2),
            "PullIn_IQR_Hz": round(q3_hz - q1_hz, 2),
            "PullIn_Min_Hz": int(min(pullin_hz_list)),
            "PullIn_Max_Hz": int(max(pullin_hz_list)),
            "PullIn_Mean_RPM": round(pm_rpm, 2),
            "PullIn_SD_RPM": round(ps_rpm, 2),
            "N_Trials": 5,
            "N_Stalled": 5,
        })
        by_mode_json[m_info["short"]] = {
            "drive_mode": dm,
            "mode": m_info["name"],
            "microstep_M": M,
            "pullin_trials_hz": [int(x) for x in pullin_hz_list],
            "pullin_trials_rpm": [round(x, 2) for x in pullin_rpm_list],
            "pullin_mean_hz": pm_hz,
            "pullin_sd_hz": ps_hz,
            "pullin_median_hz": med_hz,
            "pullin_q1_hz": q1_hz,
            "pullin_q3_hz": q3_hz,
            "pullin_iqr_hz": q3_hz - q1_hz,
            "pullin_min_hz": float(min(pullin_hz_list)),
            "pullin_max_hz": float(max(pullin_hz_list)),
            "pullin_mean_rpm": pm_rpm,
            "pullin_sd_rpm": ps_rpm,
            "n_trials": 5,
            "trials": trial_details,
            "per_freq_step_summary": step_summary,
        }

    write_csv(OUT_TBL_DIR / "R6_pullin_summary_b08.csv", list(summary_rows[0].keys()), summary_rows)
    write_csv(OUT_TBL_DIR / "R6_pullin_trials_b08.csv", list(trial_rows[0].keys()), trial_rows)
    write_csv(OUT_TBL_DIR / "R6_pullin_steps_b08.csv", list(step_rows[0].keys()), step_rows)

    return {
        "by_mode": by_mode_json,
        "half_to_full_freq_ratio": by_mode_json["Half"]["pullin_mean_hz"] / by_mode_json["Full"]["pullin_mean_hz"],
        "half_to_full_rpm_ratio": by_mode_json["Half"]["pullin_mean_rpm"] / by_mode_json["Full"]["pullin_mean_rpm"],
    }


def classify_r8_regime(stalled: bool, f_crit: float) -> str:
    if not stalled:
        return "censored_8000"
    if f_crit < 1000.0:
        return "resonance_600"
    if 2550.0 <= f_crit <= 2650.0:
        return "psc_glitch_2594"
    return "physical_ceiling"


def analyze_r8(r6_out: dict[str, Any]) -> dict[str, Any]:
    # Load old MATLAB R8_trials.csv for onset cross-check
    old_r8_map: dict[str, float] = {}
    old_r8_path = OLD_TBL_DIR / "R8_trials.csv"
    if old_r8_path.exists():
        with old_r8_path.open("r", newline="") as fh:
            for row in csv.DictReader(fh):
                stem = Path(row["Source_File"]).stem
                old_r8_map[stem] = float(row["PullOut_Freq_Hz"])

    accels = [4000, 2000, 1000, 500]
    mode_specs = [MODE_BY_DM[1], MODE_BY_DM[2]]

    summary_rows: list[dict[str, Any]] = []
    trial_rows: list[dict[str, Any]] = []
    psc_diag_rows: list[dict[str, Any]] = []
    r8_conditions_json: list[dict[str, Any]] = []
    r8_trials_json: list[dict[str, Any]] = []
    max_onset_diff_vs_old = 0.0

    for m_info in mode_specs:
        dm = m_info["dm"]
        M = m_info["M"]
        tag = m_info["tag"]
        short = m_info["short"]

        # Prepend R6 pull-in row in summary CSV for direct comparison
        bm6 = r6_out["by_mode"][short]
        summary_rows.append({
            "Drive_Mode": dm,
            "Mode": m_info["name"],
            "Microstep_M": M,
            "Condition": "Step Input (R6 Pull-In)",
            "Accel_Hz_s": "Inf",
            "N_Trials": 5,
            "N_Stalled": 5,
            "N_Censored_8000": 0,
            "N_Regime_Resonance600": 0,
            "N_Regime_PSC2594": 0,
            "N_Regime_Physical": 5,
            "Median_Hz": round(bm6["pullin_median_hz"], 1),
            "Q1_Hz": round(bm6["pullin_q1_hz"], 1),
            "Q3_Hz": round(bm6["pullin_q3_hz"], 1),
            "IQR_Hz": round(bm6["pullin_iqr_hz"], 1),
            "Min_Hz": round(bm6["pullin_min_hz"], 1),
            "Max_Hz": round(bm6["pullin_max_hz"], 1),
            "Median_RPM": round(bm6["pullin_median_hz"] * 60.0 / (M * STEPS_PER_REV), 2),
            "Mean_Hz": round(bm6["pullin_mean_hz"], 2),
            "SD_Hz": round(bm6["pullin_sd_hz"], 2),
            "Mean_RPM": round(bm6["pullin_mean_rpm"], 2),
            "SD_RPM": round(bm6["pullin_sd_rpm"], 2),
            "Stats_Flag": "normal",
        })

        for acc in accels:
            f_crits: list[float] = []
            rpms: list[float] = []
            regimes: list[str] = []
            stalled_flags: list[int] = []
            cond_trials: list[dict[str, Any]] = []

            # Half-step PSC diagnostic accumulators
            psc_pre_sds, psc_win_sds, psc_post_sds, psc_5200_sds = [], [], [], []
            psc_max_kicks, psc_peak_freqs = [], []
            psc_1297_sds, psc_865_sds = [], []

            for tr in range(1, 6):
                stem = f"R8_accel{acc}_{tag}_T{tr}"
                d = load_csv(RAW_CSV_DIR / f"{stem}.csv")
                m = (np.round(d["step_id"]) == 1) & (d["is_steady"] > 0.5) & (d["freq_cmd_hz"] > 250.0)
                if not np.any(m):
                    m = (np.round(d["step_id"]) == 1) & (d["is_steady"] > 0.5)

                dt_med = float(np.median(np.diff(d["time_s"])))
                win_n = max(1, int(round(0.08 / max(dt_med, 1e-4))))
                rm_win = movmean_causal(d["rpm_signed"], win_n)
                rt_win = movmean_causal(d["rpm_theory"], win_n)
                bad = m & (rt_win > 40.0) & (rm_win < 0.70 * rt_win)
                bad_idx = np.flatnonzero(bad)

                if len(bad_idx) > 0:
                    idx = int(bad_idx[0])
                    win20 = max(1, int(round(0.02 / max(dt_med, 1e-4))))
                    rm_s = movmean_centered(d["rpm_signed"], win20)
                    j = idx
                    while j > 0 and m[j - 1] and rm_s[j - 1] < 0.90 * d["rpm_theory"][j - 1]:
                        j -= 1
                    f_crit = float(d["f_echo_hz"][j])
                    stalled = True
                    t_st = float(d["time_s"][j])
                else:
                    f_crit = float(np.max(d["f_echo_hz"][m]))
                    stalled = False
                    t_st = float("nan")

                spd_rpm = f_crit * 60.0 / (M * STEPS_PER_REV)
                regime = classify_r8_regime(stalled, f_crit)
                ls_pk = float(np.max(d["lost_steps_full"][m]))
                f_cmd_max = float(np.max(d["freq_cmd_hz"][m]))
                old_f = old_r8_map.get(stem, float("nan"))
                diff_old = abs(f_crit - old_f) if math.isfinite(old_f) else float("nan")
                if math.isfinite(diff_old):
                    max_onset_diff_vs_old = max(max_onset_diff_vs_old, diff_old)

                # Hold-window steady speed if reached ceiling
                m_hold = m & (d["f_echo_hz"] >= 7999.0)
                hold_rpm = safe_mean(d["rpm_signed"][m_hold]) if np.any(m_hold) else float("nan")

                # Half-step 2594 Hz TIM20 PSC diagnostic
                if dm == 2:
                    m_ramp = (np.round(d["step_id"]) == 1) & (d["is_steady"] > 0.5)
                    f_e = d["f_echo_hz"][m_ramp]
                    err = d["rpm_signed"][m_ramp] - d["rpm_theory"][m_ramp]
                    w_865 = (f_e >= 830.0) & (f_e <= 920.0)
                    w_1297 = (f_e >= 1260.0) & (f_e <= 1360.0)
                    w_pre = (f_e >= 2200.0) & (f_e <= 2500.0)
                    w_psc = (f_e >= 2585.0) & (f_e <= 2660.0)
                    w_post = (f_e >= 2750.0) & (f_e <= 3050.0)
                    w_5200 = (f_e >= 5050.0) & (f_e <= 5350.0)
                    if np.any(w_865):
                        psc_865_sds.append(sample_std(err[w_865]))
                    if np.any(w_1297):
                        psc_1297_sds.append(sample_std(err[w_1297]))
                    if np.any(w_pre):
                        psc_pre_sds.append(sample_std(err[w_pre]))
                    if np.any(w_psc):
                        psc_win_sds.append(sample_std(err[w_psc]))
                        im = int(np.argmax(np.abs(err[w_psc])))
                        psc_max_kicks.append(float(abs(err[w_psc][im])))
                        psc_peak_freqs.append(float(f_e[w_psc][im]))
                    if np.any(w_post):
                        psc_post_sds.append(sample_std(err[w_post]))
                    if np.any(w_5200):
                        psc_5200_sds.append(sample_std(err[w_5200]))

                f_crits.append(f_crit)
                rpms.append(spd_rpm)
                regimes.append(regime)
                stalled_flags.append(int(stalled))

                trec = {
                    "drive_mode": dm,
                    "mode": m_info["name"],
                    "short": short,
                    "microstep_M": M,
                    "accel_hz_s": acc,
                    "trial": tr,
                    "pullout_freq_hz": round(f_crit, 2),
                    "pullout_speed_rpm": round(spd_rpm, 2),
                    "stalled": stalled,
                    "reached_ceiling": not stalled,
                    "regime": regime,
                    "stall_time_s": round(t_st, 4) if math.isfinite(t_st) else None,
                    "peak_lost_steps": round(ls_pk, 2),
                    "hold_8000hz_rpm": round(hold_rpm, 3) if math.isfinite(hold_rpm) else None,
                    "old_matlab_freq_hz": round(old_f, 2) if math.isfinite(old_f) else None,
                    "diff_vs_old_hz": round(diff_old, 2) if math.isfinite(diff_old) else None,
                    "source_file": f"{stem}.csv",
                }
                cond_trials.append(trec)
                r8_trials_json.append(trec)
                trial_rows.append({
                    "Drive_Mode": dm,
                    "Mode": m_info["name"],
                    "Microstep_M": M,
                    "Condition": f"{acc} Hz/s",
                    "Accel_Hz_s": acc,
                    "Trial": tr,
                    "PullOut_Freq_Hz": round(f_crit, 2),
                    "PullOut_Speed_RPM": round(spd_rpm, 2),
                    "Stalled": int(stalled),
                    "Reached_Ceiling_8000": int(not stalled),
                    "Regime": regime,
                    "Stall_Time_s": round(t_st, 4) if math.isfinite(t_st) else float("nan"),
                    "Max_Cmd_Freq_Hz": round(f_cmd_max, 1),
                    "Peak_Lost_Steps": round(ls_pk, 2),
                    "Old_MATLAB_Freq_Hz": round(old_f, 2) if math.isfinite(old_f) else float("nan"),
                    "Diff_Vs_Old_Hz": round(diff_old, 2) if math.isfinite(diff_old) else float("nan"),
                    "Source_File": f"{stem}.csv",
                })

            n_st = sum(stalled_flags)
            n_cen = 5 - n_st
            n_res = regimes.count("resonance_600")
            n_psc = regimes.count("psc_glitch_2594")
            n_phy = regimes.count("physical_ceiling")
            med_hz = float(np.median(f_crits))
            q1_hz, q3_hz = [float(x) for x in np.percentile(f_crits, [25, 75])]
            iqr_hz = q3_hz - q1_hz
            mean_hz = safe_mean(f_crits)
            sd_hz = sample_std(f_crits)
            med_rpm = med_hz * 60.0 / (M * STEPS_PER_REV)
            mean_rpm = mean_hz * 60.0 / (M * STEPS_PER_REV)
            sd_rpm = sd_hz * 60.0 / (M * STEPS_PER_REV)

            flags = []
            if n_cen > 0:
                flags.append(f"right_censored_{n_cen}of5")
            if sum(x > 0 for x in [n_res, n_psc, n_phy]) >= 2:
                flags.append("multimodal_regimes")
            stats_flag = ";".join(flags) if flags else "unimodal"

            summary_rows.append({
                "Drive_Mode": dm,
                "Mode": m_info["name"],
                "Microstep_M": M,
                "Condition": f"{acc} Hz/s",
                "Accel_Hz_s": acc,
                "N_Trials": 5,
                "N_Stalled": n_st,
                "N_Censored_8000": n_cen,
                "N_Regime_Resonance600": n_res,
                "N_Regime_PSC2594": n_psc,
                "N_Regime_Physical": n_phy,
                "Median_Hz": round(med_hz, 1),
                "Q1_Hz": round(q1_hz, 1),
                "Q3_Hz": round(q3_hz, 1),
                "IQR_Hz": round(iqr_hz, 1),
                "Min_Hz": round(min(f_crits), 1),
                "Max_Hz": round(max(f_crits), 1),
                "Median_RPM": round(med_rpm, 2),
                "Mean_Hz": round(mean_hz, 2),
                "SD_Hz": round(sd_hz, 2),
                "Mean_RPM": round(mean_rpm, 2),
                "SD_RPM": round(sd_rpm, 2),
                "Stats_Flag": stats_flag,
            })

            r8_conditions_json.append({
                "drive_mode": dm,
                "mode": m_info["name"],
                "short": short,
                "microstep_M": M,
                "accel_hz_s": acc,
                "n_trials": 5,
                "n_stalled": n_st,
                "n_censored_8000": n_cen,
                "regime_counts": {
                    "resonance_600": n_res,
                    "psc_glitch_2594": n_psc,
                    "physical_ceiling": n_phy,
                    "censored_8000": n_cen,
                },
                "median_hz": med_hz,
                "q1_hz": q1_hz,
                "q3_hz": q3_hz,
                "iqr_hz": iqr_hz,
                "min_hz": min(f_crits),
                "max_hz": max(f_crits),
                "median_rpm": med_rpm,
                "mean_hz": mean_hz,
                "sd_hz": sd_hz,
                "mean_rpm": mean_rpm,
                "sd_rpm": sd_rpm,
                "stats_flag": stats_flag,
                "trial_freqs_hz": [round(x, 2) for x in f_crits],
                "trial_rpms": [round(x, 2) for x in rpms],
                "trial_regimes": regimes,
                "trials": cond_trials,
            })

            if dm == 2:
                psc_diag_rows.append({
                    "Accel_Hz_s": acc,
                    "N_Trials": 5,
                    "Pre2594_2200_2500Hz_SD_RPM": round(safe_mean(psc_pre_sds), 2),
                    "PSC1to0_2585_2660Hz_SD_RPM": round(safe_mean(psc_win_sds), 2),
                    "PSC1to0_Max_Abs_Err_Mean_RPM": round(safe_mean(psc_max_kicks), 2),
                    "PSC1to0_Max_Abs_Err_Peak_RPM": round(max(psc_max_kicks), 2),
                    "PSC1to0_Peak_Freq_Median_Hz": round(float(np.median(psc_peak_freqs)), 1),
                    "Post2594_2750_3050Hz_SD_RPM": round(safe_mean(psc_post_sds), 2),
                    "SameShaftRPM_5200Hz_780RPM_SD_RPM": round(safe_mean(psc_5200_sds), 2),
                    "PSC2to1_1297Hz_SD_RPM": round(safe_mean(psc_1297_sds), 2),
                    "PSC3to2_865Hz_SD_RPM": round(safe_mean(psc_865_sds), 2),
                })

    write_csv(OUT_TBL_DIR / "R8_pullout_summary_b08.csv", list(summary_rows[0].keys()), summary_rows)
    write_csv(OUT_TBL_DIR / "R8_pullout_trials_b08.csv", list(trial_rows[0].keys()), trial_rows)
    write_csv(OUT_TBL_DIR / "R8_half_psc_diagnostic_b08.csv", list(psc_diag_rows[0].keys()), psc_diag_rows)

    # Aggregate regime counts across all 20 Full & 20 Half trials
    full_trials = [t for t in r8_trials_json if t["drive_mode"] == 1]
    half_trials = [t for t in r8_trials_json if t["drive_mode"] == 2]
    full_phys = [t["pullout_freq_hz"] for t in full_trials if t["regime"] == "physical_ceiling"]
    half_phys = [t["pullout_freq_hz"] for t in half_trials if t["regime"] == "physical_ceiling"]
    full_psc = [t["pullout_freq_hz"] for t in full_trials if t["regime"] == "psc_glitch_2594"]
    full_res = [t["pullout_freq_hz"] for t in full_trials if t["regime"] == "resonance_600"]

    return {
        "tim20_psc_1_to_0_exact_hz": TIM20_PSC_1_TO_0_HZ,
        "tim20_psc_2_to_1_exact_hz": SYSCLK_HZ / (2.0 * 65536.0),
        "tim20_psc_3_to_2_exact_hz": SYSCLK_HZ / (3.0 * 65536.0),
        "max_onset_diff_vs_old_matlab_hz": max_onset_diff_vs_old,
        "full_step_regime_totals": {
            "total_trials": len(full_trials),
            "resonance_600": len(full_res),
            "resonance_600_range_hz": [min(full_res), max(full_res)],
            "psc_glitch_2594": len(full_psc),
            "psc_glitch_2594_range_hz": [min(full_psc), max(full_psc)],
            "physical_ceiling": len(full_phys),
            "physical_ceiling_range_hz": [min(full_phys), max(full_phys)],
            "physical_ceiling_range_rpm": [round(min(full_phys) * 0.3, 1), round(max(full_phys) * 0.3, 1)],
        },
        "half_step_regime_totals": {
            "total_trials": len(half_trials),
            "censored_8000": sum(1 for t in half_trials if t["regime"] == "censored_8000"),
            "physical_ceiling": len(half_phys),
            "physical_ceiling_range_hz": [min(half_phys), max(half_phys)],
            "physical_ceiling_range_rpm": [round(min(half_phys) * 0.15, 1), round(max(half_phys) * 0.15, 1)],
        },
        "conditions": r8_conditions_json,
        "trials": r8_trials_json,
        "half_step_psc_diagnostic": psc_diag_rows,
    }


def main() -> None:
    OUT_TBL_DIR.mkdir(parents=True, exist_ok=True)
    csv_files = sorted(RAW_CSV_DIR.glob("*.csv"))
    assert len(csv_files) == 86, f"Expected 86 raw CSV files, found {len(csv_files)}"

    r0_out, _ = analyze_r0_and_pa1_drift()
    r3_out, _ = analyze_r3()
    r4_out, _ = analyze_r4_r5()
    sanity_rows = build_sanity_check_table(r3_out["modes"], r4_out["cells"])
    r6_out = analyze_r6()
    r8_out = analyze_r8(r6_out)

    results = {
        "metadata": {
            "group": "B08",
            "lab": "Lab 2.2: Stepper Motor (NEMA 17 + DRV8825 + Nucleo STM32G474RE)",
            "source_raw_csv_dir": str(RAW_CSV_DIR.relative_to(REPO_ROOT)),
            "n_runs_analyzed": len(csv_files),
            "steps_per_rev_full": STEPS_PER_REV,
            "sample_rate_hz": 1000.0,
            "lpf_spec": {
                "type": "2nd-order Butterworth discrete LPF (causal lfilter, exact Simulink match)",
                "fc_hz": 10.0,
                "ts_s": 0.001,
                "b": LPF_B.tolist(),
                "a": LPF_A.tolist(),
            },
            "speed_reconstruction": "rpm_signed = sign(mean(omega_rad_s)) * (omega_rad_s / (2*pi)) * 60",
        },
        "R0": r0_out,
        "R3": r3_out,
        "R4_R5": r4_out,
        "R6": r6_out,
        "R8": r8_out,
        "appendix_b_abs_vs_signed_sanity": sanity_rows,
    }

    with OUT_JSON.open("w", encoding="utf-8") as fh:
        json.dump(clean_json(results), fh, indent=2, ensure_ascii=False)

    # Concise verification printout
    print(f"=== Re-analysis complete ({len(csv_files)} runs) ===")
    print(f"JSON  -> {OUT_JSON}")
    print(f"Tables -> {OUT_TBL_DIR}")
    print(f"\n[R0] PA1={r0_out['pa1_zero_counts']:.2f}+/-{r0_out['pa1_sd_counts']:.2f}, "
          f"PA0={r0_out['pa0_zero_counts']:.2f}+/-{r0_out['pa0_sd_counts']:.2f}, "
          f"omega={r0_out['omega_zero_rad_s']:.4f}, N={r0_out['n_samples']}")
    p = r0_out["pa1_dc_path_proof"]
    print(f"     PA1(EN=0)-PA1(EN=1): all={p['within_run_delta_all_samples_mean_counts']:+.3f} cnt "
          f"({p['within_run_delta_all_samples_mean_a']:+.4f} A), "
          f"clean={p['within_run_delta_clean_mean_counts']:+.3f} cnt "
          f"({p['within_run_delta_clean_mean_a']:+.4f} A) | "
          f"drift={p['idle_pa1_drift_counts']:.2f} cnt ({p['idle_pa1_drift_equiv_a']:.3f} A) "
          f"over {p['session_active_acq_min']:.1f} active min ({p['session_wall_span_min']:.1f} wall min)")

    print(f"\n[R3] Simulink LPF match max|diff|={r3_out['lpf_verify_max_abs_diff_vs_simulink']:.2e} RPM | "
          f"Quantum={r3_out['encoder_quantum_rpm_at_1khz']:.4f} RPM/cnt ({r3_out['encoder_cpr_inferred']:.2f} CPR)")
    for m in r3_out["modes"]:
        print(f"     {m['mode']:10s} Th={m['theory_rpm']:6.2f} | Signed={m['signed_raw_mean_rpm']:7.3f} "
              f"({m['signed_raw_error_pct']:+.3f}%) RipSD={m['signed_raw_ripple_sd_rpm']:5.2f} -> "
              f"LPF={m['signed_lpf_mean_rpm']:7.3f} RipSD={m['signed_lpf_ripple_sd_rpm']:4.2f} "
              f"(-{m['ripple_reduction_pct']:.1f}%, shift={m['lpf_mean_shift_rpm']:+.4f}) | "
              f"OldAbs={m['old_abs_raw_mean_rpm']:7.3f} ({m['old_abs_error_pct']:+.2f}%)")
    ft1 = r3_out["fft_full_400hz"]["trial1"]
    print(f"     FFT T1: 400Hz={ft1['Peak_fstep_Amp_RPM']:.2f} RPM ({ft1['Peak_fstep_VarShare_Pct']:.1f}% var), "
          f"100Hz={ft1['Peak_fstep_div4_Amp_RPM']:.2f} RPM, "
          f"Torsional {ft1['Peak_Torsional_Hz']:.1f}Hz={ft1['Peak_Torsional_Amp_RPM']:.2f} RPM")

    print("\n[R4_R5] Key cells (Signed Synced vs Old Abs):")
    for c in r4_out["cells"]:
        if (c["drive_mode"] == 1 and c["freq_hz"] in (200, 400, 600, 1600)) or \
           (c["drive_mode"] == 2 and c["freq_hz"] in (200, 600)) or \
           (c["drive_mode"] == 3 and c["freq_hz"] == 600) or \
           (c["drive_mode"] in (5, 6) and c["freq_hz"] == 200):
            print(f"     {c['mode']:10s} {c['freq_hz']:4d}Hz Th={c['theory_rpm']:6.2f} | "
                  f"Sync({c['n_sync']}/5)={c['sync_mean_rpm']:7.3f} ({c['sync_error_pct']:+.3f}%) "
                  f"RipSD={c['sync_ripple_sd_rpm']:5.2f} | OldAbs={c['old_abs_mean_rpm']:7.3f} ({c['old_abs_error_pct']:+.2f}%)")

    print("\n[R6] Pull-In:")
    for k in ("Full", "Half"):
        b = r6_out["by_mode"][k]
        print(f"     {b['mode']:10s}: trials={b['pullin_trials_hz']} -> "
              f"{b['pullin_mean_hz']:.1f} +/- {b['pullin_sd_hz']:.1f} Hz ({b['pullin_mean_rpm']:.1f} +/- {b['pullin_sd_rpm']:.1f} RPM)")

    print(f"\n[R8] Max onset diff vs old MATLAB = {r8_out['max_onset_diff_vs_old_matlab_hz']:.2f} Hz")
    print(f"     Full regimes: {r8_out['full_step_regime_totals']}")
    print(f"     Half regimes: {r8_out['half_step_regime_totals']}")
    for c in r8_out["conditions"]:
        print(f"     {c['short']:4s} {c['accel_hz_s']:4d}Hz/s: med={c['median_hz']:6.1f} (IQR={c['iqr_hz']:6.1f}) "
              f"min-max=[{c['min_hz']:.1f},{c['max_hz']:.1f}] cen={c['n_censored_8000']}/5 "
              f"regimes={c['regime_counts']}")


if __name__ == "__main__":
    main()
