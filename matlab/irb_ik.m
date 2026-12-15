function [q, ok, Qall, info] = irb_ik(T, P, qref, Ttool)
%IRB_IK  Closed-form inverse kinematics of the IRB 4600 (wrist partitioning).
%
%   [q, ok, Qall, info] = IRB_IK(T, P, qref)        T = desired flange pose
%   [q, ok, Qall, info] = IRB_IK(T, P, qref, Ttool) T = desired TCP pose
%
%   Method (Spong et al. 2020, Sec. 5.3, kinematic decoupling):
%     1. Wrist centre  p_w = p_6 - d6 * z_6
%     2. q1 from the projection of p_w on the base plane (front / back)
%     3. q2, q3 from the planar two-link problem shoulder -> elbow -> wrist
%        (upper arm a2, forearm L3 = sqrt(a3^2 + d4^2)), elbow up / down
%     4. R_3^6 = (R_0^3)' * R_0^6, solved for q4, q5, q6 (wrist flip / no flip)
%   That gives up to 8 solutions. The one inside the joint limits that is
%   closest to qref (weighted) is returned.
%
%   ok   = true if at least one valid solution exists
%   Qall = 8x6 matrix of all candidate solutions (NaN rows = unreachable)
%   info = struct with the wrist centre and validity flags.

if nargin < 2 || isempty(P), P = irb4600_params(); end
if nargin < 3 || isempty(qref), qref = zeros(1,6); end
if nargin >= 4 && ~isempty(Ttool)
    T = T / Ttool;                      % TCP pose -> flange pose
end

R06 = T(1:3,1:3);
p6  = T(1:3,4);
pw  = p6 - P.d6 * R06(:,3);             % wrist centre

a1 = P.a1; a2 = P.a2; d1 = P.d1; L3 = P.L3;
Qall = nan(8,6);
k = 0;
for shoulder = [1 -1]                   % 1 = front, -1 = back (q1 + pi)
    rho = hypot(pw(1), pw(2));
    q1 = atan2(pw(2), pw(1));
    if shoulder == -1
        q1 = wrap_to_pi(q1 + pi);
        r = -rho - a1;
    else
        r = rho - a1;
    end
    s = pw(3) - d1;
    D = (r^2 + s^2 - a2^2 - L3^2) / (2*a2*L3);
    for elbow = [1 -1]                  % 1 = elbow up (ABB normal), -1 = down
        if abs(D) > 1 + 1e-12
            k = k + 2;                  % both wrist solutions unreachable
            continue
        end
        D = max(-1, min(1, D));
        psi = -elbow * acos(D);          % angle between upper arm and L3 line
        q3 = -psi - P.gamma - P.delta;
        beta2 = atan2(s, r) - atan2(L3*sin(psi), a2 + L3*cos(psi));
        q2 = pi/2 + P.delta - beta2;
        q2 = wrap_to_pi(q2); q3 = wrap_to_pi(q3);

        % orientation of frame 3
        T03 = eye(4);
        qa = [q1 q2 q3];
        for i = 1:3
            T03 = T03 * dh_transform(P.DH(i,1), P.DH(i,2), P.DH(i,3), qa(i) + P.DH(i,4));
        end
        R36 = T03(1:3,1:3).' * R06;
        % R36 = Rz(t4) Rx(+pi/2) Rz(t5) Rx(-pi/2) Rz(t6):
        %   r13 = -c4 s5, r23 = -s4 s5, r33 = c5, r31 = s5 c6, r32 = -s5 s6
        for wrist = [1 -1]
            k = k + 1;
            s5 = wrist * hypot(R36(1,3), R36(2,3));
            t5 = atan2(s5, R36(3,3));
            if abs(s5) < 1e-9
                % wrist singularity (q5 = 0): R36 = Rz(t4 + t6), only the sum
                % is defined, so keep t4 = qref(4). (q5 = pi is outside the
                % joint limits of the IRB 4600 and is rejected below.)
                t4 = qref(4) + P.DH(4,4);
                t6 = atan2(R36(2,1), R36(1,1)) - t4;
            else
                t4 = atan2(-R36(2,3)/s5, -R36(1,3)/s5);
                t6 = atan2(-R36(3,2)/s5, R36(3,1)/s5);
            end
            q4 = t4 - P.DH(4,4);
            q5 = t5 - P.DH(5,4);
            q6 = t6 - P.DH(6,4);
            Qall(k,:) = [q1 q2 q3 q4 q5 q6];
        end
    end
end

% bring q4 and q6 (range +-400 deg) to the turn closest to qref
for k = 1:8
    if any(isnan(Qall(k,:))), continue, end
    for j = [4 6]
        Qall(k,j) = qref(j) + wrap_to_pi(Qall(k,j) - qref(j));
    end
end

valid = false(8,1);
for k = 1:8
    qk = Qall(k,:);
    if any(isnan(qk)), continue, end
    valid(k) = all(qk >= P.qmin - 1e-9) && all(qk <= P.qmax + 1e-9);
end

w = [2 2 1.5 1 1 0.6];                  % prefer moving wrist joints over base
cost = inf(8,1);
for k = find(valid).'
    cost(k) = sum(w .* (Qall(k,:) - qref).^2);
end
[c, kbest] = min(cost);
ok = isfinite(c);
if ok
    q = Qall(kbest,:);
else
    q = nan(1,6);
end
info.pw = pw;
info.valid = valid;
info.best = kbest;
end
