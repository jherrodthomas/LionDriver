classdef ToyotaAuthority < matlab.System
    % Toyota steering authority, SM-TOY-AUTH, reference build, one step per 10 ms safety task.
    %
    % A MODEL written from LionDriver's record sm-toy-auth.yaml (cab6057ef) and, where the
    % record is silent, from opendbc f23b4fa1. It is not the C code that runs in the car.
    %
    % Simplifications: every received message arrives once per 10 ms step, so times are good
    % to about one step. T6 is left out because T6a always acts first. T12 to T15 are left
    % out: the record gives them no limits. T9, T10d and T10e are not implemented in
    % LionDriver; they act only when the input plannedOn is set. The siren follows SWSR-516 for the
    % heartbeat and missing commands only; its EPS-fault trigger is not modelled.

    properties (Nontunable)
        PandaChecks (1,1) logical = true    % T6a and T10a, which live in panda main.c
    end

    properties (Access = private)
        Now; Step; Allowed; Pending; PendingSince; Last
        CruisePrev; SeenOff; MainOn; MismatchSince; Brake; BrakePrev; Moving
        CruiseMsgAt; WheelMsgOk; Engaged; HeartbeatAt; MismatchCount
        SteerAt; AccelAt; AllowedAtLastTask; ResetPrev
        Msgs; MsgsPrev; Rejected; WindowAt; RejectAt; RateBlock; SirenUntil
    end

    properties (Constant, Access = private)
        CruiseTimeout = 5*30303     % us: 5 periods of 0x1D2 (33 Hz), WP-W-09 CD-03
        MainTolerance = 150000      % us: T10c
        EngageWindow = 1000000      % us: T1b, T1c
        HeartbeatTimeout = 300000   % us: T10a
        MismatchTasks = 30          % T6a
        MismatchSirenTasks = 50     % SWSR-516b, 0.5 s
        SteerTimeout = 50000        % us: T10b, 0x2E4
        AccelTimeout = 100000       % us: T10b, 0x343
        RateWindow = 250000         % us: T11
        SteerBudget = 36            % ceil(100 Hz * 0.25 s * 1.2) + 1 + burst 5
        SirenTime = 3000000         % us
    end

    methods (Access = protected)
        function resetImpl(obj)
            obj.Now = -10000; obj.Step = -1; obj.ResetPrev = false;
            obj.Engaged = false; obj.HeartbeatAt = 0;
            obj.Last = AuthorityTransition.none;
            obj.setMode();
        end

        function [state, last, siren] = stepImpl(obj, u)
            obj.Now = obj.Now + 10000; obj.Step = obj.Step + 1;
            u = logical(u);
            in = struct("cruiseOn", u(1), "mainOff", u(2), "brake", u(3), "standing", u(4), "notEngaged", u(5), ...
                "heartbeatLost", u(6), "steerStops", u(7), "accelStops", u(8), "cruiseMsgLost", u(9), "wheelMsgBad", u(10), ...
                "steerFlood", u(11), "steerRefused", u(12), "modeReset", u(13), "driverOverride", u(14), ...
                "platformFault", u(15), "plannedOn", u(16));
            if ~in.heartbeatLost
                obj.Engaged = ~in.notEngaged;
                obj.HeartbeatAt = obj.Now;
            end
            if in.modeReset && ~obj.ResetPrev
                obj.setMode();
                obj.Last = AuthorityTransition.T7;
            else
                obj.receive(in);
                obj.transmit(in);
                obj.safetyTask(in);
            end
            obj.ResetPrev = in.modeReset;
            if obj.Allowed
                state = AuthorityState.ALLOWED;
            elseif obj.Pending
                state = AuthorityState.ENGAGE_PENDING;
            else
                state = AuthorityState.NOT_ALLOWED;
            end
            last = obj.Last;
            siren = obj.Now < obj.SirenUntil;
        end

        function receive(obj, in)
            % Wheel speeds 0x0AA
            obj.WheelMsgOk = ~in.wheelMsgBad;
            if obj.WheelMsgOk, obj.Moving = ~in.standing; else, obj.clear("T4", false); end
            obj.brakeCheck();
            % Cruise main switch 0x1D3
            obj.MainOn = ~in.mainOff;
            obj.mainCheck(false);
            obj.brakeCheck();
            % Brake 0x226
            obj.Brake = in.brake;
            obj.brakeCheck();
            % Cruise state 0x1D2
            if ~in.cruiseMsgLost
                obj.CruiseMsgAt = obj.Now;
                rising = in.cruiseOn && ~obj.CruisePrev;
                if ~in.cruiseOn
                    obj.clear("T2", true);
                    obj.SeenOff = true;
                elseif rising
                    if ~(obj.messagesOk() && ~obj.rateBlocked() && obj.SeenOff && obj.MainOn)
                        obj.Last = AuthorityTransition.T8;
                    elseif obj.Engaged
                        obj.Allowed = true; obj.Last = AuthorityTransition.T1;
                    else
                        obj.Pending = true; obj.PendingSince = obj.Now; obj.Last = AuthorityTransition.T1a;
                    end
                end
                obj.CruisePrev = in.cruiseOn;
                obj.mainCheck(true);
                obj.brakeCheck();
            end
        end

        function transmit(obj, in)
            % Steering 0x2E4 at 100 Hz with its rate budget; speed 0x343 at 33 Hz
            frames = (1 + in.steerFlood) * ~in.steerStops;
            for k = 1:frames
                elapsed = obj.Now - obj.WindowAt;
                if elapsed >= obj.RateWindow/2
                    if elapsed >= obj.RateWindow, obj.MsgsPrev = 0; else, obj.MsgsPrev = obj.Msgs; end
                    obj.Msgs = 0; obj.Rejected = 0; obj.WindowAt = obj.Now;
                end
                if obj.Msgs + obj.MsgsPrev >= obj.SteerBudget
                    obj.Rejected = obj.Rejected + 1;
                    obj.RejectAt = obj.Now;
                    if obj.Allowed && obj.Rejected >= 3
                        obj.clear("T11", false);
                        obj.RateBlock = true;
                    end
                else
                    obj.Msgs = obj.Msgs + 1;
                    if ~in.steerRefused
                        obj.SteerAt = obj.Now;
                    elseif in.plannedOn
                        obj.clear("T9", false);
                    end
                end
            end
            if ~in.accelStops && mod(obj.Step, 3) == 0
                obj.AccelAt = obj.Now;
            end
        end

        function safetyTask(obj, in)
            if ~obj.messagesOk(), obj.clear("T5", true); end
            if obj.Pending
                if obj.Now - obj.PendingSince > obj.EngageWindow
                    obj.clear("T1c", true);
                elseif obj.Engaged
                    if obj.rateBlocked()
                        obj.clear("T1c", true);
                    else
                        obj.Pending = false; obj.Allowed = true; obj.Last = AuthorityTransition.T1b;
                    end
                end
            end
            if obj.Allowed && ~obj.AllowedAtLastTask     % supervision starts at the first task after the grant
                obj.SteerAt = obj.Now; obj.AccelAt = obj.Now;
            end
            if obj.Now - obj.SteerAt > obj.SteerTimeout || obj.Now - obj.AccelAt > obj.AccelTimeout
                if obj.Allowed, obj.startSiren(); end    % SWSR-516(b): missing command frames
                obj.clear("T10b", false);
            end
            obj.AllowedAtLastTask = obj.Allowed;
            if obj.PandaChecks, obj.pandaChecks(); end
            if in.plannedOn && in.platformFault, obj.clear("T10d", false); end
            if in.plannedOn && in.driverOverride, obj.clear("T10e", false); end
        end

        function pandaChecks(obj)
            % SWSR-516b: an episode starts at the first "not engaged" heartbeat while authority is granted. It ends
            % when the heartbeat says engaged, or when cruise drops after authority is gone.
            if obj.Engaged || (~obj.Allowed && (obj.MismatchCount == 0 || ~obj.CruisePrev))
                obj.MismatchCount = 0;
            elseif obj.MismatchCount <= obj.MismatchSirenTasks
                obj.MismatchCount = obj.MismatchCount + 1;
            end
            heartbeatLost = obj.Now - obj.HeartbeatAt > obj.HeartbeatTimeout;
            if (heartbeatLost && obj.Allowed) || obj.MismatchCount == obj.MismatchSirenTasks, obj.startSiren(); end
            if heartbeatLost, obj.clear("T10a", false); end
            if obj.MismatchCount >= obj.MismatchTasks, obj.clear("T6a", false); end
        end

        function startSiren(obj)
            obj.SirenUntil = obj.Now + obj.SirenTime;
        end

        function brakeCheck(obj)
            if obj.Brake && (~obj.BrakePrev || obj.Moving), obj.clear("T3", true); end
            obj.BrakePrev = obj.Brake;
        end

        function mainCheck(obj, fromCruise)
            if ~(obj.CruisePrev && ~obj.MainOn)
                obj.MismatchSince = -1;
            elseif obj.MismatchSince < 0
                obj.MismatchSince = obj.Now;
                if fromCruise, obj.clear("T10c", true); end
            elseif obj.Now - obj.MismatchSince > obj.MainTolerance
                obj.clear("T10c", true);
            end
        end

        function ok = messagesOk(obj)
            ok = obj.WheelMsgOk && obj.CruiseMsgAt >= 0 && obj.Now - obj.CruiseMsgAt <= obj.CruiseTimeout;
        end

        function blocked = rateBlocked(obj)
            if obj.RateBlock && obj.Now - obj.RejectAt >= obj.RateWindow, obj.RateBlock = false; end
            blocked = obj.RateBlock;
        end

        function clear(obj, id, closesWindow)
            % Take authority away, or close the engagement window, and note why.
            if obj.Allowed
                obj.Allowed = false; obj.Last = AuthorityTransition.(id);
            elseif obj.Pending && closesWindow
                obj.Last = AuthorityTransition.T1c;
            end
            if closesWindow, obj.Pending = false; end
        end

        function setMode(obj)
            obj.Allowed = false; obj.Pending = false; obj.PendingSince = 0;
            obj.CruisePrev = false; obj.SeenOff = false; obj.MainOn = false; obj.MismatchSince = -1;
            obj.Brake = false; obj.BrakePrev = false; obj.Moving = false;
            obj.CruiseMsgAt = -1; obj.WheelMsgOk = false; obj.MismatchCount = 0;
            obj.SteerAt = 0; obj.AccelAt = 0; obj.AllowedAtLastTask = false;
            obj.Msgs = 0; obj.MsgsPrev = 0; obj.Rejected = 0; obj.WindowAt = 0; obj.RejectAt = 0; obj.RateBlock = false;
            obj.SirenUntil = -1;
        end

        function n = getNumInputsImpl(~), n = 1; end
        function n = getNumOutputsImpl(~), n = 3; end
        function varargout = getOutputSizeImpl(~), varargout = {1, 1, 1}; end
        function varargout = getOutputDataTypeImpl(~), varargout = {"AuthorityState", "AuthorityTransition", "logical"}; end
        function varargout = isOutputComplexImpl(~), varargout = {false, false, false}; end
        function varargout = isOutputFixedSizeImpl(~), varargout = {true, true, true}; end
        function s = getSampleTimeImpl(obj), s = createSampleTime(obj, "Type", "Discrete", "SampleTime", 0.01); end
        function name = getInputNamesImpl(~), name = "inputs"; end
        function [a, b, c] = getOutputNamesImpl(~), a = 'state'; b = 'last transition'; c = 'siren'; end
        function icon = getIconImpl(~), icon = "SM-TOY-AUTH"; end
    end
end
