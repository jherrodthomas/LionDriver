function scenario = makeScenario(duration, varargin)
%MAKESCENARIO Input signals over time for the authority model.
%   makeScenario(6, "cruiseOn", [1 Inf], "brake", [3 4]) sets cruise from 1 s on
%   and presses the brake from 3 s to 4 s. Give several rows for several periods.
names = authoritySignals();
step = (0:round(duration*100))';
values = zeros(numel(step), numel(names));
for k = 1:2:numel(varargin)
    column = find(names == varargin{k});
    if isempty(column), error("liondriver:badSignal", "Unknown signal: %s", varargin{k}); end
    for period = varargin{k + 1}'
        values(step >= round(period(1)*100) & step < round(period(2)*100), column) = 1;
    end
end
scenario = struct("time", step/100, "signals", struct("values", values, "dimensions", numel(names)));
end
