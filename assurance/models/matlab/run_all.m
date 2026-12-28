% Runs the SWSR-102 tests, the comparison with the current C formula, and the state diagrams.
root = fileparts(mfilename("fullpath"));
addpath(fullfile(root, "src"));
outDir = fullfile(root, "results");
records = fullfile(root, "..", "..", "05-software", "state-machines");
results = runtests(fullfile(root, "tests"));
disp(table(results));
fprintf("COUNTS total=%d passed=%d failed=%d skipped=%d\n", numel(results), nnz([results.Passed]), nnz([results.Failed]), nnz([results.Incomplete] & ~[results.Failed]));
disp(compareWithCurrentCode(outDir));
safetyMode = struct("SILENT", [-0.5 3.9], "any", [5.4 2.6], "m", [1.4 0.2], "NOOUTPUT", [5.6 -2.2], ...
    "ELM327", [2.2 -4.2], "TOYOTA", [-2.2 -3.6], "OTHER_CAR", [-5.6 -0.8]);
for name = ["sm-toy-auth", "sm-selfdrived", "sm-safety-mode"]
    places = struct();
    if name == "sm-safety-mode", places = safetyMode; end
    m = drawStateMachine(fullfile(records, name + ".yaml"), fullfile(outDir, name), places);
    fprintf("%s: %d states, %d transitions, %d not implemented\n", m.machine, numel(m.states), numel(m.transitions), nnz(~[m.transitions.implemented]));
end
