function [torqueTable, available] = cd22Table()
%CD22TABLE The real calibration table CD-22. It does not exist yet.
%   LionDriver cab6057ef, WP-W-09: CD-22 is "(future)" and "Not yet defined".
%   When it has been derived on the reference vehicle, return it here with
%   available = true. Do not put estimated values here.

torqueTable = struct("speed", [], "torque", []);
available = false;
end
