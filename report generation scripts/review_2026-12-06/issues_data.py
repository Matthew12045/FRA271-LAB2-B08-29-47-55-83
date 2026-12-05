"""Issues from the criteria review of B08_lab2_report (6 Dec 2026), after the four typo fixes.

status: ok    = checked against the PDF by the main session
        judge = the examiner-style reviewer's judgement (nothing to look up)
        claim = the reviewer's claim, not checked
needs:  edit   = wording or citation change only
        info   = needs a fact or source from the group
        figure = needs a new or changed figure, or new data
        call   = a choice for the group
        none   = already admitted in the report, nothing suggested
crops:  ('text', page, [anchors], {opts}) | ('figure', page, label) | ('table', page, label, up)
        ('section', page, start, end) | ('page', page) | ('band', page, y0, y1)
"""

MARKS = {
    '2.1': ('Lab 2.1 DC Motor', 20.0, 17.8, [
        (1, 'DC motor working principle', 1.0, 0.9, 'Met'),
        (2, 'Equations behind the characteristic curve', 1.0, 1.0, 'Met'),
        (3, 'Measuring and computing Kt', 1.0, 0.85, 'Met'),
        (4, 'Characteristic graph from the board motor', 1.5, 1.35, 'Met'),
        (5, 'Max-efficiency operating values at 12 V', 0.5, 0.45, 'Met'),
        (6, 'Speed–torque relation at different PWM voltages', 0.5, 0.45, 'Met'),
        (7, 'Measuring and computing stall torque', 1.0, 0.8, 'Partly'),
        (8, 'PWM and duty-cycle principle', 0.5, 0.4, 'Partly'),
        (9, 'PWM frequency, duty, speed', 1.0, 0.95, 'Met'),
        (10, 'PWM frequency, duty, current', 1.0, 0.9, 'Met'),
        (11, 'PWM frequency, duty, efficiency', 1.0, 0.7, 'Partly'),
        (12, 'Signal conditioning for current', 1.0, 0.95, 'Met'),
        (13, 'H-bridge principle', 0.5, 0.5, 'Met'),
        (14, 'Explain and compare SM vs LAP', 1.0, 1.0, 'Met'),
        (15, 'SM vs LAP pros and cons from the experiment', 1.0, 0.9, 'Met'),
        (16, 'FFT of speed at several PWM frequencies', 1.0, 0.9, 'Met'),
        (17, 'Design and build a low-pass filter', 1.0, 0.85, 'Met'),
        (18, 'Filtering effect and Bode plot', 1.0, 0.9, 'Met'),
        (19, 'Repeats and plausibility', 0.5, 0.45, 'Met'),
        (20, 'Objectives, hypotheses, variables, related work', 1.0, 0.85, 'Met'),
        (21, 'Results, conclusion, discussion', 1.0, 0.85, 'Met'),
        (22, 'Suggestions and references', 0.5, 0.4, 'Partly'),
        (23, 'Program or control circuit per mode', 0.5, 0.45, 'Met (appendix only)'),
    ]),
    '2.2': ('Lab 2.2 Stepper Motor', 12.5, 11.3, [
        (1, 'Principle and types of stepper', 1.0, 0.95, 'Met'),
        (2, 'Drive principle per mode', 1.0, 1.0, 'Met'),
        (3, 'Real operation per mode and difference in motion', 1.0, 0.85, 'Met'),
        (4, 'Step frequency vs speed per mode', 1.0, 0.9, 'Met'),
        (5, 'Why speed follows frequency', 1.0, 0.95, 'Met'),
        (6, 'Loss Step principle and conditions', 1.5, 1.4, 'Met'),
        (7, 'Pros and cons of each drive mode for real use', 1.0, 0.85, 'Met'),
        (8, 'Acceleration and Loss Step results', 1.0, 0.85, 'Met'),
        (9, 'Repeats and plausibility', 0.5, 0.5, 'Met'),
        (10, 'Objectives, hypotheses, variables, related work', 1.0, 0.85, 'Met'),
        (11, 'Procedure', 0.5, 0.45, 'Met'),
        (12, 'Results, conclusion, discussion', 1.0, 0.9, 'Met'),
        (13, 'Suggestions and references', 0.5, 0.4, 'Partly'),
        (14, 'Program or control circuit per mode', 0.5, 0.45, 'Met (appendix only)'),
    ]),
    '2.3': ('Lab 2.3 BLDC Motor', 12.5, 11.0, [
        (1, 'Three-phase drive signal principle', 1.0, 0.9, 'Met'),
        (2, 'Hall sensor vs back-EMF sensing', 0.5, 0.5, 'Met'),
        (3, '6-Step and FOC principle', 1.0, 0.8, 'Partly'),
        (4, '6-Step vs FOC pros and cons', 1.0, 0.8, 'Partly'),
        (5, 'Real 6-Step operation with back-EMF sensing', 0.5, 0.5, 'Met'),
        (6, 'Analyse the trapezoidal BEMF', 1.0, 0.8, 'Partly'),
        (7, 'Phase shift between phases', 1.0, 0.95, 'Met'),
        (8, 'Phase order vs direction', 0.5, 0.5, 'Met'),
        (9, 'Speed from BEMF frequency', 0.5, 0.5, 'Met'),
        (10, 'Frequency–speed relation', 0.5, 0.5, 'Met'),
        (11, 'Causes of non-ideal results', 1.0, 0.85, 'Met'),
        (12, 'Repeats and plausibility', 0.5, 0.45, 'Met'),
        (13, 'Objectives, hypotheses, variables, related work', 1.0, 0.85, 'Met'),
        (14, 'Procedure', 0.5, 0.4, 'Partly'),
        (15, 'Results, conclusion, discussion', 1.0, 0.9, 'Met'),
        (16, 'Suggestions and references', 0.5, 0.4, 'Partly'),
        (17, 'Program or control circuit per mode', 0.5, 0.4, 'Partly (appendix only)'),
    ]),
}

GROUPS = [
    ('T', 'Tidiness and format', 'These count toward the report multiplier (Format 0.7 + tidiness 0.3), which scales every lab mark. '
                                 'The reviewer put the multiplier at about 0.90–0.95.'),
    ('A', 'Lab 2.1 DC Motor', 'Estimate 17.8 / 20.0. Partly met: #7, #8, #11, #22.'),
    ('B', 'Lab 2.2 Stepper Motor', 'Estimate 11.3 / 12.5. Partly met: #13.'),
    ('C', 'Lab 2.3 BLDC Motor', 'Estimate 11.0 / 12.5. Partly met: #3, #4, #6, #14, #16, #17. '
                                'This lab has almost no free space, so fixes here must replace text, not add it.'),
]

I = []


def add(id, where, crit, title, what, fix, status, needs, crops=(), note=''):
    I.append(dict(id=id, where=where, crit=crit, title=title, what=what, fix=fix, status=status, needs=needs,
                  crops=list(crops), note=note))


# ------------------------------------------------------------------ tidiness and format
add('T1', 'p. 15', 'Tidiness', 'Dead Band expression is missing its division sign',
    'The expression reads R·i_NL·V_dd = 11.2%. It should be R·i_NL / V_dd (a voltage ratio).',
    'Put the division back in the equation object.',
    'ok', 'edit', [('text', 15, ['11.2%'], dict(up=24, down=22))])

add('T2', 'pp. 12–14', 'Tidiness · Lab 2.1 #9, #10', 'รูปที่ 8 and รูปที่ 9 are never cited in the text',
    'Both figures carry the Experiment 3 results, but the paragraphs that describe them never name them. '
    '"รูปที่ 8" and "รูปที่ 9" appear only in their own captions.',
    'Add "(รูปที่ 8)" to the speed sentences on p. 12 and "(รูปที่ 9)" to the current sentences on pp. 13–14.',
    'ok', 'edit', [('text', 12, ['104.0-106.2'], dict(up=44, down=20)), ('text', 13, ['0.53 A'], dict(up=20, down=40))])

add('T3', 'pp. 29–30', 'Tidiness · Lab 2.2 #7', 'ตารางที่ 7 (pros and cons of each mode) is never cited or discussed',
    'The table answers criterion 7 by itself. No sentence in the body refers to it.',
    'Add one sentence to the Experiment 1 discussion on p. 30 that cites ตารางที่ 7.',
    'ok', 'edit', [('table', 29, 'ตารางที่ 7', 120)])

add('T4', 'p. 14', 'Tidiness · Lab 2.1 #19', 'The pointer for the repeat SD goes to the wrong place',
    'The sentence gives a mean SD of 0.82 rad/s and 0.032 A and points to ตารางที่ ก.4. That table has an SD column for speed only, '
    'and neither number is in it. The SD of speed and current across the five repeats is shown in รูปที่ ก.10.',
    'Point to รูปที่ ก.10 (or to both).',
    'ok', 'edit', [('text', 14, ['0.82 rad/s'], dict(up=22, down=10)), ('figure', 57, 'รูปที่ ก.10')],
    note='รูปที่ ก.10 prints exactly these two numbers as its set means (0.82 rad/s and 0.032 A), so it is the right pointer. '
         'ตารางที่ ก.4 does hold SD values for speed, so the present pointer is weak rather than wrong.')

add('T5', 'pp. 12, 15, 42–46', 'Tidiness', 'Units typed inside equation objects come out italic and without a space',
    'Examples: "105rad/s" (p. 12), "2.67 rad/s" and "1.25A" (p. 15), "0V" and "12.4V" (pp. 42–44), "4.772ms" and "1,796 rpm" (p. 44), '
    '"0.12V" (p. 45), "V/div" (p. 46). Elsewhere in the report units are upright with a space.',
    'Keep the number in the equation and type the unit as normal text, as was done for 2.9 mH and 1.3 ms in ภาคผนวก ก.2.',
    'ok', 'edit', [('text', 15, ['2.67'], dict(up=8, down=8)), ('text', 44, ['1,796'], dict(up=8, down=8))],
    note='I looked at the p. 15 and p. 44 examples. The other pages are the reviewer\'s list.')

add('T6', 'pp. 26–38', 'Tidiness', 'Lab 2.2 uses two styles of equation reference',
    '"สมการ (16)", "สมการ (18)", "สมการ (19)" and "สมการ (21)" appear 6 times, and "สมการที่ 17 / 19 / 20" 7 times. '
    'Lab 2.1 and Lab 2.3 use "สมการที่ n" throughout.',
    'Change the six "สมการ (n)" to "สมการที่ n".',
    'ok', 'edit', [('text', 26, ['สมการ (16)'], dict(up=10, down=44))])

add('T7', 'pp. 34, 39', 'Tidiness', 'Large blank blocks in Lab 2.2',
    'The lower 8 cm of p. 34 is empty under รูปที่ 22, because ตารางที่ 8 starts the next page. '
    'p. 39 holds only the reference list (18 cm empty). That one is the end of the lab, so it cannot be avoided without moving text.',
    'Move the paragraph that follows ตารางที่ 8 up onto p. 34.',
    'ok', 'edit', [('page', 34), ('page', 39)],
    note='Lab 2.2 page breaks sit on knife edges. Any move here needs a new Word export and a page recount.')

add('T8', 'p. 9', 'Tidiness · Lab 2.1 #4', 'รูปที่ 6 has two English titles',
    '"DC Motor Performance Characteristics, 12 V" above the plot and "DC Motor Performance" inside it.',
    'Remove one of them, or leave it.',
    'ok', 'call', [('figure', 9, 'รูปที่ 6')],
    note='This figure keeps the exact look of the Lecture 11 slide-20 chart, which you asked for. The reviewer did not know that.')

add('T9', 'pp. 24, 39, 46', 'Lab 2.1 #22 · Lab 2.2 #13 · Lab 2.3 #16', 'Reference lists: no numbers, no access dates, short links',
    'All three lists are unnumbered and give no access date. Lab 2.2 has two tinyurl.com short links (p. 39). '
    'Lab 2.3 lists AN1946 and UM1996 with no URL or year (p. 46). Lab 2.1 cites the MDD10A manual for the MDD20A driver '
    '(marked "ไดรเวอร์ตระกูลเดียวกัน").',
    'Number each list, add access dates, replace the short links with the full addresses, add a URL for AN1946 and UM1996. '
    'The reviewer also suggests one textbook or paper per lab; pp. 24 and 39 have room, p. 46 does not.',
    'ok', 'info', [('text', 24, ['MDD10A'], dict(up=150, down=40)), ('text', 39, ['tinyurl'], dict(up=40, down=120)),
                   ('text', 46, ['AN1946'], dict(up=110, down=16))],
    note='All of this is visible in the three lists below.')

add('T10', 'pp. 1–46', 'Format', 'The body has no slack against the 45-page limit, and the last body page prints "46"',
    'The body is pp. 2–46, exactly 45 pages. The cover is numbered 1, so a marker who checks the limit by the printed number has to notice the cover.',
    'Nothing has to change. It only means every fix must keep the line count of its page.',
    'ok', 'none')

# ------------------------------------------------------------------ Lab 2.1
add('A1', 'p. 7', 'Lab 2.1 #7 (1.0, est. 0.8)', 'Stall torque is measured with a Digital Scale; the manual\'s setup is a Load Cell',
    'The manual lists the Load Cell YZC-131A with an INA125 amplifier on PA0 for torque. The report reads a Digital Scale by eye, '
    'and the words "Load Cell" do not appear anywhere in the 86 pages, so the change is not explained.',
    'Add one sentence to the Experiment 2 procedure saying why the Digital Scale was used. p. 7 has 4.8 cm free.',
    'ok', 'info', [('text', 7, ['Digital Scale'], dict(up=14, down=14, pick={'Digital Scale': [0, 1]}))],
    note='I do not know the reason, so I cannot write this sentence for you.')

add('A2', 'pp. 14–15', 'Lab 2.1 #11 (1.0, est. 0.7)', 'Efficiency against PWM frequency is a model value, and two frequency ranges are given',
    'รูปที่ 10 plots the peak of the two-point model, not a measured efficiency, and its caption does not say so. '
    'The results say the true efficiency is highest at 2–5 kHz; the conclusion recommends 2–10 kHz. '
    'The 2–5 kHz statement rests on ripple copper loss that is described but not plotted.',
    'Say in the รูปที่ 10 caption that it is the maximum efficiency of the model. Use one range in both places. '
    'Word "ประสิทธิภาพจริงสูงสุด" as an estimate and point to the p. 15 numbers (3.6 W against 7.3 W at 200 Hz).',
    'ok', 'edit', [('figure', 14, 'รูปที่ 10'), ('text', 14, ['2–5 kHz', '2–10 kHz'], dict(up=20, down=14))])

add('A3', 'pp. 8–10, 14', 'Lab 2.1 #5 (0.5, est. 0.45)', 'Three values for the maximum efficiency at 12 V',
    '48.5% in Experiment 2 (รูปที่ 6), 48.7% in the Experiment 3 results, and "ประมาณ 49%" in the Experiment 3 conclusion. '
    'They come from different calculations, but the report does not say so.',
    'Add a few words where 48.7% appears (for example that it is the median over PWM frequencies from the Experiment 3 data), '
    'or quote one value.',
    'ok', 'edit', [('text', 8, ['48.5%'], dict(up=10, down=10)), ('text', 14, ['48.7%'], dict(up=10, down=10)), ('text', 14, ['49%'], dict(up=10, down=10))])

add('A4', 'pp. 3, 13–15', 'Lab 2.1 #10 (1.0, est. 0.9)', 'Current values that look inconsistent because they are not labelled',
    'Ripple at 200 Hz, Duty 50% is 0.57 A on p. 14 (measured) and σ = 1.25 A on p. 15 (a model value, not labelled as one). '
    'The current at Duty 10% is 0.45 A on p. 3 and 0.53 A on p. 13.',
    'Label 1.25 A as the RL-model value. For Duty 10%, say which is which.',
    'ok', 'edit', [('text', 14, ['0.57 A'], dict(up=10, down=10)), ('text', 15, ['1.25'], dict(up=10, down=10)),
                   ('text', 3, ['0.45 A'], dict(up=10, down=10)), ('text', 13, ['0.53 A'], dict(up=10, down=10))],
    note='ตารางที่ ก.4 gives the Duty 10% current as 0.53 (0.45 – 0.59): 0.53 is the median over PWM frequencies and 0.45 the lowest. '
         'So both numbers are probably right and only need a label. Worth confirming against the calibration data.')

add('A5', 'pp. 12, 54', 'Lab 2.1 #8 (0.5, est. 0.4)', 'The only PWM waveform figure is in the appendix and the body never cites it',
    'รูปที่ ก.6 shows the measured PWM signal. The first results paragraph on p. 12 describes exactly that waveform without pointing to it.',
    'Add "(รูปที่ ก.6)" to the first results sentence on p. 12.',
    'ok', 'edit', [('figure', 54, 'รูปที่ ก.6')])

add('A6', 'p. 8', 'Lab 2.1 #3 (1.0, est. 0.85)', 'The uncertainty of K_m covers the fit only',
    'K_m = 0.0455 ± 0.0009 is the confidence interval of one fit. The reviewer reads the per-frequency slopes in รูปที่ 5(b) as spanning '
    'about 0.040–0.050. The stall set (18 Nov) is converted with the 19 Nov calibration, and the current zero is extrapolated.',
    'Quote the per-frequency spread next to the ± 0.0009.',
    'ok', 'edit', [('figure', 8, 'รูปที่ 5')],
    note='รูปที่ 5(b) does show the spread: about 0.040 at 200 Hz up to 0.050 at 20 kHz. The calibration date is already stated in the procedure on p. 7.')

add('A7', 'p. 9', 'Lab 2.1 #4 (1.5, est. 1.35)', 'The characteristic curve is a straight-line model through two measured points',
    'All four curves at 12 V are drawn from the No-load point (21 Nov) and the Stall point (18 Nov). '
    'Linearity and the position of maximum power are not tested with a loaded point; the report admits this.',
    'No text fix. Only a measured point under load would close it.',
    'judge', 'none',
    note='The reviewer asked for the caption to say the lines join two points. The caption of รูปที่ 6 already says so.')

add('A8', 'pp. 9–10', 'Lab 2.1 #6 (0.5, est. 0.45)', 'Low-duty stall behaviour is explained by an untested idea',
    'The change of the low-duty stall reading with PWM frequency is put down to static friction, with no test of it.',
    'Word it as a possible cause.',
    'judge', 'edit')

add('A9', 'pp. 3–4', 'Lab 2.1 #12 (1.0, est. 0.95)', 'Signal conditioning: two small gaps',
    'The two passes of the wire through the sensor (N = 2) are inferred from the sensitivity, not stated as checked. '
    'The residuals in รูปที่ 2(b) show a systematic pattern that is not discussed.',
    'One clause on each, if there is room on p. 3 or p. 4.',
    'ok', 'edit', [('figure', 4, 'รูปที่ 2')],
    note='p. 4 says N = 2 "ซึ่งอนุมานจากความไวที่วัดได้". The curved residual pattern is visible in รูปที่ 2(b).')

add('A10', 'p. 24', 'Lab 2.1 #16 (1.0, est. 0.9)', 'The 300 Hz line at PWM 100 Hz is left unexplained',
    'The discussion says its cause "ยังไม่ได้ตรวจสอบ".',
    'Test a named candidate. The reviewer\'s idea: at 1 kHz sampling the 700 and 1,300 Hz PWM harmonics fold onto 300 Hz.',
    'ok', 'figure', [('text', 24, ['300 Hz'], dict(up=14, down=30))],
    note='The aliasing idea is the reviewer\'s guess. The data would have to be checked before it goes in the report.')

add('A11', 'pp. 21–23, 50', 'Lab 2.1 #17 (1.0, est. 0.85)', 'The low-pass filter exists as a digital filter and a circuit simulation only',
    'The text gives the reason. The Sallen-Key circuit is shown only in รูปที่ ก.3. '
    'With f_c = 10 Hz the 16 Hz shaft line is reduced by only about 9 dB.',
    'No fix suggested beyond keeping the reason clear.',
    'judge', 'none')

add('A12', 'p. 23', 'Lab 2.1 #18 (1.0, est. 0.9)', 'The Bode plot shows the designed response only',
    'No measured attenuation points are drawn on รูปที่ 15.',
    'Overlay the measured attenuation at the PWM frequencies on รูปที่ 15, at the same figure size.',
    'judge', 'figure', [('figure', 23, 'รูปที่ 15')])

add('A13', 'p. 14, appendix', 'Lab 2.1 #19 (0.5, est. 0.45)', 'The explicit repeat and plausibility evidence is in the appendix',
    'The body shows error bars (รูปที่ 4(b), 8(a)) and a confidence interval (รูปที่ 5). '
    'The check table (ตารางที่ ก.3) and the repeat SDs (รูปที่ ก.10, ก.11) are appendix only.',
    'Fix the pointer in T4. In ภาคผนวก ง, put the body evidence first for this criterion.',
    'judge', 'edit')

add('A14', 'pp. 2–20', 'Lab 2.1 #20 (1.0, est. 0.85)', 'Related work cites lecture notes and datasheets only',
    'There is no textbook or paper. Parts of the Experiment 2 hypothesis cannot be tested with two measured points.',
    'Add one textbook or paper to the reference list on p. 24, which has 4.8 cm free.',
    'judge', 'info')

add('A15', 'pp. 47–49', 'Lab 2.1 #23 (0.5, est. 0.45)', 'The program figures are never cited from the body',
    'The body cites ตารางที่ ก.1 twice (pp. 7, 17) but never รูปที่ ก.1 or รูปที่ ก.2. The block labels in รูปที่ ก.1(b) are very small.',
    'Cite รูปที่ ก.1 next to one of the ตารางที่ ก.1 citations.',
    'ok', 'edit', [('figure', 47, 'รูปที่ ก.1')],
    note='Checked the citations. The size of the labels is the reviewer\'s view.')

add('A16', 'pp. 5–6', 'Lab 2.1 #1 (1.0, est. 0.9)', 'Working principle is text only',
    'รูปที่ 3 is an equivalent circuit. There is no figure of the construction or the commutation.',
    'A small construction figure would need space that Lab 2.1 does not have. Low priority.',
    'judge', 'figure', [('figure', 6, 'รูปที่ 3')])

add('A17', 'p. 19', 'Lab 2.1 #15 (1.0, est. 0.9)', 'Two rows of the SM against LAP table are not from the experiment',
    'The PWM-resolution row is marked "(โดยหลักการ)". The LAP copper-loss numbers come from the RL model, not a measurement.',
    'Nothing needed; both are stated. Listed for completeness.',
    'ok', 'none', [('table', 19, 'ตารางที่ 3', 260)])

# ------------------------------------------------------------------ Lab 2.2
add('B1', 'p. 38', 'Lab 2.2 #8 (1.0, est. 0.85)', 'The acceleration limit is stated more generally than the data support',
    'The band of 97,000–114,000 Hz/s for losing steps in half of the runs is written as a general result. '
    'The reviewer finds it holds for three of the six conditions. ตารางที่ 8 is not monotonic, and for Full Step 16 of the 20 ramp runs '
    'are glitch or resonance cases, leaving 4 usable points.',
    'Name the three conditions the band applies to.',
    'ok', 'edit', [('text', 38, ['97,000'], dict(up=30, down=30)), ('table', 35, 'ตารางที่ 8', 200)],
    note='ตารางที่ 8 agrees: between 64,000 and 128,000 Hz/s half of the runs lose steps for Full 360, Half 300 and Half 360 rpm only. '
         'I did not recount the 16 of 20 ramp runs.')

add('B2', 'pp. 28, 30', 'Lab 2.2 #3 (1.0, est. 0.85)', 'The six-mode comparison at 400 Hz mixes the mode with the shaft speed',
    'At one STEP frequency the modes turn at 120 down to 3.75 rpm, so differences in the trace come from the speed and the encoder '
    'resolution as well as from the mode. That caveat is written only in ภาคผนวก ข.3. Only speed is shown, no position trace.',
    'Move the caveat into the ตารางที่ 5 caption or the p. 30 discussion.',
    'ok', 'edit', [('table', 28, 'ตารางที่ 5', 190)],
    note='Checked: the word Quantization appears only in ภาคผนวก ข (pp. 63, 69, 71), not in the Lab 2.2 body.')

add('B3', 'pp. 29–30', 'Lab 2.2 #4 (1.0, est. 0.9)', 'รูปที่ 20: the microstep series cannot be told apart',
    'On the linear axis the 1/8, 1/16 and 1/32 series lie on top of each other near zero. '
    'Full Step followed the pulses in only 3 of 5 runs at 600–1,600 Hz; that is written only in ตารางที่ ข.6.',
    'Use a log axis or an inset in รูปที่ 20. Add "Full Step 600–1,600 Hz หมุนตามได้ 3 ใน 5 ครั้ง (ตารางที่ ข.6)" to the ตารางที่ 6 caption.',
    'ok', 'figure', [('figure', 30, 'รูปที่ 20')],
    note='Checked: "3 ใน 5" is not in the body. The ตารางที่ 6 caption does already point to ตารางที่ ข.6 for the number of runs used.')

add('B4', 'pp. 25, 27', 'Lab 2.2 #6 (1.5, est. 1.4) · #11 (0.5, est. 0.45)', 'The DRV8825 current limit is never given as a number',
    'The report says "Current Limit คงที่" but gives no current or V_ref value. Load torque was never varied.',
    'Give the V_ref or the current limit in step 1 of the procedure on p. 27.',
    'ok', 'info', [('text', 25, ['Current Limit'], dict(up=12, down=12))],
    note='I do not know the value you set.')

add('B5', 'p. 31', 'Lab 2.2 #10 (1.0, est. 0.85)', 'Experiment 2 objectives do not start with "เพื่อ"',
    'Every other experiment in the report writes its objectives as "เพื่อ…". The three objectives of Experiment 2 do not. '
    'The reviewer also notes that hypothesis 3 is hedged and that there is no research source.',
    'Add "เพื่อ" to the three objectives.',
    'ok', 'edit', [('section', 31, 'จุดประสงค์', 'สมมติฐาน')])

add('B6', 'pp. 27, 58–61', 'Lab 2.2 #14 (0.5, est. 0.45)', 'The program section is never cited from the body',
    'The body cites ตารางที่ ข.2 once (p. 27). It never points to ภาคผนวก ข.1 or รูปที่ ข.1, where the control is explained.',
    'Change the p. 27 pointer to "ภาคผนวก ข.1 (รูปที่ ข.1, ตารางที่ ข.2)".',
    'ok', 'edit', [('text', 27, ['Experiment Scheduler'], dict(up=12, down=12))])

add('B7', 'p. 26', 'Lab 2.2 #1 (1.0, est. 0.95)', 'The rotor drawings in รูปที่ 17(a) are small',
    'Readable, but small on the page.',
    'Leave, or enlarge if a later edit frees space.',
    'judge', 'call', [('figure', 26, 'รูปที่ 17')])

add('B8', 'p. 38', 'Lab 2.2 #12 (1.0, est. 0.9)', 'The conclusion says there is no clear trend with acceleration',
    'That is what the data show, but it means the manual\'s question about acceleration is only partly answered.',
    'Nothing to fix without more runs.',
    'judge', 'none')

add('B9', 'p. 64', 'Lab 2.2 #9 (0.5, est. 0.5)', 'The cross-day repeat check is appendix only',
    'Full mark given. Listed because the evidence sits in ตารางที่ ข.4.',
    'Nothing needed.',
    'judge', 'none')

# ------------------------------------------------------------------ Lab 2.3
add('C1', 'pp. 41–42', 'Lab 2.3 #3 (1.0, est. 0.8)', 'FOC is explained with text and one equation, no block diagram',
    'The Park transform is given as สมการที่ 25. The Clarke transform and SVPWM are named but not shown, and there is no FOC block diagram.',
    'Put an FOC block diagram in ภาคผนวก ค and cite it from p. 42. That costs the body only a citation.',
    'ok', 'figure', [('text', 42, ['(25)'], dict(up=130, down=14))],
    note='Checked: none of the Lab 2.3 figures (รูปที่ 26–29, ค.1–ค.5) is an FOC diagram.')

add('C2', 'p. 42', 'Lab 2.3 #4 (1.0, est. 0.8)', 'ตารางที่ 9 does not list pros and cons as such',
    'The criterion asks for pros and cons "อย่างชัดเจน". The lower half of the table has five topic rows, not ข้อดี and ข้อเสีย for each method, '
    'and has no row for efficiency, cost or low-speed behaviour. The table is not discussed in the text.',
    'Recast the lower half as ข้อดี and ข้อเสีย of 6-Step and of FOC with the same number of rows.',
    'ok', 'edit', [('table', 42, 'ตารางที่ 9', 300)])

add('C3', 'p. 43', 'Lab 2.3 #6 (1.0, est. 0.8)', 'The zero crossing is described but not marked or measured',
    'The text says the BEMF crosses V_dc/2 "บริเวณกึ่งกลางช่วง". No figure has a V_dc/2 line or a zero-crossing marker, '
    'and no position is measured. The report also says it cannot confirm trapezoid against sinusoid.',
    'Mark the V_dc/2 level and the crossing on รูปที่ 27(b), and give a measured position, or say that it could not be read.',
    'ok', 'figure', [('figure', 43, 'รูปที่ 27')],
    note='รูปที่ 27 already carries drawn markers for t_r, t_f and T, so a V_dc/2 line and a crossing mark would match its style.')

add('C4', 'pp. 43–45', 'Lab 2.3 #15 (1.0, est. 0.9)', 'Three period values for 1,800 rpm, and two pairs of rise and fall times',
    'T = 4,768 µs in the รูปที่ 27(a) caption, 4.772 ms on p. 44 (called the mean period, citing the same figure), and 4,672 ± 90 µs in ตารางที่ 10. '
    'Rise and fall times are 890 / 710 µs in the caption and 870 / 691 µs in the table.',
    'Label them: the caption values are one capture, the table values the mean of three.',
    'ok', 'edit', [('text', 43, ['4,768', '890'], dict(up=8, down=8)), ('text', 44, ['4.772'], dict(up=8, down=8)),
                   ('text', 45, ['4,672', '870 / 691'], dict(up=40, down=8))])

add('C5', 'p. 42', 'Lab 2.3 #14 (0.5, est. 0.4)', 'The procedure leaves out how the captures were taken',
    'Five steps. Step 3 says where the cursors go for the phase shift. Not given: the wait for the speed to settle, '
    'the trigger setting, and how the rise and fall edges are picked.',
    'Add these to steps 3–4 by tightening the existing wording; the page has no free space.',
    'ok', 'info', [('section', 42, 'ขั้นตอนการดำเนินงาน', 'ผลการทดลอง')],
    note='The settling wait and trigger setting are facts only your group knows.')

add('C6', 'pp. 72–74', 'Lab 2.3 #17 (0.5, est. 0.4)', 'The control system is described with text and a parameter table only',
    'ภาคผนวก ค.1 has no diagram of the inverter, the BEMF divider or the speed loop.',
    'One block diagram in ภาคผนวก ค.1 would serve this criterion and #1, and could sit beside the FOC diagram of C1.',
    'ok', 'figure', [('page', 72)],
    note='Checked: the figures of ภาคผนวก ค (ค.1–ค.5) are all measurements; none is a circuit or block diagram.')

add('C7', 'pp. 40–41', 'Lab 2.3 #1 (1.0, est. 0.9)', 'No inverter (six-switch) diagram',
    'รูปที่ 26 shows the ideal 6-Step states and BEMF, but not the bridge that produces them.',
    'Covered by the diagram suggested in C6.',
    'judge', 'figure', [('figure', 41, 'รูปที่ 26')])

add('C8', 'pp. 45, 75', 'Lab 2.3 #7 (1.0, est. 0.95)', '"120° ± 4°" is true for the means, not for every reading',
    'The conclusion gives 120° ± 4° at 1,800–5,400 rpm. Single cursor readings in ตารางที่ ค.2 run from 114.2° to 125.5°.',
    'Say that ± 4° refers to the mean values.',
    'ok', 'edit', [('text', 45, ['± 4°'], dict(up=10, down=10)), ('text', 75, ['114.2', '125.5'], dict(up=14, down=14))])

add('C9', 'p. 40', 'Lab 2.3 #13 (1.0, est. 0.85)', 'Hypothesis 3 sets a 2% limit without a reason',
    'The hypothesis says the speed from f_e should differ from the set speed by no more than 2%. Nothing says where 2% comes from.',
    'Give the reason in a few words, or drop the number.',
    'ok', 'info', [('text', 40, ['2%'], dict(up=24, down=10))],
    note='The typo in this sentence ("มามีลูป") is fixed.')

add('C10', 'pp. 45–46', 'Lab 2.3 #11 (1.0, est. 0.85)', 'Several causes of the non-ideal results are conjecture',
    'They are worded with "น่าจะ" and "อาจ". The 1% threshold explains only 3.6–4.3° of the 7.5–8.9° asymmetry, which the report states.',
    'Nothing to fix without more measurements.',
    'judge', 'none')

add('C11', 'pp. 45, 75', 'Lab 2.3 #12 (0.5, est. 0.45)', 'Repeats: speeds not settled, and round 2 repeats come from one frozen capture',
    'The speed spread between captures is up to 4.3%. The round-2 "repeats" are cursor placements on a single frozen capture, '
    'which ภาคผนวก ค.2 admits.',
    'Nothing to fix; already stated.',
    'claim', 'none')

add('C12', 'p. 43', 'Lab 2.3 #5 (0.5) · #8 (0.5), full marks', 'Screenshots: small readouts, phase order not annotated',
    'The on-screen readouts are readable only when zoomed (the key values are repeated under the figures). '
    'In รูปที่ 28 the phase order has to be read off the unannotated traces.',
    'Leave, or add channel labels on รูปที่ 28.',
    'judge', 'call', [('figure', 43, 'รูปที่ 28')])

# ------------------------------------------------------------------ ภาคผนวก ง
INDEX = [
    ('ง.1 (Lab 2.1)', [
        ('#6', 'Only รูปที่ 7.', 'Add การทดลองที่ 2 ผลการทดลอง and อภิปรายผล (pp. 9–10), where the relation is explained.'),
        ('#8', 'First pointer is รูปที่ ก.6, which the body never cites.', 'Lead with สมการที่ 10 and the related-work text (p. 12); keep รูปที่ ก.6 once the body cites it (A5).'),
        ('#9, #10, #11', 'One figure each.', 'Add the results text (p. 12; pp. 13–14; p. 14 and the discussion on p. 15).'),
        ('#17', 'Third pointer, รูปที่ 15, is the Bode plot already used for #18.', 'Replace it with ขั้นตอนการดำเนินงาน ข้อ 2–3 (p. 21) and สมการที่ 15.'),
        ('#19', 'All three pointers are in the appendix.', 'Put body evidence first: error bars in รูปที่ 4(b) and 8(a), the confidence interval in รูปที่ 5.'),
        ('#23', 'Figures and table only.', 'Add the ก.1 text (p. 48), where SM and LAP control is explained.'),
    ]),
    ('ง.2 (Lab 2.2)', [
        ('#3', 'รูปที่ ข.6 largely repeats รูปที่ 19.', 'Use the discussion (p. 30) and รูปที่ ข.7 (equal shaft speed).'),
        ('#6', 'Principle only.', 'Add the related-work text (p. 32) and the conditions tested (รูปที่ 22, ตารางที่ 8).'),
        ('#7', 'Only ตารางที่ 7.', 'After T3, point to the new sentence too.'),
        ('#8', 'No time-domain view.', 'Add รูปที่ 24 (p. 36), the only time trace of a Loss Step.'),
        ('#9', 'ตารางที่ ข.4 is shown as p. 63.', 'The cross-day row is on p. 64 (the table starts on p. 63). Add ตารางที่ 8 (n = 10).'),
        ('#14', 'Appendix figure and tables.', 'Add the ข.1 text (p. 58) and รูปที่ 17(b) (p. 26).'),
    ]),
    ('ง.3 (Lab 2.3)', [
        ('#1, #2', 'Figure, equation, table.', 'Add the related-work text (pp. 40–41); the criteria ask for an explanation.'),
        ('#6', 'Figures only.', 'Add the results text (pp. 42–43) and ตารางที่ 10 (rise and fall times).'),
        ('#7', 'No worked example.', 'Add รูปที่ 27(a) and the worked example on p. 44.'),
        ('#8', 'Only รูปที่ 28.', 'Add the paragraph on p. 44.'),
        ('#9', 'Equation only.', 'Add the worked example on p. 44 (1,796 rpm).'),
        ('#10', 'Only รูปที่ 29.', 'Add สมการที่ 22 and the p. 44 text.'),
        ('#17', 'No figure exists to point to.', 'See C6.'),
    ]),
]

NOT_HELD = [
    'The reviewer asked for the รูปที่ 6 caption to say the lines join two measured points. The caption already says so.',
    'The reviewer said hypothesis (3) on p. 31 is indented differently from (1) and (2). All three start at the same position.',
    'The reviewer counted the double title of รูปที่ 6 as a defect. It comes from the Lecture 11 slide look you asked to keep (T8).',
]

NOT_VERIFIED = [
    'Thai Distributed alignment, paragraph spacing and tab indent: judged by eye only.',
    'Font sizes: inferred from glyph heights in the PDF, not read from the Word file. The course "Report Format" template was not available to the reviewer.',
    'Raw data and scripts: numbers were checked for consistency inside the report only.',
    'GitHub repository naming and submission requirements.',
]
