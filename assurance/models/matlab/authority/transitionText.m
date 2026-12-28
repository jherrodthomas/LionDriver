function text = transitionText(id)
%TRANSITIONTEXT What a transition means, in plain words.
switch string(id)
    case "T1",   text = "Cruise set and openpilot engaged: steering allowed";
    case "T1a",  text = "Cruise set, waiting up to 1 s for openpilot to engage";
    case "T1b",  text = "openpilot engaged in time: steering allowed";
    case "T1c",  text = "The 1 s window closed without a grant";
    case "T8",   text = "Cruise was set, but the conditions are not met: refused";
    case "T2",   text = "Cruise cancelled";
    case "T3",   text = "Driver braked";
    case "T4",   text = "A bad message from the car";
    case "T5",   text = "A message from the car stopped arriving";
    case "T6a",  text = "openpilot not engaged for 0.3 s";
    case "T7",   text = "Safety mode set again: everything reset";
    case "T10a", text = "No computer heartbeat for more than 0.3 s";
    case "T10b", text = "No accepted steering or speed commands";
    case "T10c", text = "Cruise main switch off for more than 0.15 s";
    case "T11",  text = "Too many steering commands";
    case "T9",   text = "PLANNED, not in LionDriver: command over its limit";
    case "T10d", text = "PLANNED, not in LionDriver: hardware fault";
    case "T10e", text = "PLANNED, not in LionDriver: driver override";
    otherwise,   text = "Nothing has happened yet";
end
end
