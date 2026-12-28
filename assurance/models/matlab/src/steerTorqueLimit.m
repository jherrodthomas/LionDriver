function limit = steerTorqueLimit(torqueTable, speedLow, speedHigh)
%STEERTORQUELIMIT MATLAB model of the SWSR-102 speed-dependent steering limit.
%   LIMIT = steerTorqueLimit(TABLE, LOW, HIGH) returns the smallest limit the
%   table gives anywhere between the lowest and highest possible speed. It looks
%   at every breakpoint inside that range as well as at its two ends, so it holds
%   for a table of any shape. TABLE has fields speed (m/s) and torque (raw).
%
%   This models the rule. It is not the C code that runs in the car.

arguments
    torqueTable (1,1) struct
    speedLow (1,1) double {mustBeFinite}
    speedHigh (1,1) double {mustBeFinite, mustBeGreaterThanOrEqual(speedHigh, speedLow)}
end
checkTorqueTable(torqueTable);
x = torqueTable.speed;
inside = x(x > speedLow & x < speedHigh);
v = [speedLow, inside, speedHigh];
v = min(max(v, x(1)), x(end));      % outside the table, hold its end values, as the C lookup does
limit = min(interp1(x, torqueTable.torque, v, "linear"));
end
