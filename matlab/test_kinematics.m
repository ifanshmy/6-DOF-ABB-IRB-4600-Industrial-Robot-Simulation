function results = test_kinematics()
%TEST_KINEMATICS  Self-checks of the kinematic model. Errors out on failure.
%   1. DH forward kinematics == joint-by-joint PROTO chain (1000 random q)
%   2. IK round trip  FK(IK(FK(q))) == FK(q)  (1000 random reachable q)
%   3. Geometric Jacobian == numerical derivative of FK
%   4. Every target of the four module cycles is reachable inside the limits
%   5. Robotics System Toolbox rigidBodyTree built from the same DH table
%      gives the same pose (only if the toolbox is installed)

P = irb4600_params();
rng(4600);
N = 1000;
results = struct();

% ---- 1. DH vs PROTO chain --------------------------------------------------
e1 = zeros(N,2);
for n = 1:N
    q = P.qmin + rand(1,6).*(P.qmax - P.qmin);
    [e1(n,1), e1(n,2)] = pose_error(irb_fk(q, P), irb_fk_proto(q, P));
end
results.fk_pos_err_max = max(e1(:,1));
results.fk_rot_err_max = max(e1(:,2));
% The PROTO writes the 120 deg flange rotation as 2.094399693899575 rad
% (exact 2*pi/3 = 2.094395102393195), a 4.6 microrad rounding in the model file.
assert(results.fk_pos_err_max < 1e-9 && results.fk_rot_err_max < 1e-5, ...
    'DH model does not match the Webots PROTO chain (%.3g m, %.3g rad)', ...
    results.fk_pos_err_max, results.fk_rot_err_max);
fprintf('[1] FK  DH vs PROTO chain : max %.2e m, %.2e rad  PASS\n', results.fk_pos_err_max, results.fk_rot_err_max);

% ---- 2. IK round trip ------------------------------------------------------
e2 = zeros(N,2); nsol = 0;
for n = 1:N
    q = P.qmin + rand(1,6).*(P.qmax - P.qmin);
    q([4 6]) = wrap_to_pi(q([4 6]));
    q(5) = sign(q(5) + eps) * max(abs(q(5)), 0.05);     % stay off the wrist singularity
    T = irb_fk(q, P);
    [qs, ok] = irb_ik(T, P, q);
    assert(ok, 'IK found no solution for a reachable pose');
    [e2(n,1), e2(n,2)] = pose_error(T, irb_fk(qs, P));
    nsol = nsol + (norm(qs - q) < 1e-6);
end
results.ik_pos_err_max = max(e2(:,1));
results.ik_rot_err_max = max(e2(:,2));
results.ik_same_branch = nsol / N;
assert(results.ik_pos_err_max < 1e-9 && results.ik_rot_err_max < 1e-8, 'IK round trip failed');
fprintf('[2] IK  round trip         : max %.2e m, %.2e rad, original branch recovered %.1f %%  PASS\n', ...
    results.ik_pos_err_max, results.ik_rot_err_max, 100*results.ik_same_branch);

% ---- 3. Jacobian vs numerical derivative ----------------------------------
q = deg2rad([20 15 -10 30 60 -40]);
J = irb_jacobian(q, P, P.T_flange_tcp);
h = 1e-7; Jn = zeros(6,6);
T0 = irb_fk(q, P, P.T_flange_tcp);
for i = 1:6
    dq = zeros(1,6); dq(i) = h;
    T1 = irb_fk(q + dq, P, P.T_flange_tcp);
    Jn(1:3,i) = (T1(1:3,4) - T0(1:3,4)) / h;
    dR = (T1(1:3,1:3) - T0(1:3,1:3)) / h * T0(1:3,1:3).';   % skew(omega)
    Jn(4:6,i) = [dR(3,2); dR(1,3); dR(2,1)];
end
results.jac_err = max(abs(J(:) - Jn(:)));
assert(results.jac_err < 1e-5, 'Jacobian mismatch');
fprintf('[3] Jacobian vs numeric    : max %.2e  PASS\n', results.jac_err);

% ---- 4. reachability of the program ---------------------------------------
L = cell_layout();
q = L.q_home;
for k = 1:4
    Tplace = L.T_pack_station * L.T_pack_slot{k};
    [segs, q] = plan_module_cycle(P, L, L.T_world_base, L.T_pick_module, Tplace, q, k);
    for s = segs
        if strcmp(s.type, 'linear')
            for tt = linspace(0, s.duration, 25)
                sample_segment(s, tt, q, P);   % errors if IK fails
            end
        end
    end
end
fprintf('[4] All 4 pick/place cycles reachable inside joint limits  PASS\n');

% ---- 5. Robotics System Toolbox cross-check -------------------------------
if exist('rigidBodyTree', 'class') || exist('rigidBodyTree', 'file')
    robot = rigidBodyTree('DataFormat', 'row');
    parent = robot.BaseName;
    for i = 1:6
        body = rigidBody(sprintf('link%d', i));
        jnt = rigidBodyJoint(sprintf('j%d', i), 'revolute');
        jnt.HomePosition = 0;
        setFixedTransform(jnt, P.DH(i,:) .* [1 1 1 0] + [0 0 0 0], 'dh');
        body.Joint = jnt;
        addBody(robot, body, parent);
        parent = body.Name;
    end
    e5 = 0;
    for n = 1:200
        q = P.qmin + rand(1,6).*(P.qmax - P.qmin);
        Trst = getTransform(robot, q + P.DH(:,4).', 'link6');
        e5 = max(e5, pose_error(Trst, irb_fk(q, P)));
    end
    results.rst_err = e5;
    assert(e5 < 1e-9, 'Robotics System Toolbox model differs');
    fprintf('[5] Robotics System Toolbox rigidBodyTree : max %.2e m  PASS\n', e5);
end
fprintf('All kinematic tests passed.\n');
end
