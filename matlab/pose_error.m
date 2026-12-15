function [dp, dang] = pose_error(T1, T2)
%POSE_ERROR  Position error (m) and rotation error (rad) between two poses.
%   The angle uses atan2(|skew part|, trace part), accurate for tiny angles.
dp = norm(T1(1:3,4) - T2(1:3,4));
Rr = T1(1:3,1:3).' * T2(1:3,1:3);
v = [Rr(3,2) - Rr(2,3); Rr(1,3) - Rr(3,1); Rr(2,1) - Rr(1,2)];
dang = atan2(norm(v)/2, (trace(Rr) - 1)/2);
end
