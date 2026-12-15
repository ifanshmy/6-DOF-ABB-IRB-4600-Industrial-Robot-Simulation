function [J, w] = irb_jacobian(q, P, Ttool)
%IRB_JACOBIAN  Geometric Jacobian (6x6) of the IRB 4600 in the base frame.
%   [J, w] = IRB_JACOBIAN(q, P, Ttool)
%   Column i = [ z_{i-1} x (p_e - o_{i-1}) ; z_{i-1} ]   (all joints revolute)
%   p_e is the flange origin, or the TCP if Ttool is given.
%   w = sqrt(det(J*J')) is Yoshikawa's manipulability (0 at a singularity).
if nargin < 2 || isempty(P), P = irb4600_params(); end
if nargin < 3, Ttool = []; end
[Te, Tall] = irb_fk(q, P, Ttool);
pe = Te(1:3,4);
J = zeros(6,6);
z = [0;0;1]; o = [0;0;0];
for i = 1:6
    J(:,i) = [cross(z, pe - o); z];
    z = Tall(1:3,3,i);
    o = Tall(1:3,4,i);
end
w = sqrt(max(0, det(J*J.')));
end
