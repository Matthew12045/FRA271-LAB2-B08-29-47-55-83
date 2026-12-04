function fit = stepper_logit_fit(x, k, n)
% STEPPER_LOGIT_FIT  Binomial logistic fit used by analyze_stepper_labs (R6F / R8F summaries).
%   fit = stepper_logit_fit(x, k, n): k passes out of n trials at each x.
%   fit.x50 / fit.lo / fit.hi = 50 % point and 95 % interval; fit.note = 'ok' or why it is NaN.
%
% Maximum-likelihood binomial logistic fit p(x) = 1 / (1 + exp(-(b0 + b1*x))) by Newton steps,
% with x50 (p = 0.5) and a 95 % delta-method interval. NaN with a note when there is no
% transition, when the data are (quasi-)separated (every pass on one side of every fail, so the
% best slope is infinite) or when the fit does not converge. Notes beginning 'ok' are fits inside
% the tested range; 'x50 above/below ... (extrapolated)' keeps the value but flags it.
fit = struct('x50', NaN, 'lo', NaN, 'hi', NaN, 'note', '', 'slope', NaN);   % p(x) = 1 / (1 + exp(-slope * (x - x50)))
x = double(x(:)); k = double(k(:)); n = double(n(:));
keep = n > 0; x = x(keep); k = k(keep); n = n(keep);
if numel(unique(x)) < 2 || all(k == 0) || all(k == n)
    fit.note = 'no transition'; return;
end
x_pass = x(k > 0); x_fail = x(k < n);
if max(x_pass) <= min(x_fail) || min(x_pass) >= max(x_fail)
    fit.note = 'separated'; return;
end
mu = mean(x); sg = std(x);
if sg == 0, sg = 1; end
X = [ones(size(x)), (x - mu) / sg];
b = [0; 0];
converged = false;
for it = 1:200
    p = 1 ./ (1 + exp(-X * b));
    H = X' * (X .* (n .* p .* (1 - p)));
    if rcond(H) < 1e-12, fit.note = 'ill-conditioned'; return; end
    step = H \ (X' * (k - n .* p));
    b = b + step;
    if max(abs(step)) < 1e-9, converged = true; break; end
end
if ~converged || any(~isfinite(b)) || b(2) == 0
    fit.note = 'did not converge'; return;
end
p = 1 ./ (1 + exp(-X * b));
C = (X' * (X .* (n .* p .* (1 - p)))) \ eye(2);
z50 = -b(1) / b(2);
gz  = [-1 / b(2); b(1) / b(2) ^ 2];
se  = sqrt(gz' * C * gz);
fit.x50 = mu + sg * z50;
fit.slope = b(2) / sg;
fit.lo  = mu + sg * (z50 - 1.96 * se);
fit.hi  = mu + sg * (z50 + 1.96 * se);
fit.note = 'ok';
% Flags (the values are kept): a 10-90 % width narrower than the grid step means the grid, not the
% fit, limits the resolution; an x50 outside the tested range is an extrapolation.
width = 4.394 * sg / abs(b(2));
dx = diff(unique(x));
if width < min(dx), fit.note = 'ok, transition narrower than grid step'; end
if fit.x50 > max(x), fit.note = 'x50 above max tested (extrapolated)'; end
if fit.x50 < min(x), fit.note = 'x50 below min tested (extrapolated)'; end
end
