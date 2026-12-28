function checkTorqueTable(torqueTable)
%CHECKTORQUETABLE Refuses a table that breaks the rules SWSR-102a states:
%   speeds must rise strictly, and limits must lie within [0, 1500] raw.
%   SWSR-102a itself asks for a check in the firmware build; this is only a model of it.

x = torqueTable.speed;
y = torqueTable.torque;
if ~isrow(x) || ~isrow(y) || numel(x) ~= numel(y) || numel(x) < 2 || ~all(isfinite([x, y]))
    error("liondriver:badTable", "The table needs two or more finite speeds with one limit each.");
elseif any(diff(x) <= 0)
    error("liondriver:badSpeeds", "The table's speeds must rise strictly.");
elseif any(y < 0 | y > 1500)
    error("liondriver:badTorque", "Every limit must lie within [0, 1500] raw.");
end
end
