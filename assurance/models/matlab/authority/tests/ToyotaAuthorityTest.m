classdef ToyotaAuthorityTest < matlab.unittest.TestCase
    % Runs LionDriverAuthority.slx and checks each transition against sm-toy-auth.yaml.
    % It checks a model of the record, not the C code that runs in the car.
    % Limits come from the record. One 10 ms step of lateness is allowed, plus one for rounding.

    methods (TestClassSetup)
        function addModel(~)
            addpath(fileparts(fileparts(mfilename("fullpath"))));
        end
    end

    methods (Test)
        function T1_grantsOnCruiseEdge(t)
            r = runScenario(2, "cruiseOn", [1 Inf]);
            t.stateAt(r, 0.99, "NOT_ALLOWED"); t.changes(r, 1, "ALLOWED", "T1");
        end
        function T1a_T1b_waitsThenGrants(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "notEngaged", [0 1.5]);
            t.changes(r, 1, "ENGAGE_PENDING", "T1a"); t.changes(r, 1.5, "ALLOWED", "T1b");
        end
        function T1b_exactlyOneSecondStillCounts(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "notEngaged", [0 2]);
            t.changes(r, 2, "ALLOWED", "T1b");
        end
        function T1c_afterOneSecond(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "notEngaged", [0 2.05]);
            t.changes(r, 2.01, "NOT_ALLOWED", "T1c"); t.stateAt(r, 4, "NOT_ALLOWED");
        end
        function T1c_cruiseCancelled(t)
            r = runScenario(3, "cruiseOn", [1 1.3], "notEngaged", [0 1.5]);
            t.changes(r, 1.3, "NOT_ALLOWED", "T1c"); t.stateAt(r, 3, "NOT_ALLOWED");
        end
        function T1c_brake(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "notEngaged", [0 1.5], "brake", [1.3 1.4]);
            t.changes(r, 1.3, "NOT_ALLOWED", "T1c"); t.stateAt(r, 3, "NOT_ALLOWED");
        end
        function T1c_badMessage(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "notEngaged", [0 1.5], "wheelMsgBad", [1.3 1.4]);
            t.changes(r, 1.3, "NOT_ALLOWED", "T1c"); t.stateAt(r, 3, "NOT_ALLOWED");
        end
        function T1c_mainOff(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "notEngaged", [0 Inf], "mainOff", [1.3 Inf]);
            t.changesWithin(r, 1.3, 0.15, "NOT_ALLOWED", "T1c");
        end
        function T8_mainOffAtEdge(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "mainOff", [0 1.5]);
            t.refused(r, 1); t.stateAt(r, 3, "NOT_ALLOWED");
        end
        function T8_mainOffOpensNoWindow(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "mainOff", [0 1.02], "notEngaged", [0 1.1]);
            t.refused(r, 1); t.verifyFalse(any(r.state ~= AuthorityState.NOT_ALLOWED));
        end
        function T8_badMessageAtEdge(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "wheelMsgBad", [0.9 1.1]);
            t.refused(r, 1); t.stateAt(r, 3, "NOT_ALLOWED");
        end
        function T8_cruiseHeldFromStart(t)
            r = runScenario(3, "cruiseOn", [0 Inf]);
            t.verifyFalse(any(r.state ~= AuthorityState.NOT_ALLOWED));
        end
        function T2_cruiseCancelled(t)
            r = runScenario(4, "cruiseOn", [1 3]);
            t.changes(r, 3, "NOT_ALLOWED", "T2");
        end
        function T3_brakeWhileMoving(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "brake", [3 3.2]);
            t.changes(r, 3, "NOT_ALLOWED", "T3"); t.stateAt(r, 4, "NOT_ALLOWED");
        end
        function T3_brakeRisingWhileStanding(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "standing", [0 Inf], "brake", [3 3.2]);
            t.changes(r, 3, "NOT_ALLOWED", "T3");
        end
        function T3_heldBrakeActsOnceMoving(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "standing", [0 3], "brake", [0.5 Inf]);
            t.stateAt(r, 2.99, "ALLOWED"); t.changes(r, 3, "NOT_ALLOWED", "T3");
        end
        function T4_badMessage(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "wheelMsgBad", [3 3.05]);
            t.changes(r, 3, "NOT_ALLOWED", "T4"); t.stateAt(r, 4, "NOT_ALLOWED");
        end
        function T5_messageLost(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "cruiseMsgLost", [3 Inf]);
            t.changesWithin(r, 2.99, 5/33, "NOT_ALLOWED", "T5");
        end
        function T5_shortGapIsTolerated(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "cruiseMsgLost", [3 3.14]);
            t.stateAt(r, 4, "ALLOWED");
        end
        function T6a_notEngaged(t)
            r = runScenario(8, "cruiseOn", [1 Inf], "notEngaged", [3 Inf]);
            t.changesWithin(r, 2.99, 0.3, "NOT_ALLOWED", "T6a");
            t.sirenRuns(r, 3.5);
        end
        function T6a_noSirenWhenCruiseEnds(t)
            r = runScenario(5, "cruiseOn", [1 3.4], "notEngaged", [3 Inf]);
            t.stateAt(r, 3.35, "NOT_ALLOWED"); t.verifyFalse(any(r.siren));
        end
        function T6a_shortDropIsTolerated(t)
            r = runScenario(5, "cruiseOn", [1 Inf], "notEngaged", [3 3.28]);
            t.stateAt(r, 5, "ALLOWED");
        end
        function T7_modeResetNeedsNewEdge(t)
            r = runScenario(6, "cruiseOn", [1 4; 4.5 Inf], "modeReset", [3 3.1]);
            t.changes(r, 3, "NOT_ALLOWED", "T7");
            t.stateAt(r, 4.4, "NOT_ALLOWED"); t.changes(r, 4.5, "ALLOWED", "T1");
        end
        function T10a_heartbeatLost(t)
            r = runScenario(8, "cruiseOn", [1 Inf], "heartbeatLost", [3 Inf]);
            t.changesWithin(r, 2.99, 0.3, "NOT_ALLOWED", "T10a");
            t.sirenRuns(r, 3.3);
        end
        function T10b_steeringCommandsStop(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "steerStops", [3 Inf]);
            t.changesWithin(r, 2.99, 0.05, "NOT_ALLOWED", "T10b");
        end
        function T10b_soundsSiren(t)
            r = runScenario(7, "cruiseOn", [1 Inf], "steerStops", [3 Inf]);
            t.sirenRuns(r, 3.05);
        end
        function siren_silentOnBrake(t)
            r = runScenario(5, "cruiseOn", [1 Inf], "brake", [3 3.2]);
            t.verifyFalse(any(r.siren));
        end
        function siren_cruiseStaysOnAfterDisengaging(t)
            % SWSR-516b: the brake took authority first, but cruise is still active 0.5 s after "not engaged"
            r = runScenario(8, "cruiseOn", [1 Inf], "notEngaged", [3 Inf], "brake", [3.1 3.2]);
            t.changes(r, 3.1, "NOT_ALLOWED", "T3"); t.sirenRuns(r, 3.5);
        end
        function T10b_speedCommandsStop(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "accelStops", [3 Inf]);
            i = t.leavesAllowed(r, "T10b");
            t.verifyGreaterThan(r.time(i), 2.97 + 0.1 - 1e-6); t.verifyLessThan(r.time(i), 3 + 0.1 + 0.02);
        end
        function T10b_startsAtTheGrant(t)
            r = runScenario(3, "cruiseOn", [1 Inf], "steerStops", [0 Inf]);
            t.stateAt(r, 1.05, "ALLOWED"); t.changesWithin(r, 1, 0.05, "NOT_ALLOWED", "T10b");
        end
        function T10b_refusedCommandsDoNotCount(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "steerRefused", [3 Inf]);
            t.changesWithin(r, 2.99, 0.05, "NOT_ALLOWED", "T10b");
        end
        function T10c_mainSwitchedOff(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "mainOff", [3 Inf]);
            t.changesWithin(r, 3, 0.15, "NOT_ALLOWED", "T10c");
        end
        function T10c_shortDropIsTolerated(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "mainOff", [3 3.15]);
            t.stateAt(r, 4, "ALLOWED");
        end
        function T11_floodRevokesAndBlocks(t)
            r = runScenario(5, "cruiseOn", [1 3.5; 3.55 3.7; 4 Inf], "steerFlood", [3 3.4]);
            i = t.leavesAllowed(r, "T11");
            t.verifyLessThanOrEqual(r.time(i), 3.25);
            t.refused(r, 3.55); t.stateAt(r, 3.69, "NOT_ALLOWED");
            t.changes(r, 4, "ALLOWED", "T1");
        end
        function T11_normalRateIsAccepted(t)
            r = runScenario(20, "cruiseOn", [1 Inf]);
            t.verifyEqual(unique(r.last(r.time >= 1)), AuthorityTransition.T1);
        end
        function notImplemented_keepsAuthority(t)
            % T9, T10d and T10e are "not implemented" in the record: authority is kept today
            r = runScenario(6, "cruiseOn", [1 Inf], "steerRefused", [2 2.03], "platformFault", [3 4], "driverOverride", [4 5]);
            t.stateAt(r, 1, "ALLOWED"); t.verifyTrue(all(r.state(r.time >= 1) == AuthorityState.ALLOWED));
        end
        function planned_T9(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "steerRefused", [3 Inf], "plannedOn", [0 Inf]);
            t.changes(r, 3, "NOT_ALLOWED", "T9");
        end
        function planned_T10d(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "platformFault", [3 Inf], "plannedOn", [0 Inf]);
            t.changes(r, 3, "NOT_ALLOWED", "T10d");
        end
        function planned_T10e(t)
            r = runScenario(4, "cruiseOn", [1 Inf], "driverOverride", [3 Inf], "plannedOn", [0 Inf]);
            t.changes(r, 3, "NOT_ALLOWED", "T10e");
        end
    end

    methods (Access = private)
        function i = at(~, r, time), [~, i] = min(abs(r.time - time)); end
        function stateAt(t, r, time, state)
            t.verifyEqual(string(r.state(t.at(r, time))), state, "state at " + time + " s");
        end
        function changes(t, r, time, state, id)
            i = t.at(r, time);
            t.verifyEqual([string(r.state(i)), string(r.last(i))], [state, id], "at " + time + " s");
            t.verifyNotEqual(string(r.state(i - 1)), state, "already " + state + " before " + time + " s");
        end
        function changesWithin(t, r, from, limit, state, id)
            i = find(r.time > from + 1e-6 & string(r.state) == state, 1);
            t.assertNotEmpty(i, "never became " + state);
            t.verifyEqual(string(r.last(i)), id);
            t.verifyGreaterThan(r.time(i) - from, limit - 1e-6);
            t.verifyLessThan(r.time(i) - from, limit + 0.02 + 1e-6);
        end
        function i = leavesAllowed(t, r, id)
            i = find(diff(double(r.state == AuthorityState.ALLOWED)) == -1, 1) + 1;
            t.assertNotEmpty(i, "authority was never taken away");
            t.verifyEqual(string(r.last(i)), id);
        end
        function refused(t, r, time)
            i = t.at(r, time);
            t.verifyEqual([string(r.state(i)), string(r.last(i))], ["NOT_ALLOWED", "T8"], "at " + time + " s");
        end
        function sirenRuns(t, r, from)
            on = r.time(r.siren);
            t.assertNotEmpty(on, "siren never sounded");
            t.verifyEqual(on(1), from, "AbsTol", 0.02); t.verifyEqual(on(end) - on(1), 3, "AbsTol", 0.02);
        end
    end
end
