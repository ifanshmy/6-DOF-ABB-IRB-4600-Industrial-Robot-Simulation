function T = interp_pose(T0, T1, s)
%INTERP_POSE  Interpolate between two poses: linear position, SLERP-like
%   rotation (axis-angle of the relative rotation scaled by s).
p = (1-s)*T0(1:3,4) + s*T1(1:3,4);
Rrel = T0(1:3,1:3).' * T1(1:3,1:3);
r = rotm_to_axang(Rrel);
R = T0(1:3,1:3) * axang_to_rotm(r(1:3), s*r(4));
T = [R p; 0 0 0 1];
end
