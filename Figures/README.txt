Figures of Lab 2.1 (DC motor), by recording round

lab21_report/       The figures in the report Lab2_1_DC_Motor_Report_B16 and lab21_results.json
                    (every number in the report text). Round 2 recordings plus the 18 Nov stall set.
                    Plots made by Scripts/lab21_report_data.m; the diagrams (D1-D3) were drawn separately.

round1/             Recordings of 17-20 Nov (Data/Round1)
  noload_stall/         no-load sweeps and stall set, first report figures (report_figures.m)
  current_calibration/  current sensor calibration of 19 Nov (adc_calibration.m, adc_validation.m)
  per_duty/             characteristic curves per duty, round 1 no load (duty_characteristic_figures.m)
  bipolar/              bipolar duty sweep of 20 Nov (bipolar_sweep_figures.m)
  lap_sm/               sign-magnitude against locked anti-phase, 20 Nov (analyze_lap_sm.m)
  lap_sm_compare/       the same recordings, summary figures (analyze_lap_vs_sm.m, plot_deadband_comparison.m)
  fft_lowpass/          speed FFT and low-pass filter tests on the 17 Nov sweeps
                        (fft_speed_analysis.m, lowpass_compare.m, lowpass_filter_test.m)

round2/             Recordings of 21-22 Nov (Data/Round2)
  noload_bipolar/       reverse no-load steps, bipolar SM and LAP sweeps (round2_figures.m;
                        round2_tables.mat is its cache of the step tables of both rounds)
  current_calibration/  current sensor calibration of 21 Nov (adc_calibration_round2.m)
  per_duty/             characteristic curves per duty, round 2 no load with the 18 Nov stall set

mixed/              Figures that use both rounds
  round_comparison/     round 1 against round 2 (cmp_*, round_comparison_*.csv; round2_figures.m)
  requirements/         the full requirement figure set of 21-23 Nov, both rounds pooled
                        (requirement_figures.m with its default folder); superseded by lab21_report
