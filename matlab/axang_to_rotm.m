function R = axang_to_rotm(axis, angle)
%AXANG_TO_ROTM  Rodrigues formula (axis need not be normalised).
k = axis(:) / norm(axis);
K = [0 -k(3) k(2); k(3) 0 -k(1); -k(2) k(1) 0];
R = eye(3) + sin(angle)*K + (1-cos(angle))*(K*K);
end
