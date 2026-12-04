function st = lab_style()
%LAB_STYLE  The figure style of report_figures.m, for the other figure scripts.
%
%   st = lab_style() returns the palette and the drawing helpers that
%   report_figures.m uses for the round 1 report figures (Figures/round1/noload_stall),
%   so that round2_figures and requirement_figures look the same:
%   white 17 cm wide figures, tiled panels, open axes with ticks outside
%   and a pale grid, a bold left-aligned panel title "(a) ..." with a grey
%   subtitle that carries the conditions and key numbers, one fixed colour
%   per PWM frequency, filled round markers without an outline (the user
%   asked for the white edge of report_figures.m to be removed, 21 Nov
%   2026), thin error bars, legends without a box (below the panels when
%   they are shared).
%
%   st.P                         palette (ink, ink2, muted, grid, band, blue, orange, cat, ...)
%   fig = st.fig(name, wCm, hCm) invisible white figure
%   st.axes(ax)                  axes styling, grid on, hold on
%   st.title(ax, main, sub)      panel title and subtitle
%   file = st.save(fig, dir, name)   300 dpi PNG
%   c = st.freqColor(f)          colour of PWM frequency f (5 Hz to 20 kHz)
%   st.freqLabel(f), st.shortFreq(f)   '2 kHz', '2k'
%   st.logFreq(ax, freqs)        log x axis with one tick per PWM frequency
%   h = st.series(ax, x, y, c)   line with filled markers
%   h = st.points(ax, x, y, c)   filled markers only
%   h = st.open(ax, x, y, c)     open markers only
%   h = st.curve(ax, x, y, c, width, style)   line only
%   st.bars(ax, x, y, err, c)    vertical error bars
%   lg = st.legendIn(ax, h, labels, place, heading)
%   lg = st.legendBelow(tl, ax, h, labels, heading)   horizontal, under the tiles
%   st.note(ax, x, y, str, ...)  small grey text
%   st.vline(ax, x, str), st.hline(ax, y, str)        dotted reference lines
%
%   Colours with a fixed meaning: P.round1 (grey) and P.round2 (blue) for
%   the two rounds, P.sm (blue) and P.lap (orange) for the two drive modes.

P = palette();
st.P         = P;
st.fig       = @newFig;
st.axes      = @(ax) styleAxes(ax, P);
st.title     = @(ax, varargin) panelTitle(ax, P, varargin{:});
st.save      = @saveFig;
st.freqColor = @(f) freqColor(P, f);
st.freqLabel = @freqLabel;
st.shortFreq = @shortFreq;
st.logFreq   = @logFrequencyAxis;
st.series    = @(ax, x, y, c) plot(ax, x, y, '-o', 'Color', c, 'LineWidth', 1.4, 'MarkerSize', 4.5, ...
    'MarkerFaceColor', c, 'MarkerEdgeColor', 'none');
st.points    = @(ax, x, y, c) plot(ax, x, y, 'o', 'MarkerSize', 4.5, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'none', 'LineWidth', 0.5);
st.open      = @(ax, x, y, c) plot(ax, x, y, 'o', 'MarkerSize', 4.3, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', c, 'LineWidth', 1.2);
st.curve     = @drawCurve;
st.bars      = @(ax, x, y, err, c) errorbar(ax, x, y, err, 'LineStyle', 'none', 'Color', c, 'LineWidth', 0.9, 'CapSize', 3);
st.legendIn    = @(varargin) legendIn(P, varargin{:});
st.legendBelow = @(varargin) legendBelow(P, varargin{:});
st.note      = @(ax, x, y, str, varargin) text(ax, x, y, str, 'FontSize', 8, 'Color', P.ink2, varargin{:});
st.vline     = @(ax, x, str, varargin) xline(ax, x, ':', str, 'Color', P.ink2, 'LineWidth', 1, 'FontSize', 7.5, ...
    'LabelOrientation', 'horizontal', varargin{:});
st.hline     = @(ax, y, str, varargin) yline(ax, y, ':', str, 'Color', P.ink2, 'LineWidth', 1, 'FontSize', 7.5, varargin{:});
end

function h = drawCurve(ax, x, y, c, width, style)
if nargin < 5 || isempty(width), width = 1.5; end
if nargin < 6 || isempty(style), style = '-'; end
h = plot(ax, x, y, style, 'Color', c, 'LineWidth', width);
end

function lg = legendIn(P, ax, h, labels, place, heading)
lg = legend(ax, h, labels, 'Location', place, 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [16 8];
if nargin > 5 && ~isempty(heading), title(lg, heading, 'FontWeight', 'normal', 'Color', P.ink2); end
end

function lg = legendBelow(P, tl, ax, h, labels, heading, columns)
% One legend for the whole figure, under the tiles.
lg = legend(ax, h, labels, 'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [16 8];
if nargin > 6 && ~isempty(columns), lg.NumColumns = columns; end
if nargin > 5 && ~isempty(heading), title(lg, heading, 'FontWeight', 'normal', 'Color', P.ink2); end
lg.Layout.Tile = 'south';
if isempty(tl), return, end %#ok<UNRCH>
end

function c = freqColor(P, f)
% Colour assigned to a PWM frequency (the same in every figure).
[found, i] = ismember(f, P.freqHz);
assert(found, 'No colour is assigned to a PWM frequency of %g Hz.', f);
c = P.freqColor(i, :);
end

function logFrequencyAxis(ax, freqs)
set(ax, 'XScale', 'log', 'XLim', [min(freqs) * 0.75, max(freqs) * 1.35], 'XTick', freqs, ...
    'XTickLabel', arrayfun(@shortFreq, freqs, 'UniformOutput', false), 'XTickLabelRotation', 0, 'XMinorTick', 'off', 'XMinorGrid', 'off');
end

function s = shortFreq(f)
if f >= 1000, s = sprintf('%gk', f / 1000); else, s = sprintf('%g', f); end
end

function s = freqLabel(f)
if f >= 1000, s = sprintf('%g kHz', f / 1000); else, s = sprintf('%g Hz', f); end
end

function P = palette()
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
P.ink    = hex('#0b0b0b');
P.ink2   = hex('#52514e');
P.muted  = hex('#898781');
P.grid   = hex('#e1e0d9');
P.axis   = hex('#c3c2b7');
P.band   = hex('#f0efec');
P.shade  = hex('#e6e5e0');
P.blue   = hex('#2a78d6');
P.orange = hex('#eb6834');
P.green  = hex('#008300');
P.violet = hex('#6250d6');
P.ramp5  = [hex('#86b6ef'); hex('#5598e7'); hex('#2a78d6'); hex('#1c5cab'); hex('#0d366b')];
% Distinct colours for a handful of series that are not PWM frequencies (duties, cases).
% The user asked for these instead of the single-hue ramp (21 Nov 2026).
P.cat    = [hex('#2a78d6'); hex('#eb6834'); hex('#008300'); hex('#6250d6'); hex('#eda100'); ...
            hex('#e34948'); hex('#00a0b8'); hex('#e87ba4'); hex('#7a4a21'); hex('#52514e')];
P.round1 = P.muted;  P.round2 = P.blue;      % the two rounds of recordings
P.sm     = P.blue;   P.lap    = P.orange;    % the two drive modes
% One fixed colour per PWM frequency: the eight of report_figures.m, and three for the low
% frequencies of the bipolar sweeps.
P.freqHz    = [5 10 50 100 200 500 1000 2000 5000 10000 20000];
P.freqColor = [hex('#7a4a21'); hex('#00a0b8'); hex('#52514e'); hex('#e34948'); hex('#2a78d6'); hex('#eda100'); ...
               hex('#008300'); hex('#e87ba4'); hex('#6250d6'); hex('#1baf7a'); hex('#eb6834')];
end

function fig = newFig(name, widthCm, heightCm)
fig = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Visible', 'off', ...
    'Units', 'centimeters', 'Position', [2 2 widthCm heightCm]);
end

function styleAxes(ax, P)
set(ax, 'Color', 'w', 'Box', 'off', 'TickDir', 'out', 'TickLength', [0.008 0.008], 'FontSize', 8.5, ...
    'XColor', P.ink2, 'YColor', P.ink2, 'LineWidth', 0.6, 'GridColor', P.grid, 'GridAlpha', 1, ...
    'XMinorGrid', 'off', 'YMinorGrid', 'off', 'XMinorTick', 'off', 'YMinorTick', 'off', 'Layer', 'bottom');
grid(ax, 'on'); hold(ax, 'on');
end

function panelTitle(ax, P, main, sub)
title(ax, main, 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', P.ink);
ax.TitleHorizontalAlignment = 'left';
if nargin > 3 && ~isempty(sub), subtitle(ax, sub, 'FontSize', 8, 'Color', P.ink2); end
end

function file = saveFig(fig, figDir, name)
file = fullfile(figDir, [name '.png']);
exportgraphics(fig, file, 'Resolution', 300, 'BackgroundColor', 'white');
close(fig);
end
