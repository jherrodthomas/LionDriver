function build_model()
%BUILD_MODEL Creates LionDriverAuthority.slx, the runnable Toyota authority state machine.
here = fileparts(mfilename("fullpath"));
addpath(here);
mdl = 'LionDriverAuthority';
file = fullfile(here, [mdl '.slx']);
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl); load_system(mdl);
load_system('simulink'); load_system('simulink_hmi_blocks');
[names, labels] = authoritySignals();
n = numel(names);

ws = get_param(mdl, 'ModelWorkspace');
assignin(ws, 'scenario', makeScenario(2, "cruiseOn", [1 Inf]));
assignin(ws, 'liveView', 1);
set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', '0.01', 'StopTime', 'inf', ...
    'EnablePacing', 'on', 'PacingRate', '1', 'SaveOutput', 'on', 'SaveFormat', 'Dataset', 'SaveTime', 'on', ...
    'SignalLogging', 'off', 'PreLoadFcn', 'addpath(fileparts(get_param(bdroot, ''FileName'')));');

add_block('simulink/Signal Routing/Mux', [mdl '/Switches'], 'Inputs', num2str(n), 'Position', [430 60 436 60 + 40*n]);
for k = 1:n
    y = 60 + 40*(k - 1);
    name = char(names(k));
    add_block('simulink/Sources/Constant', [mdl '/' name], 'Value', '0', 'SampleTime', '0.01', 'Position', [340 y + 8 370 y + 32], 'ShowName', 'off');
    add_line(mdl, [name '/1'], ['Switches/' num2str(k)]);
    box = [mdl '/Switch ' name];
    add_block('simulink_hmi_blocks/Check Box', box, 'Position', [40 y + 5 310 y + 35]);
    source = Simulink.HMI.ParamSourceInfo;
    source.BlockPath = Simulink.BlockPath([mdl '/' name]);
    source.ParamName = 'Value';
    set_param(box, 'Binding', source, 'Label', char(labels(k)), 'LabelPosition', 'Hide');
end
add_block('simulink/Sources/From Workspace', [mdl '/Scripted scenario'], 'VariableName', 'scenario', 'SampleTime', '0.01', ...
    'Interpolate', 'off', 'OutputAfterFinalValue', 'Holding final value', 'Position', [400 740 520 780]);
add_block('simulink/Logic and Bit Operations/Logical Operator', [mdl '/Switch flips scenario'], 'Operator', 'XOR', 'Position', [560 360 600 400]);
add_block('simulink/User-Defined Functions/MATLAB System', [mdl '/Toyota authority'], 'System', 'ToyotaAuthority', 'Position', [670 320 930 440]);
set_param([mdl '/Toyota authority'], 'SimulateUsing', 'Interpreted execution');
add_block('simulink/User-Defined Functions/MATLAB System', [mdl '/Live diagram'], 'System', 'AuthorityLiveView', 'Position', [1030 480 1250 600]);
set_param([mdl '/Live diagram'], 'SimulateUsing', 'Interpreted execution', 'Enabled', 'liveView');
add_block('simulink/Sources/Digital Clock', [mdl '/Time'], 'SampleTime', '0.01', 'Position', [960 575 1000 595]);
add_block('simulink/Sinks/Display', [mdl '/State now'], 'Position', [1010 200 1170 235]);
add_block('simulink/Sinks/Display', [mdl '/Last transition'], 'Position', [1010 280 1170 315]);
add_block('simulink/Sinks/Scope', [mdl '/History'], 'NumInputPorts', '2', 'Position', [1010 370 1060 420]);
out = ["state", "lastTransition", "siren"];
for k = 1:3
    add_block('simulink/Sinks/Out1', [mdl '/' char(out(k))], 'Position', [1240 210 + 80*(k - 1) 1270 224 + 80*(k - 1)]);
    add_line(mdl, ['Toyota authority/' num2str(k)], [char(out(k)) '/1'], 'autorouting', 'smart');
    add_line(mdl, ['Toyota authority/' num2str(k)], ['Live diagram/' num2str(k)], 'autorouting', 'smart');
end
add_line(mdl, 'Time/1', 'Live diagram/4', 'autorouting', 'smart');
add_line(mdl, 'Switches/1', 'Switch flips scenario/1', 'autorouting', 'smart');
add_line(mdl, 'Scripted scenario/1', 'Switch flips scenario/2', 'autorouting', 'smart');
add_line(mdl, 'Switch flips scenario/1', 'Toyota authority/1', 'autorouting', 'smart');
add_line(mdl, 'Toyota authority/1', 'State now/1', 'autorouting', 'smart');
add_line(mdl, 'Toyota authority/2', 'Last transition/1', 'autorouting', 'smart');
add_line(mdl, 'Toyota authority/1', 'History/1', 'autorouting', 'smart');
add_line(mdl, 'Toyota authority/3', 'History/2', 'autorouting', 'smart');
note = Simulink.Annotation(mdl, sprintf(['LionDriver steering authority (SM-TOY-AUTH)\n' ...
    'Press Run, then click the switches. Cruise comes on by itself at 1 s. Tick "cancels cruise", then untick it, to set cruise again.\n' ...
    'This is a model of the record. It is not the C code that runs in the car.']));
note.Position = [560 60];
note.FontSize = 14;
save_system(mdl, file);
close_system(mdl);
fprintf("Built %s\n", file);
end
