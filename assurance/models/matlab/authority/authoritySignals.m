function [names, labels] = authoritySignals()
%AUTHORITYSIGNALS The model's 16 inputs, in order, with the label each switch shows.
list = [
    "cruiseOn",        "Driver: cancels cruise"
    "mainOff",         "Driver: cruise main switch off"
    "brake",           "Driver: brake pressed"
    "standing",        "Car: standing still"
    "notEngaged",      "Computer: openpilot not engaged"
    "heartbeatLost",   "Fault: computer heartbeat lost"
    "steerStops",      "Fault: steering commands stop"
    "accelStops",      "Fault: speed commands stop"
    "cruiseMsgLost",   "Fault: cruise message lost"
    "wheelMsgBad",     "Fault: wheel-speed message bad"
    "steerFlood",      "Fault: twice the steering commands"
    "steerRefused",    "Fault: steering command over its limit"
    "modeReset",       "Panda: safety mode set again"
    "driverOverride",  "Driver: turns the wheel hard"
    "platformFault",   "Fault: panda hardware fault"
    "plannedOn",       "WHAT IF: planned protections on"];
names = list(:, 1)';
labels = list(:, 2)';
end
