classdef AuthorityLiveView < matlab.System
    % Draws SM-TOY-AUTH while the model runs: the active state and the last transition light up.

    properties (Nontunable)
        Enabled (1,1) double = 1
    end

    properties (Access = private)
        Fig; Boxes; Arrows; Texts; Reason; Siren; Clock; Shown
    end

    methods (Access = protected)
        function setupImpl(obj)
            if obj.Enabled, obj.draw(); end
        end

        function stepImpl(obj, state, last, siren, time)
            if ~obj.Enabled || isempty(obj.Fig) || ~isvalid(obj.Fig), return, end
            now = [double(state), double(last), double(siren), floor(time*10)];
            if isequal(now, obj.Shown), return, end
            obj.Shown = now;
            colours = [0.95 0.70 0.68; 1.00 0.88 0.55; 0.66 0.88 0.68];
            for k = 1:3
                if k == now(1) + 1
                    set(obj.Boxes(k), "FaceColor", colours(k, :), "LineWidth", 4);
                else
                    set(obj.Boxes(k), "FaceColor", [0.96 0.96 0.96], "LineWidth", 1);
                end
            end
            id = string(last);
            for k = 1:numel(obj.Arrows)
                on = any(split(obj.Texts(k).UserData) == id);
                colour = [0.55 0.60 0.66]; width = 1.3;
                if on, colour = [0.80 0.20 0.05]; width = 4; end
                set(obj.Arrows(k), "Color", colour, "LineWidth", width);
                set(obj.Texts(k), "Color", colour);
            end
            obj.Reason.String = id + ":  " + transitionText(id);
            if id == "none", obj.Reason.String = transitionText(id); end
            if siren, obj.Siren.String = "SIREN"; else, obj.Siren.String = ""; end
            obj.Clock.String = sprintf("%.1f s", now(4)/10);
            drawnow limitrate
        end

        function draw(obj)
            old = findall(groot, "Type", "figure", "Tag", "LionDriverAuthority");
            delete(old);
            obj.Fig = figure("Name", "LionDriver steering authority (model, not the car's code)", "NumberTitle", "off", ...
                "Tag", "LionDriverAuthority", "Color", "w", "Theme", "light", "MenuBar", "none", "Position", [80 80 820 600]);
            ax = axes(obj.Fig, "Position", [0 0 1 1]);
            hold(ax, "on"); axis(ax, "off"); xlim(ax, [0 10]); ylim(ax, [0 7.4]);
            obj.Arrows = gobjects(1, 0); obj.Texts = gobjects(1, 0);
            obj.arrow(ax, [2.4 5.1], [2.4 2.3], [2.15 3.7], "T1", "right");
            obj.arrow(ax, [1.2 2.3], [1.2 5.1], [0.15 3.7], "T2 T3 T4 T5 T6a T7 T10a T10b T10c T11 T9 T10d T10e", "left");
            obj.arrow(ax, [3.6 5.9], [6.6 5.9], [5.1 6.15], "T1a", "center");
            obj.arrow(ax, [6.6 5.4], [3.6 5.4], [5.1 5.15], "T1c", "center");
            obj.arrow(ax, [7.6 5.1], [3.6 1.6], [6.0 3.0], "T1b", "left");
            names = ["NOT ALLOWED", "ENGAGE PENDING", "ALLOWED"];
            corner = [0.6 5.1; 6.6 5.1; 0.6 1.1];
            obj.Boxes = gobjects(1, 3);
            for k = 1:3
                obj.Boxes(k) = rectangle(ax, "Position", [corner(k, :) 3 1.2], "Curvature", 0.3, "FaceColor", [0.96 0.96 0.96]);
                text(ax, corner(k, 1) + 1.5, corner(k, 2) + 0.6, names(k), "HorizontalAlignment", "center", "FontSize", 15, "FontWeight", "bold");
            end
            text(ax, 0.6, 7.0, "May LionDriver steer?", "FontSize", 17, "FontWeight", "bold");
            obj.Clock = text(ax, 9.6, 7.0, "", "FontSize", 15, "HorizontalAlignment", "right");
            obj.Siren = text(ax, 7.4, 1.7, "", "FontSize", 26, "FontWeight", "bold", "Color", [0.85 0.1 0.1]);
            obj.Reason = text(ax, 0.6, 0.45, "", "FontSize", 14, "Interpreter", "none");
            obj.Shown = [];
        end

        function arrow(obj, ax, from, to, at, ids, align)
            obj.Arrows(end + 1) = quiver(ax, from(1), from(2), to(1) - from(1), to(2) - from(2), "off", ...
                "MaxHeadSize", 0.35, "LineWidth", 1.3, "Color", [0.55 0.60 0.66]);
            words = split(ids);
            if numel(words) > 5
                shown = strjoin(arrayfun(@(k) strjoin(words(k:min(k + 1, end)), " "), 1:2:numel(words)), newline);
                at = [at(1) + 0.02, at(2)];
            else
                shown = ids;
            end
            if align == "right", x = to(1) + 0.15; align = "left"; else, x = at(1); end
            obj.Texts(end + 1) = text(ax, x, at(2), shown, "FontSize", 11, "FontWeight", "bold", "HorizontalAlignment", align, ...
                "UserData", ids, "Color", [0.55 0.60 0.66]);
        end

        function n = getNumInputsImpl(~), n = 4; end
        function n = getNumOutputsImpl(~), n = 0; end
        function [a, b, c, d] = getInputNamesImpl(~), a = 'state'; b = 'last transition'; c = 'siren'; d = 'time'; end
        function icon = getIconImpl(~), icon = "Live diagram"; end
    end
end
