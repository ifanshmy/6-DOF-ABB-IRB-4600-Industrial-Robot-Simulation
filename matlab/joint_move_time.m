function T = joint_move_time(q0, q1, P)
%JOINT_MOVE_TIME  Shortest synchronised quintic duration for a joint move.
%   Peak velocity of a quintic = 15/8 * dq / T
%   Peak acceleration          = 10/sqrt(3) * dq / T^2
%   Every axis must stay below speed_override * vmax and amax.
dq = abs(q1(:).' - q0(:).');
v = P.speed_override * P.vmax;
a = P.amax;
Tv = 15/8 * dq ./ v;
Ta = sqrt(10/sqrt(3) * dq ./ a);
T = max([Tv Ta 0.4]);
T = ceil(T / 0.016) * 0.016;       % whole number of simulation steps
end
