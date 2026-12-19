%MAIN_KINEMATICS_ANALYSIS  All calculations for report sections 4, 5 and 7.
%
%   Run from this folder:  >> main_kinematics_analysis
%
%   1. DH table of the IRB 4600-40/2.55
%   2. A_1 written out, full forward kinematics T_0^6
%   3. Worked example: placement pose of module 1 (slot 1)
%   4. Inverse kinematics by wrist partitioning (all 8 solutions)
%   5. Jacobian, singular values, manipulability at that pose
%   6. Offline simulation of the whole loading program (4 modules):
%      joint limits, joint speeds, singularity margin, predicted cycle time
%   7. Payload check, figures and CSV tables in ../results
%
%   Reference: Spong, Hutchinson & Vidyasagar (2020), Robot Modeling and
%   Control, 2nd ed., Wiley, Ch. 3 (FK), Ch. 5.3 (IK), Ch. 4 (Jacobian).

clear; clc; close all;
here = fileparts(mfilename('fullpath'));
outdir = fullfile(here, '..', 'results');
figdir = fullfile(outdir, 'figures');
if ~exist(figdir, 'dir'), mkdir(figdir); end

P = irb4600_params();
L = cell_layout();
fprintf('==============================================================\n');
fprintf(' ABB IRB 4600-40/2.55  -  EV battery module loading (ST-050)\n');
fprintf('==============================================================\n\n');

%% 0. self tests -------------------------------------------------------------
test_kinematics();
fprintf('\n');

%% 1. DH table ---------------------------------------------------------------
fprintf('1. DH PARAMETERS (standard convention, theta_i = q_i + offset_i)\n');
fprintf('   i     a_i [m]   alpha_i [deg]   d_i [m]   theta offset [deg]   limits [deg]\n');
names = {'1','2','3','4','5','6'};
for i = 1:6
    fprintf('   %s   %9.6f   %8.1f        %8.6f   %10.4f           %7.1f .. %6.1f\n', names{i}, ...
        P.DH(i,1), rad2deg(P.DH(i,2)), P.DH(i,3), rad2deg(P.DH(i,4)), rad2deg(P.qmin(i)), rad2deg(P.qmax(i)));
end
fprintf('   delta = %.6f rad (%.4f deg) = tilt of the upper arm in the Webots model\n', P.delta, rad2deg(P.delta));
fprintf('   TCP: vacuum cup face, %.3f m from the flange along z6\n\n', P.tool_length);
DHtab = table((1:6).', P.DH(:,1), rad2deg(P.DH(:,2)), P.DH(:,3), rad2deg(P.DH(:,4)), ...
    rad2deg(P.qmin(:)), rad2deg(P.qmax(:)), P.vmax_deg(:), ...
    'VariableNames', {'joint','a_m','alpha_deg','d_m','theta_offset_deg','qmin_deg','qmax_deg','vmax_deg_s'});
writetable(DHtab, fullfile(outdir, 'dh_table.csv'));

%% 2. A_1 and forward kinematics -------------------------------------------
fprintf('2. HOMOGENEOUS TRANSFORM OF JOINT 1\n');
fprintf('   A_1 = Rz(q1) Tz(d1) Tx(a1) Rx(-90deg)\n');
fprintf('       = [ cos q1   0   -sin q1   a1 cos q1 ]\n');
fprintf('         [ sin q1   0    cos q1   a1 sin q1 ]\n');
fprintf('         [   0     -1      0         d1     ]\n');
fprintf('         [   0      0      0         1      ]   a1 = %.6f, d1 = %.6f\n', P.a1, P.d1);
fprintf('   T_0^6 = A_1 A_2 A_3 A_4 A_5 A_6 ,  T_0^TCP = T_0^6 * Trans_z(%.3f)\n\n', P.tool_length);

%% 3. worked example: placement pose of module 1 ----------------------------
Tslot1 = L.T_pack_station * L.T_pack_slot{1};
Tb_place1 = L.T_world_base \ (Tslot1 * L.T_module_tcp);
[q_ex, ok, Qall] = irb_ik(Tb_place1, P, L.q_home, P.T_flange_tcp);
assert(ok);
fprintf('3. WORKED EXAMPLE - module 1 placed in slot 1\n');
fprintf('   TCP target in the base frame: p = [%.4f %.4f %.4f] m, tool z pointing down\n', Tb_place1(1:3,4));
fprintf('   joint angles (deg): q = [%s]\n', sprintf(' %8.3f', rad2deg(q_ex)));
T = eye(4);
for i = 1:6
    th = q_ex(i) + P.DH(i,4);
    A = dh_transform(P.DH(i,1), P.DH(i,2), P.DH(i,3), th);
    T = T * A;
    fprintf('   A_%d (theta = %8.3f deg) =\n', i, rad2deg(th));
    fprintf('        [%9.5f %9.5f %9.5f %9.5f]\n', A.');
end
Ttcp = T * P.T_flange_tcp;
fprintf('   T_0^6 =\n'); fprintf('        [%9.5f %9.5f %9.5f %9.5f]\n', T.');
fprintf('   T_0^TCP =\n'); fprintf('        [%9.5f %9.5f %9.5f %9.5f]\n', Ttcp.');
[ep, er] = pose_error(Ttcp, Tb_place1);
fprintf('   check: |p_FK - p_target| = %.2e m, rotation error = %.2e rad\n', ep, er);
Tw = L.T_world_base * Ttcp;
fprintf('   TCP in the world frame = [%.4f %.4f %.4f] m (module top centre)\n\n', Tw(1:3,4));

%% 4. inverse kinematics, all branches -------------------------------------
fprintf('4. INVERSE KINEMATICS (wrist partitioning)\n');
Tf = Tb_place1 / P.T_flange_tcp;
pw = Tf(1:3,4) - P.d6 * Tf(1:3,3);
fprintf('   wrist centre p_w = p_6 - d6 z_6 = [%.4f %.4f %.4f] m\n', pw);
fprintf('   q1 = atan2(y_w, x_w) = %.3f deg\n', rad2deg(atan2(pw(2), pw(1))));
r = hypot(pw(1), pw(2)) - P.a1; s = pw(3) - P.d1;
D = (r^2 + s^2 - P.a2^2 - P.L3^2) / (2*P.a2*P.L3);
fprintf('   r = %.4f, s = %.4f, L3 = sqrt(a3^2 + d4^2) = %.4f, cos(psi) = D = %.5f\n', r, s, P.L3, D);
lbl = {'front, elbow up,   no flip','front, elbow up,   flip','front, elbow down, no flip','front, elbow down, flip', ...
       'back,  elbow up,   no flip','back,  elbow up,   flip','back,  elbow down, no flip','back,  elbow down, flip'};
fprintf('   all solutions (deg):\n');
for k = 1:8
    if any(isnan(Qall(k,:)))
        fprintf('     %-28s  unreachable\n', lbl{k});
        continue
    end
    inlim = all(Qall(k,:) >= P.qmin - 1e-9 & Qall(k,:) <= P.qmax + 1e-9);
    e = pose_error(irb_fk(Qall(k,:), P, P.T_flange_tcp), Tb_place1);
    fprintf('     %-28s [%s ]  FK err %.1e m  %s\n', lbl{k}, sprintf(' %8.2f', rad2deg(Qall(k,:))), e, ...
        ternary(inlim, 'in limits', 'OUT OF LIMITS'));
end
fprintf('   chosen: the in-limit solution closest to the previous posture\n\n');

%% 5. Jacobian ---------------------------------------------------------------
[J, w] = irb_jacobian(q_ex, P, P.T_flange_tcp);
sv = svd(J);
fprintf('5. JACOBIAN at the placement pose (TCP, base frame)\n');
fprintf('        [%8.4f %8.4f %8.4f %8.4f %8.4f %8.4f]\n', J.');
fprintf('   det(J) = %.4f, manipulability w = %.4f, singular values = [%s ]\n', det(J), w, sprintf(' %.3f', sv));
fprintf('   condition number = %.1f  (far from singular: q5 = %.1f deg, elbow angle psi = %.1f deg)\n\n', ...
    cond(J), rad2deg(q_ex(5)), rad2deg(acos(D)));
writematrix(J, fullfile(outdir, 'jacobian_slot1.csv'));

%% 6. offline simulation of the whole program -------------------------------
dt = 0.016;
q = L.q_home;
log.t = []; log.q = []; log.p = []; log.w = []; log.seg = {};
tnow = 0;
cyc = zeros(4,1);
place_q = zeros(4,6);
for k = 1:4
    Tplace = L.T_pack_station * L.T_pack_slot{k};
    [segs, ~] = plan_module_cycle(P, L, L.T_world_base, L.T_pick_module, Tplace, q, k);
    tc0 = tnow;
    for s = segs
        nstep = max(1, round(s.duration / dt));
        for n = 1:nstep
            [q, ~] = sample_segment(s, n*dt, q, P);
            Tt = L.T_world_base * irb_fk(q, P, P.T_flange_tcp);
            [~, ww] = irb_jacobian(q, P, P.T_flange_tcp);
            tnow = tnow + dt;
            log.t(end+1,1) = tnow; log.q(end+1,:) = q; log.p(end+1,:) = Tt(1:3,4).'; log.w(end+1,1) = ww;
            log.seg{end+1,1} = s.name;
        end
        if strcmp(s.action, 'release'), place_q(k,:) = q; end
    end
    cyc(k) = tnow - tc0;
end
qd = [zeros(1,6); diff(log.q)/dt];
vmax_used = max(abs(qd)) ./ P.vmax * 100;
fprintf('6. OFFLINE SIMULATION OF THE LOADING PROGRAM (dt = %.0f ms)\n', dt*1000);
fprintf('   joint range used (deg):\n');
for i = 1:6
    fprintf('     axis %d: %8.2f .. %8.2f   (limit %7.1f .. %6.1f)   peak speed %5.1f %% of max\n', i, ...
        rad2deg(min(log.q(:,i))), rad2deg(max(log.q(:,i))), rad2deg(P.qmin(i)), rad2deg(P.qmax(i)), vmax_used(i));
end
assert(all(min(log.q) >= P.qmin - 1e-6) && all(max(log.q) <= P.qmax + 1e-6), 'joint limit violated');
fprintf('   minimum manipulability along the path = %.4f (singular = 0)\n', min(log.w));
fprintf('   predicted robot cycle time per module (s): [%s ]\n', sprintf(' %.2f', cyc));
fprintf('   mean cycle %.2f s  ->  %.0f modules/h robot-limited (%.0f packs/h)\n\n', mean(cyc), 3600/mean(cyc), 3600/sum(cyc));
writetable(table((1:4).', cyc, rad2deg(place_q), 'VariableNames', {'module','cycle_time_s','place_q_deg'}), ...
    fullfile(outdir, 'predicted_cycle_times.csv'));
writetable(array2table([log.t rad2deg(log.q) log.p log.w], 'VariableNames', ...
    {'t','q1','q2','q3','q4','q5','q6','x','y','z','manipulability'}), fullfile(outdir, 'offline_trajectory.csv'));

%% 7. payload check ----------------------------------------------------------
m = L.module.mass + P.tool_mass;
fprintf('7. PAYLOAD: module %.1f kg + vacuum gripper %.1f kg = %.1f kg  <=  %d kg rated  (%.0f %%)\n\n', ...
    L.module.mass, P.tool_mass, m, P.payload_max, 100*m/P.payload_max);

%% figures -------------------------------------------------------------------
f1 = newfig([0 0 1100 700]);
plot(log.t, rad2deg(log.q), 'LineWidth', 1.3); grid on;
xlabel('time [s]'); ylabel('joint angle [deg]');
legend('q1','q2','q3','q4','q5','q6', 'Location', 'eastoutside');
title('IRB 4600 joint trajectories - loading 4 modules');
exportgraphics(f1, fullfile(figdir, 'joint_trajectories.png'), 'Resolution', 150);

f2 = newfig([0 0 1100 700]);
plot(log.t, rad2deg(qd), 'LineWidth', 1.2); grid on;
xlabel('time [s]'); ylabel('joint speed [deg/s]');
legend('q1','q2','q3','q4','q5','q6', 'Location', 'eastoutside');
title(sprintf('Joint speeds (program override %.0f %% of the ABB axis speeds)', 100*P.speed_override));
exportgraphics(f2, fullfile(figdir, 'joint_speeds.png'), 'Resolution', 150);

f3 = newfig([0 0 1000 800]);
plot3(log.p(:,1), log.p(:,2), log.p(:,3), 'b-', 'LineWidth', 1.2); hold on; grid on; axis equal;
plot3(L.T_pick_module(1,4), L.T_pick_module(2,4), L.T_pick_module(3,4) + L.module.height, 'go', 'MarkerSize', 10, 'LineWidth', 2);
for k = 1:4
    Ts = L.T_pack_station * L.T_pack_slot{k};
    plot3(Ts(1,4), Ts(2,4), Ts(3,4) + L.module.height, 'rs', 'MarkerSize', 10, 'LineWidth', 2);
    text(Ts(1,4), Ts(2,4), Ts(3,4) + 0.25, sprintf('slot %d', k));
end
draw_robot(L.q_home, P, L.T_world_base, [0.2 0.2 0.2]);
draw_robot(place_q(1,:), P, L.T_world_base, [1 0.45 0]);
xlabel('x [m]'); ylabel('y [m]'); zlabel('z [m]');
title('TCP path (blue), pick (green), pack slots (red); robot at home (grey) and placing module 1 (orange)');
view(-60, 22);
exportgraphics(f3, fullfile(figdir, 'tcp_path_3d.png'), 'Resolution', 150);

f4 = newfig([0 0 1100 500]);
plot(log.t, log.w, 'LineWidth', 1.3); grid on;
xlabel('time [s]'); ylabel('w = sqrt(det(J J^T))');
title('Manipulability along the path (no singularity when w >> 0)');
exportgraphics(f4, fullfile(figdir, 'manipulability.png'), 'Resolution', 150);

% workspace cross-section (x-z plane, q1 = 0) and the targets
f5 = newfig([0 0 900 800]); hold on; grid on; axis equal;
pts = [];
for q2 = linspace(P.qmin(2), P.qmax(2), 90)
    for q3 = linspace(P.qmin(3), P.qmax(3), 90)
        [~, Ta] = irb_fk([0 q2 q3 0 0 0], P);
        pts(end+1,:) = Ta(1:3,4,4).'; %#ok<SAGROW> % frame 4 origin = wrist centre
    end
end
plot(pts(:,1), pts(:,3) + L.robot.base(3), '.', 'Color', [0.75 0.8 0.95]);
plot(hypot(L.T_pick_module(1,4), L.T_pick_module(2,4)), L.infeed.top_z + L.module.height + P.tool_length + P.d6, 'g^', 'MarkerSize', 10, 'LineWidth', 2);
for k = 1:4
    Ts = L.T_pack_station * L.T_pack_slot{k};
    plot(hypot(Ts(1,4), Ts(2,4)), Ts(3,4) + L.module.height + P.tool_length + P.d6, 'rv', 'MarkerSize', 10, 'LineWidth', 2);
end
xlabel('radial distance from axis 1 [m]'); ylabel('height above floor [m]');
title('Wrist-centre workspace (blue) with pick (green) and place (red) wrist positions');
exportgraphics(f5, fullfile(figdir, 'workspace_section.png'), 'Resolution', 150);

plot_dh_frames(fullfile(figdir, 'dh_frames.png'));

% top view of the station layout
f6 = newfig([0 0 1000 900]); hold on; axis equal; grid on;
rect = @(cx, cy, w, h, c) patch(cx + [-w w w -w]/2, cy + [-h -h h h]/2, c, 'FaceAlpha', 0.35, 'EdgeColor', c*0.6);
rect(L.infeed.x, (L.infeed.y_start + 0.155)/2, 0.55, L.infeed.y_start - 0.155, [0.3 0.3 0.35]);
rect(0, L.pack.y, 13, 1.1, [0.5 0.5 0.55]);
rect(0, L.pack.y, 1.54, 0.87, [0.75 0.75 0.8]);
for k = 1:4
    Ts = L.T_pack_station * L.T_pack_slot{k};
    rect(Ts(1,4), Ts(2,4), L.module.length, L.module.width, [0.1 0.35 0.7]);
    text(Ts(1,4), Ts(2,4), sprintf('slot %d', k), 'HorizontalAlignment', 'center', 'FontWeight', 'bold');
end
for y0 = L.infeed.module_y0
    rect(L.infeed.x, y0, L.module.width, L.module.length, [0.1 0.35 0.7]);
end
rect(L.infeed.x, L.infeed.pick_y, L.module.width, L.module.length, [0 0.6 0.2]);
text(L.infeed.x + 0.35, L.infeed.pick_y, 'pick', 'Color', [0 0.5 0]);
rect(0, 0, 0.9, 0.9, [1 0.45 0]);
th = linspace(0, 2*pi, 200);
plot(2.55*cos(th), 2.55*sin(th), 'k--');  text(1.9, 1.9, 'reach 2.55 m');
fx = [-3.4 3.6 3.6 -3.4 -3.4]; fy = [-2.75 -2.75 2.9 2.9 -2.75];
plot(fx, fy, '-', 'Color', [0.9 0.7 0], 'LineWidth', 3);
quiver(-4.5, L.pack.y, 1, 0, 0, 'k', 'LineWidth', 1.5, 'MaxHeadSize', 1); text(-6, L.pack.y + 0.75, 'packs from ST-040');
quiver(L.infeed.x + 0.6, 5.5, 0, -1, 0, 'k', 'LineWidth', 1.5, 'MaxHeadSize', 1); text(L.infeed.x + 0.7, 5.0, 'modules');
xlim([-6.5 6.5]); ylim([-3.5 6.8]);
xlabel('x [m]'); ylabel('y [m]'); title('Station ST-050 layout (top view): robot, infeed, pack line, fence');
exportgraphics(f6, fullfile(figdir, 'cell_layout_top.png'), 'Resolution', 150);

fprintf('Figures and tables written to %s\n', outdir);

%% local functions -----------------------------------------------------------
function out = ternary(c, a, b)
if c, out = a; else, out = b; end
end

function f = newfig(pos)
% invisible figure in the light theme (report friendly)
f = figure('Visible', 'off', 'Position', pos, 'Color', 'w');
try, f.Theme = 'light'; catch, end   % Theme exists from R2025a
end

function draw_robot(q, P, Twb, col)
[~, Ta] = irb_fk(q, P);
pts = Twb(1:3,4).';
pts(end+1,:) = (Twb(1:3,4) + [0;0;P.d1]).';
for i = 1:6
    Tw = Twb * Ta(:,:,i);
    pts(end+1,:) = Tw(1:3,4).'; %#ok<AGROW>
end
Tt = Twb * irb_fk(q, P, P.T_flange_tcp);
pts(end+1,:) = Tt(1:3,4).';
plot3(pts(:,1), pts(:,2), pts(:,3), '-o', 'Color', col, 'LineWidth', 3, 'MarkerFaceColor', 'k', 'MarkerSize', 4);
end
