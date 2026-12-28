function m = drawStateMachine(file, outBase, places)
%DRAWSTATEMACHINE Draws a LionDriver state-machine record as a state diagram (PNG and SVG).
%   PLACES, optional: a struct of [x y] positions by state name, for charts whose
%   arrows would otherwise run behind a box.

arguments
    file (1,1) string
    outBase (1,1) string
    places (1,1) struct = struct()
end

m = readStateMachine(file);
t = m.transitions;
nodes = m.states;
if any([t.from] == "any"), nodes = [nodes(1), "any", nodes(2:end)]; end
if any([t.to] == "m"), nodes(end + 1) = "m"; end
label = nodes;
label(nodes == "any") = "any state";
label(nodes == "m") = "requested mode m";
n = numel(nodes);
angle = pi/2 - 2*pi*(0:n-1)/n;
x = 5.2*cos(angle); y = 3.9*sin(angle);
for k = 1:n
    if isfield(places, nodes(k)), x(k) = places.(nodes(k))(1); y(k) = places.(nodes(k))(2); end
end
w = 2.9; h = 0.95;

fig = figure("Visible", "off", "Position", [50 50 1700 820], "Theme", "light");
ax = axes(fig, "Position", [0.01 0.03 0.53 0.88]);
hold(ax, "on"); axis(ax, "equal"); axis(ax, "off");
xlim(ax, [-7.6 7.6]); ylim(ax, [-5.6 5.8]);

pairs = strings(0, 3); ids = strings(0, 1); stays = strings(1, n);
for k = 1:numel(t)
    for from = t(k).from
        if t(k).to == "same" || t(k).to == from
            stays(nodes == from) = strip(stays(nodes == from) + " " + t(k).id);
            continue
        end
        key = [from, t(k).to, string(t(k).implemented)];
        at = find(all(pairs == key, 2));
        if isempty(at)
            pairs(end + 1, :) = key; ids(end + 1, 1) = t(k).id; %#ok<AGROW>
        else
            ids(at) = ids(at) + " " + t(k).id;
        end
    end
end
for k = 1:size(pairs, 1)
    a = find(nodes == pairs(k, 1)); b = find(nodes == pairs(k, 2));
    done = pairs(k, 3) == "true";
    if done, colour = [0.12 0.27 0.45]; style = "-"; bend = 0.13; else, colour = [0.80 0.33 0.05]; style = "--"; bend = 0.33; end
    d = [x(b) - x(a), y(b) - y(a)];
    c = [(x(a) + x(b))/2, (y(a) + y(b))/2] + 2*bend*[-d(2), d(1)];
    s = linspace(0, 1, 400)';
    p = (1-s).^2*[x(a) y(a)] + 2*s.*(1-s)*c + s.^2*[x(b) y(b)];
    outside = ~inBox(p, x(a), y(a), w, h) & ~inBox(p, x(b), y(b), w + 0.1, h + 0.1);
    p = p(outside, :);
    plot(ax, p(:, 1), p(:, 2), style, "Color", colour, "LineWidth", 1.6);
    u = p(end, :) - p(end - 8, :); u = u/norm(u); q = [-u(2), u(1)];
    tip = p(end, :); back = tip - 0.32*u;
    patch(ax, [tip(1), back(1) + 0.13*q(1), back(1) - 0.13*q(1)], [tip(2), back(2) + 0.13*q(2), back(2) - 0.13*q(2)], colour, "EdgeColor", "none");
    middle = p(round(end/2), :);
    words = split(ids(k), " ");
    text(ax, middle(1), middle(2), strjoin(arrayfun(@(i) strjoin(words(i:min(i+3, end)), " "), 1:4:numel(words)), newline), ...
        "HorizontalAlignment", "center", "FontSize", 10, "FontWeight", "bold", "Color", colour, "BackgroundColor", "w", "Margin", 1, "Interpreter", "none");
end
for k = 1:n
    pseudo = any(nodes(k) == ["any", "m"]);
    if pseudo, fill = [0.95 0.95 0.95]; line = ":"; else, fill = [0.88 0.93 0.99]; line = "-"; end
    rectangle(ax, "Position", [x(k)-w/2, y(k)-h/2, w, h], "Curvature", 0.35, "FaceColor", fill, "LineWidth", 1.6, "LineStyle", line);
    lift = 0.17*(stays(k) ~= "");
    text(ax, x(k), y(k) + lift, label(k), "HorizontalAlignment", "center", "FontSize", 11, "FontWeight", "bold", "Interpreter", "none");
    if stays(k) ~= ""
        text(ax, x(k), y(k) - 0.22, "stays: " + stays(k), "HorizontalAlignment", "center", "FontSize", 9, "Interpreter", "none");
    end
end
start = find(nodes == m.initial);
plot(ax, x(start), y(start) + h/2 + 0.75, "ko", "MarkerFaceColor", "k", "MarkerSize", 9);
plot(ax, [x(start) x(start)], y(start) + h/2 + [0.65 0.1], "k-", "LineWidth", 1.6);
patch(ax, x(start) + [0 0.13 -0.13], y(start) + h/2 + [0.02 0.32 0.32], "k");

side = axes(fig, "Position", [0.55 0.03 0.44 0.88]);
axis(side, "off"); xlim(side, [0 1]); ylim(side, [0 1]);
step = min(0.045, 0.9/numel(t));
details = [t.event] + "  [" + [t.guard] + "]";
heads = ["ID", "Event  [condition]", "Build"];
if isscalar(unique([t.event]))
    details = [t.guard];
    heads(2) = "Condition, checked at every " + t(1).event;
end
details = replace(details, "  []", "");
long = strlength(details) > 92;
details(long) = extractBefore(details(long), 91) + "...";
at = [0 0.07 0.90];
for c = 1:3, text(side, at(c), 1, heads(c), "FontWeight", "bold", "FontSize", 11); end
for k = 1:numel(t)
    if t(k).implemented, colour = [0.1 0.1 0.1]; build = t(k).build; else, colour = [0.80 0.33 0.05]; build = "planned"; end
    row = 1 - step*k - 0.01;
    text(side, at(1), row, t(k).id, "FontWeight", "bold", "FontSize", 10, "Color", colour);
    text(side, at(2), row, details(k), "FontSize", 9, "Color", colour, "Interpreter", "none");
    text(side, at(3), row, build, "FontSize", 10, "Color", colour, "Interpreter", "none");
end
if any(~[t.implemented])
    text(ax, -7.5, -5.5, "Orange, dashed: required but not implemented yet", "FontSize", 10, "Color", [0.80 0.33 0.05]);
end
annotation(fig, "textbox", [0 0.92 1 0.07], "String", m.machine + ": " + m.title, "EdgeColor", "none", ...
    "HorizontalAlignment", "center", "FontSize", 15, "FontWeight", "bold", "Interpreter", "none");
exportgraphics(fig, outBase + ".png", "Resolution", 110);
exportgraphics(fig, outBase + ".svg");
close(fig);
end

function inside = inBox(p, cx, cy, w, h)
inside = abs(p(:, 1) - cx) < w/2 & abs(p(:, 2) - cy) < h/2;
end
