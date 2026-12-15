function r = rotm_to_axang(R)
%ROTM_TO_AXANG  Rotation matrix -> Webots SFRotation [x y z angle].
%   Robust for angles near 0 and pi.
c = (trace(R) - 1) / 2;
c = max(-1, min(1, c));
ang = acos(c);
if ang < 1e-9
    r = [0 0 1 0];
    return
end
if pi - ang < 1e-5
    % near 180 deg: axis from the diagonal of (R + I)/2
    B = (R + eye(3)) / 2;
    [~, i] = max(diag(B));
    k = B(:, i) / sqrt(max(B(i, i), eps));
    k = k / norm(k);
    r = [k.' ang];
    return
end
k = [R(3,2) - R(2,3); R(1,3) - R(3,1); R(2,1) - R(1,2)] / (2*sin(ang));
r = [k.'/norm(k) ang];
end
