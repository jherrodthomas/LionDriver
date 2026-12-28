function randomRun(duration, file, seed, panda)
%RANDOMRUN Drives the model with random inputs and saves inputs, state and siren for compare_with_python.py and compare_with_c.c.
%   panda = false (default) turns the panda-only checks (T6a, T10a) off, because the Python model leaves them out.
arguments
    duration
    file
    seed = 1
    panda = false
end
rng(seed);
names = authoritySignals();
active = ["cruiseOn" "mainOff" "brake" "standing" "notEngaged" "steerStops" "accelStops" "cruiseMsgLost" "wheelMsgBad" "steerFlood" "steerRefused" "modeReset"];
offTime = [0.4 25 8 6 3 25 25 20 25 20 25 30];
onTime  = [3.0 0.15 0.3 3 0.9 0.07 0.1 0.14 0.03 0.4 0.05 0.05];
if panda, active(end + 1) = "heartbeatLost"; offTime(end + 1) = 12; onTime(end + 1) = 0.35; end
n = round(duration*100) + 1;
values = zeros(n, numel(names));
for k = 1:numel(active)
    column = names == active(k); i = 1; on = false;
    while i <= n
        if on, mean = onTime(k); else, mean = offTime(k); end
        len = max(1, round(-log(rand)*mean*100));
        values(i:min(n, i + len - 1), column) = on;
        i = i + len; on = ~on;
    end
end
mdl = "LionDriverAuthority"; load_system(mdl);
in = Simulink.SimulationInput(mdl);
in = in.setVariable("scenario", struct("time", (0:n-1)'/100, "signals", struct("values", values, "dimensions", numel(names))), "Workspace", mdl);
in = in.setVariable("liveView", 0, "Workspace", mdl);
in = in.setBlockParameter(mdl + "/Toyota authority", "PandaChecks", string(matlab.lang.OnOffSwitchState(panda)));
in = in.setModelParameter("StopTime", string(duration), "EnablePacing", "off");
out = sim(in);
t = array2table(values, "VariableNames", names);
t.state = double(out.yout{1}.Values.Data(:));
t.siren = double(out.yout{3}.Values.Data(:));
t.last = string(out.yout{2}.Values.Data(:));
writetable(t, file);
end
