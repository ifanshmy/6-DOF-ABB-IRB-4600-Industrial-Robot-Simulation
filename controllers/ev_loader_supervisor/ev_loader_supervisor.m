function ev_loader_supervisor()
%EV_LOADER_SUPERVISOR  MATLAB controller of station ST-050 (Webots).
%
%   Runs on the ABB IRB 4600 robot node (supervisor = TRUE) and controls the
%   whole station:
%     * robot motion program: joint moves (quintic) and straight-line moves
%       with the closed-form IK of ../../matlab (same code as the analysis)
%     * vacuum gripper: grip / release, carried module follows the TCP
%     * module infeed belt conveyor: indexing to the hard stop, photo-eye
%     * pack pallet conveyor: pack arrives, stopper + lift-and-locate,
%       pack leaves to ST-060 after the 4th module
%     * andon stack light, on-screen dashboard, results file
%
%   Keys (click the 3D view first):  R = reset the station and run again
%                                    S = save a screenshot to ../../results
%   The Webots "Reset simulation" button also works.
%
%   Results: ../../results/simulation_results.csv and simulation_summary.txt

TIME_STEP = 16;
here = pwd;                                    % launcher.m cds into this folder
root = fullfile(here, '..', '..');
addpath(fullfile(root, 'matlab'));
resdir = fullfile(root, 'results');
if ~exist(resdir, 'dir'), mkdir(resdir); end
autotest = ~isempty(getenv('EVLINE_AUTOTEST'));
fktest = ~isempty(getenv('EVLINE_FKTEST'));        % short run: FK check at rest, then quit
shots_t = str2double(getenv('EVLINE_SHOTS'));      % review mode: views at this time, then quit
film_dir = getenv('EVLINE_FILM');                  % film mode: one full run per camera -> <dir>/cam_XX.mp4
film_cams = str2num(getenv('EVLINE_FILM_CAMS')); %#ok<ST2NM>
if isempty(film_cams), film_cams = 1:6; end
film_i = 1; film_on = false;

P = irb4600_params();
L = cell_layout();
dt = TIME_STEP / 1000;

% ---------------------------------------------------------------- devices
mnames = {'A motor', 'B motor', 'C motor', 'D motor', 'E motor', 'F motor'};
snames = {'A sensor', 'B sensor', 'C sensor', 'D sensor', 'E sensor', 'F sensor'};
motor = zeros(1,6); sensor = zeros(1,6);
for i = 1:6
    motor(i) = wb_robot_get_device(mnames{i});
    sensor(i) = wb_robot_get_device(snames{i});
    wb_position_sensor_enable(sensor(i), TIME_STEP);
end
KP = 10;                                       % default controlPID P of RotationalMotor
wb_keyboard_enable(TIME_STEP);

% ---------------------------------------------------------------- scene nodes
H.robot = wb_supervisor_node_get_self();
% the gripper PROTO instance (DEF GRIPPER inside the robot's handSlot)
H.gripper = wb_supervisor_node_get_from_def('IRB4600.GRIPPER');
if is_null_ref(H.gripper), H.gripper = wb_supervisor_node_get_from_def('GRIPPER'); end
if is_null_ref(H.gripper)
    f = wb_supervisor_node_get_field(H.robot, 'handSlot');
    H.gripper = wb_supervisor_field_get_mf_node(f, 0);
end
H.gripperLed = wb_supervisor_node_get_field(H.gripper, 'statusLed');
if is_null_ref(H.gripperLed)
    H.gripperLed = [];
    fprintf('Note: gripper status LED field not accessible, LED not animated.\n');
end
for im = 1:4
    nd = wb_supervisor_node_get_from_def(sprintf('MODULE_%d', im));
    assert(~is_null_ref(nd), 'MODULE_%d not found in the world', im);
    H.mod(im).node = nd;
    H.mod(im).tf = wb_supervisor_node_get_field(nd, 'translation');
    H.mod(im).rf = wb_supervisor_node_get_field(nd, 'rotation');
end
H.pack = wb_supervisor_node_get_from_def('PACK');
H.pack_tf = wb_supervisor_node_get_field(H.pack, 'translation');
H.pack_rf = wb_supervisor_node_get_field(H.pack, 'rotation');
H.infeed = wb_supervisor_node_get_from_def('INFEED');
H.belt = wb_supervisor_node_get_field(H.infeed, 'beltOffset');
H.eye = wb_supervisor_node_get_field(H.infeed, 'sensorColor');
H.infeedLen = wb_supervisor_field_get_sf_float(wb_supervisor_node_get_field(H.infeed, 'length'));
H.infeedH = wb_supervisor_field_get_sf_float(wb_supervisor_node_get_field(H.infeed, 'height'));
H.line = wb_supervisor_node_get_from_def('PACK_LINE');
H.chain = wb_supervisor_node_get_field(H.line, 'chainOffset');
H.stopper = wb_supervisor_node_get_field(H.line, 'stopperLift');
H.lineLen = wb_supervisor_field_get_sf_float(wb_supervisor_node_get_field(H.line, 'length'));
H.lineStopX = wb_supervisor_field_get_sf_float(wb_supervisor_node_get_field(H.line, 'stopX'));
H.tower = wb_supervisor_node_get_from_def('STACK_LIGHT');
H.red = wb_supervisor_node_get_field(H.tower, 'red');
H.amber = wb_supervisor_node_get_field(H.tower, 'amber');
H.green = wb_supervisor_node_get_field(H.tower, 'green');
H.blue = wb_supervisor_node_get_field(H.tower, 'blue');

fprintf('ST-050 controller started (MATLAB %s). Time step %d ms.\n', version('-release'), TIME_STEP);
wb_robot_step(TIME_STEP);                      % let the sensors deliver a first value
S = init_state();
shots_done = false(1, 4);
run_count = 1;
% every variable of the main loop is created here, before the loop: variables
% shared with nested functions should never be read while unassigned
t = 0; q = zeros(1,6); key = 0; fn = ''; Tg = eye(4); dq = 0; lag = 0; ep = 0; er = 0; %#ok<PREALL,NASGU>
q_pred = zeros(1,6); Tnow = eye(4); Tnext = eye(4); marks = false(1,4); m = 0; iz = 0; %#ok<PREALL,NASGU>

% ================================================================= main loop
while wb_robot_step(TIME_STEP) ~= -1
    t = wb_robot_get_time();
    q = read_q();

    % ------------------------------------------------ keyboard
    key = wb_keyboard_get_key();
    while key > 0
        switch key
            case {double('R'), double('r')}
                do_reset();
                break
            case {double('S'), double('s')}
                fn = fullfile(resdir, sprintf('screenshot_%s.png', char(datetime('now', 'Format', 'yyyyMMdd_HHmmss'))));
                wb_supervisor_export_image(fn, 95);
                fprintf('Screenshot saved: %s\n', fn);
        end
        key = wb_keyboard_get_key();
    end
    if S.just_reset
        S.just_reset = false;
        continue
    end

    % ------------------------------------------------ FK check against Webots
    Tg = wb_supervisor_node_get_pose(H.gripper).';     % flange (handSlot) pose in Webots
    dq = max(abs(q - S.q_prev));
    for lag = 0:2                                      % which sensor delay matches the pose best
        [ep, ~] = pose_error(Tg, S.Twb * irb_fk(q + lag*(q - S.q_prev), P));
        S.lag_err(lag+1) = max(S.lag_err(lag+1), ep);
    end
    if dq < 5e-5                                       % arm at rest: pure geometric check of the DH model
        [ep, er] = pose_error(Tg, S.Twb * irb_fk(q, P));
        S.fk_err_pos = max(S.fk_err_pos, ep);
        S.fk_err_rot = max(S.fk_err_rot, er);
        S.fk_checks = S.fk_checks + 1;
    end

    % ------------------------------------------------ conveyors
    update_infeed();
    update_pack_line();

    % ------------------------------------------------ robot program
    run_robot(t, q);

    % ------------------------------------------------ carried module follows the TCP
    q_pred = q + (q - S.q_prev);                       % one-step prediction (pose at the end of the next step)
    S.q_prev = q;
    % The module follows the real Webots flange: Tg = actual flange now,
    % corrected by the DH prediction of the motion during the next step.
    if S.carry > 0
        Tnow = S.Twb * irb_fk(q, P);
        Tnext = Tg * (Tnow \ (S.Twb * irb_fk(q_pred, P)));
        set_pose(S.carry, Tnext * P.T_flange_tcp * S.T_tcp_mod);
    end
    if fktest && t > 7
        fprintf('FKTEST: %d poses at rest, max DH-vs-Webots error %.3f mm / %.4f deg\n', ...
            S.fk_checks, 1000*S.fk_err_pos, rad2deg(S.fk_err_rot));
        for iz = 1:10, wb_robot_step(TIME_STEP); end        % let the console flush
        wb_supervisor_simulation_quit(0);
        wb_robot_step(TIME_STEP);
        return
    end

    % ------------------------------------------------ indicators
    update_tower(t);
    if isempty(film_dir)
        update_labels(t);
    elseif ~film_step(t)
        return
    end
    if ~isnan(shots_t) && t >= shots_t
        review_shots();
        return
    end

    % ------------------------------------------------ screenshots for the report (auto test only)
    if autotest
        marks = [S.placed == 1 && S.carry == 0, S.carry == 3, S.placed == 4 && strcmp(S.line_state, 'leaving'), S.finished];
        for m = 1:4
            if marks(m) && ~shots_done(m)
                shots_done(m) = true;
                wb_supervisor_export_image(fullfile(resdir, sprintf('auto_view_%d.png', m)), 90);
            end
        end
        if S.finished && t - S.t_finished > 2.0
            if run_count == 1
                fprintf('AUTOTEST: first run finished, testing reset...\n');
                run_count = 2;
                shots_done(:) = true;
                do_reset();
            elseif t - S.t_start > 0 % second run completed as well
                fprintf('AUTOTEST: second run after reset finished correctly.\n');
                wb_supervisor_simulation_quit(0);
            end
        end
    end
end

% ======================================================================
% nested functions (share the variables of the main function)
% ======================================================================
    function q = read_q()
        q = zeros(1,6);
        for j = 1:6, q(j) = wb_position_sensor_get_value(sensor(j)); end
    end

    function s = init_state()
        s = struct();
        s.Twb = wb_supervisor_node_get_pose(H.robot).';
        s.t_start = wb_robot_get_time();
        s.q_prev = read_q();
        s.q_cmd = s.q_prev;
        s.qd_cmd = zeros(1,6);
        s.carry = 0;
        s.T_tcp_mod = eye(4);
        s.placed = 0;
        s.finished = false;
        s.t_finished = 0;
        s.just_reset = false;
        s.fk_err_pos = 0; s.fk_err_rot = 0; s.fk_checks = 0;
        s.lag_err = [0 0 0];
        s.vacuum = false;
        % ---- infeed: every module has a distance "s" along the belt
        T_in = wb_supervisor_node_get_pose(H.infeed).';
        s.T_in = T_in;
        s.s_stop = H.infeedLen/2 - L.module.length/2;  % front of the module against the buffer
        for k2 = 1:4
            Tm = wb_supervisor_node_get_pose(H.mod(k2).node).';
            pl = T_in \ Tm;
            s.mod_s(k2) = pl(1,4);
            s.mod_state{k2} = 'belt';                  % belt | carried | placed
            s.T_pack_mod{k2} = eye(4);
        end
        s.belt_v = 0; s.belt_off = 0; s.belt_hold = 0;
        % ---- pack line
        T_line = wb_supervisor_node_get_pose(H.line).';
        s.T_line = T_line;
        Tp = wb_supervisor_node_get_pose(H.pack).';
        pl = T_line \ Tp;
        s.pack_x = pl(1,4);                             % along the line (local x)
        s.pack_rest = pl;                               % pose of the pack in the line frame
        s.pack_x_station = H.lineStopX - 0.97;          % stopper at stopX holds the pallet front (pack x + 0.95)
        s.pack_x_end = L.pack.x_end - T_line(1,4);
        s.pack_v = 0; s.chain_off = 0;
        s.line_state = 'arriving';                      % arriving | locating | locked | releasing | leaving | gone
        s.line_t = 0;
        s.stopper_z = 0;
        % ---- robot program
        s.prog = struct('name', {}, 'type', {}, 'q0', {}, 'q1', {}, 'T0', {}, 'T1', {}, ...
                        'duration', {}, 'action', {}, 'wait', {});
        s.prog(1) = make_joint('MoveJ home', s.q_prev, L.q_home);
        s.seg = 1; s.seg_t = 0; s.seg_started = false;
        s.k = 0;                                        % module being handled
        s.cycle_start = nan(1,4); s.cycle_time = nan(1,4);
        s.err_pos = nan(1,4); s.err_yaw = nan(1,4); s.err_z = nan(1,4);
        s.status = 'Starting';
        s.robot_done = false;
        % stopper up, indicators off
        wb_supervisor_field_set_sf_vec3f(H.stopper, [0 0 0]);
        set_led([0.05 0.05 0.05]);
        for j = 1:6
            wb_motor_set_velocity(motor(j), P.vmax(j));
        end
    end

    function do_reset()
        fprintf('Reset requested: restoring the station...\n');
        wb_supervisor_simulation_reset();
        wb_supervisor_simulation_reset_physics();
        wb_robot_step(TIME_STEP);                       % the reset is applied during this step
        for j = 1:6, wb_motor_set_position(motor(j), 0); end
        wb_robot_step(TIME_STEP);
        S = init_state();
        S.just_reset = true;
        fprintf('Station reset - new run started.\n');
    end

    % ------------------------------------------------------------ robot
    function run_robot(~, q)
        if S.seg > numel(S.prog)
            next_program_part(q);
            if S.seg > numel(S.prog)
                hold_position(); return
            end
        end
        seg = S.prog(S.seg);
        if ~S.seg_started
            S.seg_started = true;
            S.seg_t = 0;
            S.status = seg.name;
            if strcmp(seg.type, 'joint'), S.prog(S.seg).q0 = S.q_cmd; seg.q0 = S.q_cmd; end
        end
        switch seg.type
            case 'wait'
                hold_position();
                ok = false;
                switch seg.wait
                    case 'module_present', ok = module_at_stop() == S.k;
                    case 'pack_locked',    ok = strcmp(S.line_state, 'locked');
                end
                if ok
                    if strcmp(seg.wait, 'pack_locked')
                        replan_place(q);        % use the live pose of the located pack
                    end
                    advance();
                end
                return
            case 'dwell'
                hold_position();
                if S.seg_t == 0
                    if strcmp(seg.action, 'grip'), grip(q); end
                    if strcmp(seg.action, 'release'), release(); end
                end
            otherwise
                [qd_new, ~] = sample_segment(seg, S.seg_t + dt, S.q_cmd, P);
                qdot = (qd_new - S.q_cmd) / dt;
                S.q_cmd = qd_new;
                S.qd_cmd = qdot;
                for j = 1:6
                    % feed-forward lead removes the lag of the motor P loop
                    target = min(max(S.q_cmd(j) + qdot(j)/KP, P.qmin(j)), P.qmax(j));
                    wb_motor_set_position(motor(j), target);
                end
        end
        S.seg_t = S.seg_t + dt;
        if S.seg_t >= seg.duration - 1e-9
            advance();
        end
    end

    function hold_position()
        for j = 1:6, wb_motor_set_position(motor(j), S.q_cmd(j)); end
        S.qd_cmd = zeros(1,6);
    end

    function advance()
        % a module cycle ends when the robot has retracted from the slot
        nm = S.prog(S.seg).name;
        if S.k > 0 && endsWith(nm, 'MoveL place_app')
            S.cycle_time(S.k) = wb_robot_get_time() - S.cycle_start(S.k);
        end
        S.seg = S.seg + 1;
        S.seg_started = false;
        S.seg_t = 0;
    end

    function next_program_part(~)
        if S.k < 4
            S.k = S.k + 1;
            k = S.k;
            S.cycle_start(k) = wb_robot_get_time();
            T_pick = pick_pose();
            T_place = slot_pose_nominal(k);
            [segs, ~] = plan_module_cycle(P, L, S.Twb, T_pick, T_place, S.q_cmd, k);
            S.prog = [S.prog segs];
        elseif ~S.robot_done
            S.robot_done = true;
            S.prog(end+1) = make_joint('MoveJ home', S.q_cmd, L.q_home);
        else
            if strcmp(S.line_state, 'gone') && ~S.finished
                S.finished = true;
                S.t_finished = wb_robot_get_time();
                S.status = 'Pack complete - sent to ST-060';
                write_results();
            end
        end
    end

    function replan_place(~)
        k = S.k;
        T_place = live_slot_pose(k);
        T_pick = pick_pose();
        [segs, ~] = plan_module_cycle(P, L, S.Twb, T_pick, T_place, S.q_cmd, k);
        % segments 7..11 = MoveJ place_app ... MoveL place_app
        idx = S.seg + (1:5);
        segs(7).q0 = S.q_cmd;
        S.prog(idx) = segs(7:11);
    end

    function s = make_joint(name, q0, q1)
        s = struct('name', name, 'type', 'joint', 'q0', q0, 'q1', q1, 'T0', [], 'T1', [], ...
                   'duration', joint_move_time(q0, q1, P), 'action', '', 'wait', '');
    end

    function T = pick_pose()
        % module pose when it rests against the hard stop of the infeed belt
        T = S.T_in * [eye(3) [S.s_stop; 0; H.infeedH - S.T_in(3,4)]; 0 0 0 1];
    end

    function T = slot_pose_nominal(k)
        Tpack = S.T_line * [S.pack_rest(1:3,1:3) [S.pack_x_station; S.pack_rest(2,4); S.pack_rest(3,4)]; 0 0 0 1];
        T = Tpack * L.T_pack_slot{k};
    end

    function T = live_slot_pose(k)
        T = wb_supervisor_node_get_pose(H.pack).' * L.T_pack_slot{k};
    end

    % ------------------------------------------------------------ gripper
    function grip(~)
        k = S.k;
        Ttcp = wb_supervisor_node_get_pose(H.gripper).' * P.T_flange_tcp;   % actual TCP
        Tm = wb_supervisor_node_get_pose(H.mod(k).node).';
        S.T_tcp_mod = Ttcp \ Tm;
        S.carry = k;
        S.mod_state{k} = 'carried';
        S.vacuum = true;
        S.belt_hold = 0.6;                              % belt restarts 0.6 s after the pick
        set_led([0 1 0.2]);
    end

    function release()
        k = S.carry;
        if k == 0, return, end
        Tm = wb_supervisor_node_get_pose(H.mod(k).node).';
        Ttarget = live_slot_pose(k);
        d = Tm(1:3,4) - Ttarget(1:3,4);
        S.err_pos(k) = 1000 * norm(d);
        S.err_z(k) = 1000 * d(3);
        Rr = Ttarget(1:3,1:3).' * Tm(1:3,1:3);
        S.err_yaw(k) = rad2deg(atan2(Rr(2,1), Rr(1,1)));
        Tpack = wb_supervisor_node_get_pose(H.pack).';
        S.T_pack_mod{k} = Tpack \ Tm;
        S.mod_state{k} = 'placed';
        S.carry = 0;
        S.vacuum = false;
        S.placed = S.placed + 1;
        set_led([0.05 0.05 0.05]);
        fprintf('Module %d placed in slot %d: position error %.2f mm (height %.2f mm), yaw error %.3f deg\n', ...
            k, k, S.err_pos(k), S.err_z(k), S.err_yaw(k));
    end

    function set_led(c)
        if ~isempty(H.gripperLed), wb_supervisor_field_set_sf_color(H.gripperLed, c); end
    end

    function set_pose(k, T)
        wb_supervisor_field_set_sf_vec3f(H.mod(k).tf, T(1:3,4).');
        wb_supervisor_field_set_sf_rotation(H.mod(k).rf, rotm_to_axang(T(1:3,1:3)));
    end

    % ------------------------------------------------------------ infeed belt
    function k = module_at_stop()
        k = 0;
        for k2 = 1:4
            if strcmp(S.mod_state{k2}, 'belt') && abs(S.mod_s(k2) - S.s_stop) < 1e-6
                k = k2; return
            end
        end
    end

    function update_infeed()
        on_belt = find(strcmp(S.mod_state, 'belt'));
        S.belt_hold = max(0, S.belt_hold - dt);
        run = ~isempty(on_belt) && module_at_stop() == 0 && S.belt_hold == 0;
        vmax = L.infeed.speed; acc = 0.6;
        if run
            lead = max(S.mod_s(on_belt));
            dist = S.s_stop - lead;
            vbrake = sqrt(max(0, 2 * acc * dist));
            S.belt_v = min([S.belt_v + acc*dt, vmax, max(vbrake, 0.02)]);
            ds = min(S.belt_v * dt, dist);
        else
            S.belt_v = 0; ds = 0;
        end
        if ds > 0
            for k2 = on_belt
                S.mod_s(k2) = S.mod_s(k2) + ds;
                if abs(S.mod_s(k2) - S.s_stop) < 1e-5, S.mod_s(k2) = S.s_stop; end
                Tm = S.T_in * [eye(3) [S.mod_s(k2); 0; H.infeedH - S.T_in(3,4)]; 0 0 0 1];
                set_pose(k2, Tm);
            end
            S.belt_off = S.belt_off - ds / H.infeedLen;
            wb_supervisor_field_set_sf_vec2f(H.belt, [mod(S.belt_off, 1) 0]);
        end
        if module_at_stop() > 0
            wb_supervisor_field_set_sf_color(H.eye, [0.1 1 0.1]);
        else
            wb_supervisor_field_set_sf_color(H.eye, [1 0.1 0.05]);
        end
    end

    % ------------------------------------------------------------ pack line
    function update_pack_line()
        acc = 0.4; vmax = L.pack.speed;
        S.line_t = S.line_t + dt;
        ds = 0;
        switch S.line_state
            case 'arriving'
                dist = S.pack_x_station - S.pack_x;
                vbrake = sqrt(max(0, 2 * acc * dist));
                S.pack_v = min([S.pack_v + acc*dt, vmax, max(vbrake, 0.02)]);
                ds = min(S.pack_v * dt, dist);
                if dist - ds < 1e-6
                    ds = dist; S.pack_v = 0;
                    S.line_state = 'locating'; S.line_t = 0;
                end
            case 'locating'                              % lift-and-locate engages
                if S.line_t > 0.8, S.line_state = 'locked'; S.line_t = 0; end
            case 'locked'
                if S.placed == 4 && S.carry == 0 && S.robot_done    % robot is retracting above the pack
                    S.line_state = 'releasing'; S.line_t = 0;
                end
            case 'releasing'                             % stopper drops
                S.stopper_z = -0.05 * min(1, S.line_t / 0.4);
                wb_supervisor_field_set_sf_vec3f(H.stopper, [0 0 S.stopper_z]);
                if S.line_t > 0.6, S.line_state = 'leaving'; S.line_t = 0; end
            case 'leaving'
                dist = S.pack_x_end - S.pack_x;
                vbrake = sqrt(max(0, 2 * acc * dist));
                S.pack_v = min([S.pack_v + acc*dt, vmax, max(vbrake, 0.02)]);
                ds = min(S.pack_v * dt, dist);
                if S.pack_x - S.pack_x_station > 1.9 && S.stopper_z < 0     % pallet passed: stopper up again
                    S.stopper_z = 0;
                    wb_supervisor_field_set_sf_vec3f(H.stopper, [0 0 0]);
                end
                if dist - ds < 1e-6
                    ds = dist; S.pack_v = 0;
                    S.line_state = 'gone';
                end
        end
        if ds > 0
            S.pack_x = S.pack_x + ds;
            Tp = S.T_line * [S.pack_rest(1:3,1:3) [S.pack_x; S.pack_rest(2,4); S.pack_rest(3,4)]; 0 0 0 1];
            wb_supervisor_field_set_sf_vec3f(H.pack_tf, Tp(1:3,4).');
            wb_supervisor_field_set_sf_rotation(H.pack_rf, rotm_to_axang(Tp(1:3,1:3)));
            for k2 = find(strcmp(S.mod_state, 'placed'))
                set_pose(k2, Tp * S.T_pack_mod{k2});
            end
            S.chain_off = S.chain_off - ds / H.lineLen;
            wb_supervisor_field_set_sf_vec2f(H.chain, [mod(S.chain_off, 1) 0]);
        end
    end

    % ------------------------------------------------------------ indicators
    function update_tower(t)
        off = 0.12;
        blink = mod(t, 1) < 0.5;
        g = [0 off 0]; a = [off off*0.6 0]; r = [off 0 0]; b = [0 0 off];
        if S.finished
            a = [1 0.6 0] * blink + [off off*0.6 0] * ~blink;    % amber blinking = waiting for reset
        else
            g = [0 1 0.1];
            seg = '';
            if S.seg <= numel(S.prog), seg = S.prog(S.seg).type; end
            if strcmp(seg, 'wait'), a = [1 0.6 0]; end        % waiting for parts
        end
        wb_supervisor_field_set_sf_color(H.green, g);
        wb_supervisor_field_set_sf_color(H.amber, a);
        wb_supervisor_field_set_sf_color(H.red, r);
        wb_supervisor_field_set_sf_color(H.blue, b);
    end

    function update_labels(t)
        el = t - S.t_start;
        wb_supervisor_set_label(0, 'ST-050  MODULE-TO-PACK LOADING  |  ABB IRB 4600-40/2.55  |  MATLAB controller', 0.01, 0.01, 0.07, [1 1 1], 0, 'Arial');
        wb_supervisor_set_label(1, sprintf('t = %6.1f s   modules placed %d/4   pack: %-9s   robot: %s', ...
            el, S.placed, S.line_state, S.status), 0.01, 0.05, 0.06, [1 0.85 0.2], 0, 'Arial');
        txt = 'module  cycle[s]  pos.err[mm]  yaw.err[deg]';
        for k2 = 1:4
            if ~isnan(S.cycle_time(k2))
                txt = sprintf('%s\n   %d      %6.2f      %6.3f       %7.4f', txt, k2, S.cycle_time(k2), S.err_pos(k2), S.err_yaw(k2));
            end
        end
        wb_supervisor_set_label(2, txt, 0.01, 0.09, 0.055, [0.85 0.95 1], 0, 'Arial');
        fk = sprintf('DH model vs Webots flange (at rest): max %.1e mm, %.1e deg', 1000*S.fk_err_pos, rad2deg(S.fk_err_rot));
        wb_supervisor_set_label(3, fk, 0.01, 0.30, 0.05, [0.6 1 0.6], 0, 'Arial');
        if S.finished
            cs = mean(S.cycle_time(2:4));
            wb_supervisor_set_label(4, sprintf('PACK COMPLETE in %.1f s  |  robot cycle %.2f s = %.0f modules/h  |  press R to reset', ...
                S.t_finished - S.t_start, cs, 3600/cs), 0.01, 0.34, 0.065, [0.3 1 0.3], 0, 'Arial');
        else
            wb_supervisor_set_label(4, 'Keys: R = reset station   S = screenshot   (click the 3D view first)', 0.01, 0.34, 0.05, [0.8 0.8 0.8], 0, 'Arial');
        end
    end

    function more = film_step(t)
        % records the whole cycle once per camera (runs are identical, so the
        % clips can be cut or tiled in sync)
        more = true;
        film_view(film_cams(film_i), t - S.t_start);
        if ~film_on
            f_out = fullfile(film_dir, sprintf('cam_%02d.mp4', film_cams(film_i)));
            wb_supervisor_movie_start_recording(f_out, 1920, 1080, 0, 95, 1, false);
            film_on = true;
        elseif S.finished && t - S.t_finished > 1.5
            wb_supervisor_movie_stop_recording();
            while ~wb_supervisor_movie_is_ready() && ~wb_supervisor_movie_failed()
                wb_robot_step(TIME_STEP);
            end
            fprintf('FILM: camera %d saved, failed = %d\n', film_cams(film_i), wb_supervisor_movie_failed());
            film_on = false;
            film_i = film_i + 1;
            if film_i > numel(film_cams)
                for iw = 1:10, wb_robot_step(TIME_STEP); end
                wb_supervisor_simulation_quit(0);
                wb_robot_step(TIME_STEP);
                more = false;
            else
                do_reset();
            end
        end
    end

    function film_view(cam, ts)
        switch cam
            case 1      % slow orbit over the north-west corner
                az = deg2rad(150 - 85 * quintic_scaling(ts, 78));
                look_at([6.6*cos(az) 6.6*sin(az) 4.1], [0.35 -0.75 0.95]);
            case 2      % pick point, from the east
                look_at([3.3 -0.9 2.05], [1.35 0.5 1.15]);
            case 3      % pack and slots, from the west
                look_at([-2.3 -0.35 2.35], [0.05 -1.6 0.95]);
            case 4      % camera on the tool
                Tc = wb_supervisor_node_get_pose(H.gripper).';
                e = Tc * [0; 0.75; -0.45; 1];  g = Tc * [0; 0; 0.32; 1];
                look_at(e(1:3).', g(1:3).');
            case 5      % high view over the pack line
                look_at([0.4 5.2 6.9], [0.4 -0.9 0.7]);
            otherwise   % whole station from the south-east
                look_at([8.6 -5.6 4.6], [0.2 -0.2 1.0]);
        end
    end

    function look_at(e, g)
        nv = wb_supervisor_node_get_from_def('VIEW');
        d = g - e;
        R = rot_z(atan2(d(2), d(1))) * rot_y(atan2(-d(3), hypot(d(1), d(2))));
        wb_supervisor_field_set_sf_vec3f(wb_supervisor_node_get_field(nv, 'position'), e);
        wb_supervisor_field_set_sf_rotation(wb_supervisor_node_get_field(nv, 'orientation'), rotm_to_axang(R));
    end

    function review_shots()
        % camera tour of the station for visual review (EVLINE_SHOTS=<time>)
        for id = 0:4, wb_supervisor_set_label(id, '', 0, 0, 0.01, [1 1 1], 1, 'Arial'); end
        cams = [ -5.6  4.9 4.3   0.4 -0.9 0.8 ;     % 1 main view
                  9.0 -8.0 6.5   0.0  0.0 0.8 ;     % 2 overview from south-east
                  0.0  9.0 2.6   0.5  2.9 1.4 ;     % 3 north fence / infeed
                 -9.0  1.5 2.4  -3.4  0.8 1.3 ;     % 4 west: cabinet, HMI, gate
                  0.0 -8.0 2.4   0.0 -2.75 1.3 ;    % 5 south fence
                  8.5  1.0 2.4   3.6  0.0 1.2 ;     % 6 east fence
                 -1.5  1.8 2.4   1.5  0.3 0.9 ;     % 7 robot at the infeed
                -16.0 12.0 7.0   2.0 -2.0 1.0 ;     % 8 hall
                  5.5  6.0 2.4   0.3 10.3 1.0 ;     % 9 forklift delivering a crate
                -11.5 -9.5 3.0 -16.0 -5.8 1.0 ;     % 10 forklift charging bay
                 -2.8  3.4 2.2  -5.5  6.0 1.0 ;     % 11 rework bench
                  9.0  4.0 4.5   9.0 12.6 2.0 ;     % 12 pallet racking
                 -2.0 -9.0 2.5   0.0 -2.75 1.4 ];   % 13 south fence signs (close)
        outd = fullfile(resdir, 'review');
        if ~exist(outd, 'dir'), mkdir(outd); end
        for c = 1:size(cams, 1)
            look_at(cams(c, 1:3), cams(c, 4:6));
            for iw = 1:3, wb_robot_step(TIME_STEP); end
            wb_supervisor_export_image(fullfile(outd, sprintf('view_%02d.png', c)), 90);
            wb_robot_step(TIME_STEP);
        end
        fprintf('REVIEW: %d views saved\n', size(cams, 1));
        for iw = 1:10, wb_robot_step(TIME_STEP); end
        wb_supervisor_simulation_quit(0);
        wb_robot_step(TIME_STEP);
    end

    function write_results()
        el = S.t_finished - S.t_start;
        Tt = table((1:4).', (1:4).', S.cycle_time(:), S.err_pos(:), S.err_z(:), S.err_yaw(:), ...
            'VariableNames', {'module', 'slot', 'cycle_time_s', 'position_error_mm', 'height_error_mm', 'yaw_error_deg'});
        writetable(Tt, fullfile(resdir, 'simulation_results.csv'));
        fid = fopen(fullfile(resdir, 'simulation_summary.txt'), 'w');
        fprintf(fid, 'ST-050 module-to-pack loading - Webots + MATLAB results (%s)\n', char(datetime('now')));
        fprintf(fid, 'modules placed            : %d / 4\n', S.placed);
        fprintf(fid, 'pack takt (arrival to exit): %.2f s\n', el);
        cs = mean(S.cycle_time(2:4));                   % module 1 also waits for the pack to arrive
        fprintf(fid, 'robot cycle per module    : %s s (module 1 includes the pack arrival)\n', sprintf('%.2f ', S.cycle_time));
        fprintf(fid, 'steady-state robot cycle  : %.2f s (modules 2-4)\n', cs);
        fprintf(fid, 'robot-limited throughput  : %.0f modules/h = %.1f packs/h\n', 3600/cs, 900/cs);
        fprintf(fid, 'station throughput        : %.1f packs/h (incl. pack transfer)\n', 3600/el);
        fprintf(fid, 'max placement error       : %.3f mm, yaw %.4f deg\n', max(S.err_pos), max(abs(S.err_yaw)));
        fprintf(fid, 'DH FK vs Webots flange    : %.2e mm, %.2e deg (max over %d poses at rest)\n', 1000*S.fk_err_pos, rad2deg(S.fk_err_rot), S.fk_checks);
        fprintf(fid, 'sensor timing check (mm)  : lag0 %.2f  lag1 %.2f  lag2 %.2f (max while moving)\n', 1000*S.lag_err);
        fclose(fid);
        type(fullfile(resdir, 'simulation_summary.txt'));
    end
end

function tf = is_null_ref(ptr)
% node references returned by calllib are lib.pointer objects
if isa(ptr, 'lib.pointer')
    tf = isNull(ptr);
else
    tf = isempty(ptr) || isequal(ptr, 0);
end
end
