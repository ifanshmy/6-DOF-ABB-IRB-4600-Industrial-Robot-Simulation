function P = irb4600_params()
%IRB4600_PARAMS  Geometry, DH table and limits of the ABB IRB 4600-40/2.55.
%
%   P = IRB4600_PARAMS() returns a struct that is the single source of truth
%   for every kinematic calculation in this project (offline analysis and the
%   Webots controller use the same numbers).
%
%   Link lengths are taken from the joint anchors of the Webots model
%   "Irb4600-40.proto" (Webots R2025a). The flange sits 185 mm from the wrist
%   centre in that model; check the ABB drawing before using a real robot.
%
%   Standard (distal) Denavit-Hartenberg convention, Spong et al. (2020) Ch. 3:
%       A_i = Rot_z(theta_i) * Trans_z(d_i) * Trans_x(a_i) * Rot_x(alpha_i)
%       theta_i = q_i + theta_offset_i
%
%   Frame 0 = robot base (floor of the base casting, z up, x forward)
%   Frame 6 = tool flange "tool0" (z out of the flange). Frame 6 coincides with
%             the Webots "handSlot" frame, so the gripper is mounted on it.

% ---- raw joint anchors from Irb4600-40.proto (m) -------------------------
A.j1 = [0        0         0.159498];   % base  -> axis 1
A.j2 = [0.178445 -0.122498 0.334888];   % link1 -> axis 2
A.j3 = [-0.003447 -0.0267  1.095594];   % link2 -> axis 3
A.j4 = [0.340095 0.149198  0.174998];   % link3 -> axis 4
A.j5 = [0.929888 0         0       ];   % link4 -> axis 5
A.j6 = [0.125    0         0       ];   % link5 -> axis 6
A.flange = [0.06 0 0];                  % link6 -> handSlot (tool flange)
P.anchors = A;

% ---- DH parameters derived from the anchors ------------------------------
d1    = A.j1(3) + A.j2(3);                 % 0.494386  base to shoulder height
a1    = A.j2(1);                           % 0.178445  shoulder offset
a2    = hypot(A.j3(3), A.j3(1));           % 1.095599  upper arm
delta = atan2(-A.j3(1), A.j3(3));          % 0.003146  tilt of upper arm (rad)
a3    = A.j4(3);                           % 0.174998  elbow offset
d4    = A.j4(1) + A.j5(1);                 % 1.269983  forearm to wrist centre
d6    = A.j6(1) + A.flange(1);             % 0.185000  wrist centre to flange

%        a_i    alpha_i   d_i   theta_offset_i
P.DH = [ a1     -pi/2     d1    0            ;
         a2      0        0    -pi/2 - delta ;
         a3     -pi/2     0     delta        ;
         0       pi/2     d4    0            ;
         0      -pi/2     0     0            ;
         0       0        d6   -pi/2         ];

P.a1 = a1; P.a2 = a2; P.a3 = a3; P.d1 = d1; P.d4 = d4; P.d6 = d6;
P.delta = delta;
P.L3    = hypot(a3, d4);       % elbow-to-wrist-centre distance
P.gamma = atan2(d4, a3);       % angle of that distance relative to a3

% ---- joint limits (rad) - identical to the Webots motors -----------------
P.qmin = [-3.1415 -1.5708 -3.1415 -6.98132 -2.18166 -6.98132];
P.qmax = [ 3.1415  2.61799 1.309   6.98132  2.0944   6.98132];

% ---- axis speeds, ABB data sheet IRB 4600-40/2.55 ------------------------
P.vmax_deg = [175 175 175 250 250 360];          % deg/s
P.vmax     = deg2rad(P.vmax_deg);                 % rad/s
P.amax     = deg2rad([300 300 300 500 500 700]);  % rad/s^2 (assumed, heavy payload)
P.payload_max = 40;                               % kg

% ---- end effector: vacuum gripper (see protos/ModuleVacuumGripper.proto) --------
P.tool_length = 0.240;                 % flange face -> suction cup face (m)
P.tool_mass   = 11.5;                  % kg
P.T_flange_tcp = [eye(3) [0;0;P.tool_length]; 0 0 0 1];

% ---- motion program settings --------------------------------------------
P.speed_override = 0.60;   % joint moves at 60 % of axis maximum (heavy payload)
P.v_linear       = 0.30;   % m/s, vertical approach / retreat (MoveL)
P.v_linear_slow  = 0.12;   % m/s, last 40 mm of insertion into a slot
P.approach_height = 0.35;  % m above pick / place
P.vacuum_on_time  = 0.40;  % s, vacuum build-up dwell
P.vacuum_off_time = 0.30;  % s, blow-off dwell
end
