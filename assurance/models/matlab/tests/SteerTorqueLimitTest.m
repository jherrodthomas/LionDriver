classdef SteerTorqueLimitTest < matlab.unittest.TestCase
    % Tests a MATLAB MODEL of the SWSR-102 rule, not the C code in the car.
    % Every table here is made up, except the real CD-22 test, which is skipped
    % until CD-22 exists.

    properties (TestParameter)
        shape = {'increasing', 'decreasing', 'valley', 'peak', 'zigzag'};
        handCase = struct( ...
            'increasingTakesLowSpeed',  struct('shape', 'increasing', 'low', 10, 'high', 20, 'limit', 450), ...
            'decreasingTakesHighSpeed', struct('shape', 'decreasing', 'low', 10, 'high', 20, 'limit', 500), ...
            'valleyTakesTheDipInside',  struct('shape', 'valley',     'low', 10, 'high', 20, 'limit', 300), ...
            'peakTakesTheLowerEnd',     struct('shape', 'peak',       'low', 10, 'high', 20, 'limit', 600), ...
            'zigzagTakesLowestOfTwoDips', struct('shape', 'zigzag',   'low', 8,  'high', 30, 'limit', 200));
        badTable = struct( ...
            'repeatedSpeed', struct('speed', [5 5 30],  'torque', [1 2 3],       'id', 'liondriver:badSpeeds'), ...
            'fallingSpeed',  struct('speed', [5 30 15], 'torque', [1 2 3],       'id', 'liondriver:badSpeeds'), ...
            'aboveMaximum',  struct('speed', [5 15 30], 'torque', [1 1501 3],    'id', 'liondriver:badTorque'), ...
            'negative',      struct('speed', [5 15 30], 'torque', [1 -1 3],      'id', 'liondriver:badTorque'), ...
            'missingValue',  struct('speed', [5 15 30], 'torque', [1 NaN 3],     'id', 'liondriver:badTable'));
    end

    methods (TestClassSetup)
        function addSource(testCase)
            testCase.applyFixture(matlab.unittest.fixtures.PathFixture( ...
                fullfile(fileparts(fileparts(mfilename("fullpath"))), "src")));
        end
    end

    methods (Test, TestTags = {'req:SWSR-102'})
        function breakpointsEqualTheTable(testCase, shape)
            t = syntheticTables().(shape);
            for k = 1:numel(t.speed)
                testCase.verifyEqual(steerTorqueLimit(t, t.speed(k), t.speed(k)), t.torque(k), "AbsTol", 1e-9);
            end
        end

        function midpointsEqualTheTable(testCase, shape)
            t = syntheticTables().(shape);
            for k = 1:numel(t.speed) - 1
                middle = (t.speed(k) + t.speed(k + 1)) / 2;
                expected = (t.torque(k) + t.torque(k + 1)) / 2;
                testCase.verifyEqual(steerTorqueLimit(t, middle, middle), expected, "AbsTol", 1e-9);
            end
        end

        function uncertaintyMatchesValueWorkedOutByHand(testCase, handCase)
            t = syntheticTables().(handCase.shape);
            testCase.verifyEqual(steerTorqueLimit(t, handCase.low, handCase.high), handCase.limit, "AbsTol", 1e-9);
        end

        function uncertaintyNeverExceedsAnyPossibleSpeed(testCase, shape)
            % Independent check: step through every speed range on a fine grid.
            t = syntheticTables().(shape);
            grid = 0:0.05:40;
            table = zeros(size(grid));
            for k = 1:numel(grid)
                table(k) = lookUp(t, grid(k));
            end
            worst = 0;
            for low = 1:20:numel(grid)
                for high = low:20:numel(grid)
                    worst = max(worst, abs(steerTorqueLimit(t, grid(low), grid(high)) - min(table(low:high))));
                end
            end
            testCase.verifyLessThanOrEqual(worst, 1e-9);
        end

        function realTableCD22(testCase)
            [t, available] = cd22Table();
            testCase.assumeTrue(available, "CD-22 does not exist yet: it must be derived on the reference vehicle (TSR-102).");
            for k = 1:numel(t.speed)
                testCase.verifyEqual(steerTorqueLimit(t, t.speed(k), t.speed(k)), t.torque(k), "AbsTol", 1e-9);
            end
            for k = 1:numel(t.speed) - 1
                middle = (t.speed(k) + t.speed(k + 1)) / 2;
                testCase.verifyEqual(steerTorqueLimit(t, middle, middle), (t.torque(k) + t.torque(k + 1)) / 2, "AbsTol", 1e-9);
            end
        end
    end

    methods (Test)
        % Not in SWSR-102's acceptance text, so not tagged.
        function holdsEndValuesOutsideTheTable(testCase, shape)
            t = syntheticTables().(shape);
            testCase.verifyEqual(steerTorqueLimit(t, 0, 1), t.torque(1), "AbsTol", 1e-9);
            testCase.verifyEqual(steerTorqueLimit(t, 50, 60), t.torque(end), "AbsTol", 1e-9);
        end

        function refusesBadTables(testCase, badTable)
            t = struct("speed", badTable.speed, "torque", badTable.torque);
            testCase.verifyError(@() steerTorqueLimit(t, 10, 10), badTable.id);
        end

        function refusesUnusableSpeeds(testCase)
            t = syntheticTables().increasing;
            testCase.verifyError(@() steerTorqueLimit(t, NaN, 10), "MATLAB:validators:mustBeFinite");
            testCase.verifyError(@() steerTorqueLimit(t, 20, 10), "MATLAB:validators:mustBeGreaterThanOrEqual");
        end
    end
end

function y = lookUp(t, v)
% Straight-line lookup written out separately from the function under test.
if v <= t.speed(1)
    y = t.torque(1);
elseif v >= t.speed(end)
    y = t.torque(end);
else
    k = find(t.speed <= v, 1, "last");
    share = (v - t.speed(k)) / (t.speed(k + 1) - t.speed(k));
    y = t.torque(k) + share * (t.torque(k + 1) - t.torque(k));
end
end
