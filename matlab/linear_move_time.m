function T = linear_move_time(T0, T1, v)
%LINEAR_MOVE_TIME  Duration of a straight-line (MoveL) quintic move at speed v.
L = norm(T1(1:3,4) - T0(1:3,4));
T = max(15/8 * L / v, 0.3);
T = ceil(T / 0.016) * 0.016;
end
