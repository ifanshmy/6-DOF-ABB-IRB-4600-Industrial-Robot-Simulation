function [segs, q_end] = plan_module_cycle(P, L, T_wb, T_w_module_pick, T_w_module_place, q_start, k)
%PLAN_MODULE_CYCLE  Motion program for one pick-and-place cycle.
%
%   T_wb              world -> robot base
%   T_w_module_pick   world pose of the module at the pick stop (bottom centre)
%   T_w_module_place  world pose the module must have in its pack slot
%   q_start           joint angles at the start of the cycle
%
%   Program (RAPID-like):
%     MoveJ  pick_app            (joint move, quintic)
%     WaitDI module_present
%     MoveL  pick   v300         (straight line down)
%     Set    vacuum ; WaitTime 0.4
%     MoveL  pick_app v300
%     WaitDI pack_locked
%     MoveJ  place_app
%     MoveL  place_pre v300 ; MoveL place v120 (slow insertion, last 40 mm)
%     Reset  vacuum ; WaitTime 0.3 (blow off)
%     MoveL  place_app v300
%
%   All targets are TCP poses in the robot base frame.

Ttool = P.T_flange_tcp;
up = @(T, h) [T(1:3,1:3) T(1:3,4) + [0;0;h]; 0 0 0 1];

Tb_pick  = T_wb \ (T_w_module_pick  * L.T_module_tcp);
Tb_place = T_wb \ (T_w_module_place * L.T_module_tcp);
Tb_pick_app  = up(Tb_pick,  P.approach_height);
Tb_place_app = up(Tb_place, P.approach_height);
Tb_place_pre = up(Tb_place, 0.040);

[q_pick_app, ok1] = irb_ik(Tb_pick_app, P, q_start, Ttool);
[q_pick, ok2]     = irb_ik(Tb_pick, P, q_pick_app, Ttool);
[q_place_app, ok3] = irb_ik(Tb_place_app, P, q_pick_app, Ttool);
[q_place, ok4]    = irb_ik(Tb_place, P, q_place_app, Ttool);
if ~(ok1 && ok2 && ok3 && ok4)
    error('plan_module_cycle:unreachable', 'Module %d: a target is outside the workspace.', k);
end

segs = struct('name', {}, 'type', {}, 'q0', {}, 'q1', {}, 'T0', {}, 'T1', {}, ...
              'duration', {}, 'action', {}, 'wait', {});
segs(end+1) = jseg(sprintf('M%d MoveJ pick_app', k), q_start, q_pick_app, P);
segs(end+1) = wseg(sprintf('M%d WaitDI module_present', k), 'module_present');
segs(end+1) = lseg(sprintf('M%d MoveL pick', k), Tb_pick_app, Tb_pick, P.v_linear);
segs(end+1) = dseg(sprintf('M%d vacuum ON', k), P.vacuum_on_time, 'grip');
segs(end+1) = lseg(sprintf('M%d MoveL pick_app', k), Tb_pick, Tb_pick_app, P.v_linear);
segs(end+1) = wseg(sprintf('M%d WaitDI pack_locked', k), 'pack_locked');
segs(end+1) = jseg(sprintf('M%d MoveJ place_app', k), q_pick_app, q_place_app, P);
segs(end+1) = lseg(sprintf('M%d MoveL place_pre', k), Tb_place_app, Tb_place_pre, P.v_linear);
segs(end+1) = lseg(sprintf('M%d MoveL place', k), Tb_place_pre, Tb_place, P.v_linear_slow);
segs(end+1) = dseg(sprintf('M%d vacuum OFF', k), P.vacuum_off_time, 'release');
segs(end+1) = lseg(sprintf('M%d MoveL place_app', k), Tb_place, Tb_place_app, P.v_linear);
q_end = q_place_app;
% joint values at the ends of linear moves (for reporting)
segs(3).q1 = q_pick;  segs(5).q0 = q_pick;
segs(9).q1 = q_place; segs(11).q0 = q_place;
end

function s = jseg(name, q0, q1, P)
s = base(name, 'joint');
s.q0 = q0; s.q1 = q1;
s.duration = joint_move_time(q0, q1, P);
end
function s = lseg(name, T0, T1, v)
s = base(name, 'linear');
s.T0 = T0; s.T1 = T1;
s.duration = linear_move_time(T0, T1, v);
end
function s = dseg(name, t, action)
s = base(name, 'dwell');
s.duration = t; s.action = action;
end
function s = wseg(name, cond)
s = base(name, 'wait');
s.duration = 0; s.wait = cond;
end
function s = base(name, type)
s = struct('name', name, 'type', type, 'q0', [], 'q1', [], 'T0', [], 'T1', [], ...
           'duration', 0, 'action', '', 'wait', '');
end
