function m = readStateMachine(file)
%READSTATEMACHINE Reads a LionDriver state-machine record (one transition per line).

lines = readlines(file);
one = @(key) strip(string(regexp(join(lines, newline), "(?m)^" + key + ":\s*(.+)$", "tokens", "once", "dotexceptnewline")));
m.machine = one("machine");
m.title = one("title");
m.initial = one("initial");
m.states = strip(split(strip(strip(one("states"), "left", "["), "right", "]"), ","))';
rows = lines(~cellfun(@isempty, regexp(lines, "^\s*- \{id:", "once")));
m.transitions = struct("id", {}, "from", {}, "to", {}, "event", {}, "guard", {}, "build", {}, "implemented", {});
for k = 1:numel(rows)
    code = pick(rows(k), "code");
    guard = pick(rows(k), "guard");
    row = regexprep(rows(k), "(guard|action|gap|code): ""[^""]*""", "");
    m.transitions(k) = struct("id", pick(row, "id"), "from", split(pick(row, "from"), ", ")', "to", pick(row, "to"), ...
        "event", pick(row, "event"), "guard", guard, "build", pick(row, "build"), "implemented", ~startsWith(code, "not implemented"));
end
expected = nnz(startsWith(strip(lines), "- {id:"));
known = [m.states, "any", "same", "m"];
if isempty(rows) || numel(rows) ~= expected || ~all(ismember([m.transitions.from, m.transitions.to], known))
    error("liondriver:badRecord", "%s was not read completely.", file);
end
end

function value = pick(row, key)
found = regexp(row, "[{ ]" + key + ": (""[^""]*""|[^,}]+)", "tokens", "once");
if isempty(found)
    error("liondriver:badRecord", "No %s in: %s", key, row);
end
value = strip(strip(string(found)), """");
end
