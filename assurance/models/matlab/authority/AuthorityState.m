classdef AuthorityState < Simulink.IntEnumType
    % States of SM-TOY-AUTH: may LionDriver steer?
    enumeration
        NOT_ALLOWED(0)
        ENGAGE_PENDING(1)
        ALLOWED(2)
    end
end
