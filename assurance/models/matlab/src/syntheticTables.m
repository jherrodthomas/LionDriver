function tables = syntheticTables()
%SYNTHETICTABLES MADE-UP tables that exercise the rule. NOT LionDriver limits.
%   speed in m/s, torque in raw units. The values were picked only for their shape.

tables.increasing = struct("speed", [5 15 30], "torque", [300 600 900]);
tables.decreasing = struct("speed", [5 15 30], "torque", [900 600 300]);
tables.valley     = struct("speed", [5 15 30], "torque", [900 300 600]);
tables.peak       = struct("speed", [5 15 30], "torque", [300 900 600]);
tables.zigzag     = struct("speed", [5 10 20 25 35], "torque", [800 500 700 200 600]);
end
