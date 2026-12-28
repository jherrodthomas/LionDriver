function summary = compareWithCurrentCode(outDir)
%COMPAREWITHCURRENTCODE Where would today's C formula allow more than SWSR-102's rule?
%   MADE-UP tables. ASSUMED for illustration: the true speed is within 1 m/s of the
%   one measured, the same margin the C formula takes off.

tables = syntheticTables();
names = string(fieldnames(tables))';
v = 0:0.1:40;
summary = table('Size', [numel(names) 3], 'VariableTypes', ["string" "double" "double"], ...
    'VariableNames', ["Table" "WorstExcessRaw" "AtSpeedMps"]);
fig = figure("Visible", "off", "Position", [100 100 1200 640], "Theme", "light");
layout = tiledlayout(fig, 2, 3, "TileSpacing", "compact");
for k = 1:numel(names)
    t = tables.(names(k));
    safe = arrayfun(@(s) steerTorqueLimit(t, s - 1, s + 1), v);
    code = arrayfun(@(s) currentCodeLimit(t, s), v);
    [excess, at] = max(code - safe);
    summary(k, :) = {names(k), excess, v(at)};
    ax = nexttile(layout);
    hold(ax, "on");
    plot(ax, v, safe, "LineWidth", 2, "Color", [0.10 0.35 0.65]);
    plot(ax, v, code, "--", "LineWidth", 1.5, "Color", [0.85 0.40 0.05]);
    plot(ax, t.speed, t.torque, "ko", "MarkerFaceColor", "k", "MarkerSize", 4);
    title(ax, names(k) + sprintf(": up to %.0f raw too high", excess));
    xlabel(ax, "Measured speed (m/s)"); ylabel(ax, "Limit (raw)"); ylim(ax, [0 1000]); grid(ax, "on");
end
lg = legend(ax, ["SWSR-102 rule (MATLAB model)", "Current C formula, copied to MATLAB", "Table points"]);
lg.Layout.Tile = 6;
title(layout, "MADE-UP TABLES, not LionDriver limits");
exportgraphics(fig, fullfile(outDir, "swsr102-rule-vs-current-code.png"), "Resolution", 130);
close(fig);
end
