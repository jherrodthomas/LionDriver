function r = runScenario(duration, varargin)
%RUNSCENARIO Runs the Simulink model once, at full speed and without the live diagram.
%   Returns r.time, r.state, r.last and r.siren. Inputs as in makeScenario.
mdl = "LionDriverAuthority";
load_system(mdl);
in = Simulink.SimulationInput(mdl);
in = in.setVariable("scenario", makeScenario(duration, varargin{:}), "Workspace", mdl);
in = in.setVariable("liveView", 0, "Workspace", mdl);
in = in.setModelParameter("StopTime", string(duration), "EnablePacing", "off");
out = sim(in);
get = @(k) out.yout{k}.Values.Data(:);
r = struct("time", out.yout{1}.Values.Time(:), "state", get(1), "last", get(2), "siren", get(3));
end
