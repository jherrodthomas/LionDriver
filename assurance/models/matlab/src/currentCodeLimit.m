function limit = currentCodeLimit(torqueTable, speedMin)
%CURRENTCODELIMIT Hand transcription of the limit in opendbc lateral.h (pin f23b4fa1, lines 66-71).
%   It takes 1 m/s off the lowest recent speed, looks the limit up, adds 1 raw and
%   clamps. For comparison only: Toyota leaves this mechanism switched off.

x = single(torqueTable.speed);
y = single(torqueTable.torque);
v = min(max(single(speedMin) - 1, x(1)), x(end));
limit = double(fix(interp1(x, y, v, "linear") + 1));   % assigned to an int in C
limit = min(max(limit, -1500), 1500);
end
