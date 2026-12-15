function [T, Tall] = irb_fk(q, P, Ttool)
%IRB_FK  Forward kinematics of the IRB 4600 with the DH table of IRB4600_PARAMS.
%   [T, Tall] = IRB_FK(q, P)        T = base -> flange (tool0), 4x4
%   [T, Tall] = IRB_FK(q, P, Ttool) T = base -> TCP  (flange * Ttool)
%   Tall(:,:,i) = base -> frame i (i = 1..6).
if nargin < 2 || isempty(P), P = irb4600_params(); end
q = q(:).';
T = eye(4);
Tall = zeros(4,4,6);
for i = 1:6
    T = T * dh_transform(P.DH(i,1), P.DH(i,2), P.DH(i,3), q(i) + P.DH(i,4));
    Tall(:,:,i) = T;
end
if nargin >= 3 && ~isempty(Ttool)
    T = T * Ttool;
end
end
