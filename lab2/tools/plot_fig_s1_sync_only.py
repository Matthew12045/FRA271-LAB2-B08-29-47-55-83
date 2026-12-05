#!/usr/bin/env python3
"""Report figure "รูปที่ 20" (Lab 2.2, Experiment 1) without the Full-step stalled runs.

Writes stepper_data/report_b08/figures/Fig_S1_R4R5_FreqVsSpeed_sync_only.png: the same drawing as
Fig_S1_R4R5_FreqVsSpeed.png (unit written "rpm" as in the report), minus the red open markers.
Made 5 Dec 2026, when Loss Step was taken out of Experiment 1 of the report.
"""
import json
import plot_stepper_b08_figures as P

P.configure_rc()
R = json.loads(P.JSON_PATH.read_text(encoding="utf-8"))
_save = P.save_exact


def _save_lowercase_unit(fig, filename):
    for ax in fig.axes:
        ax.set_ylabel(ax.get_ylabel().replace("(RPM)", "(rpm)"))
    return _save(fig, filename)


P.save_exact = _save_lowercase_unit
print(P.make_fig_s1(R, show_stalled=False, filename="Fig_S1_R4R5_FreqVsSpeed_sync_only.png"))
