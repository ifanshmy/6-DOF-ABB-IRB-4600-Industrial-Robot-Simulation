function L = cell_layout()
%CELL_LAYOUT  Nominal layout of station ST-050 (world frame, metres, z up).
%   These numbers match worlds/ev_battery_module_loading.wbt. The Webots
%   controller reads the live poses of the nodes, the offline analysis uses
%   these nominal values; both use the same planner.

% ---- battery module (VDA-style prismatic module, 12S2P) -------------------
L.module.length = 0.590;        % x
L.module.width  = 0.355;        % y
L.module.height = 0.130;        % z
L.module.mass   = 26.0;         % kg (24 cells x 0.95 kg + housing)
L.module.cells  = 24;           % 2 rows x 12 prismatic cells, 173 x 45 x 115 mm
L.module.voltage = 44.4;        % V nominal (12S x 3.7 V)
L.module.capacity = 100;        % Ah (2P x 50 Ah)
L.module.energy = 4.44;         % kWh

% ---- robot ---------------------------------------------------------------
L.robot.base = [0 0 0.20];      % on a 200 mm steel pedestal
L.robot.yaw  = 0;
L.T_world_base = [rot_z(L.robot.yaw) L.robot.base(:); 0 0 0 1];

% ---- infeed belt conveyor (modules travel in -y) -------------------------
L.infeed.x        = 1.55;
L.infeed.top_z    = 0.85;
L.infeed.y_start  = 6.50;
L.infeed.y_end    = 0.10;
L.infeed.pick_y   = 0.45;       % module centre at the hard stop
L.infeed.speed    = 0.30;       % m/s
L.infeed.module_y0 = [2.2 3.2 4.2 5.2];   % initial module positions
L.infeed.module_yaw = -pi/2;    % module x axis points along the flow (-y)

% ---- pack transfer conveyor (twin-strand chain, packs travel in +x) ------
L.pack.y          = -1.65;
L.pack.conv_top_z = 0.75;
L.pack.pallet_h   = 0.06;
L.pack.z          = L.pack.conv_top_z + L.pack.pallet_h;   % housing bottom 0.81
L.pack.x_start    = -5.0;
L.pack.x_station  = 0.0;
L.pack.x_end      = 5.0;
L.pack.speed      = 0.40;       % m/s
L.pack.floor      = 0.025;      % cooling plate top above housing bottom
L.pack.slot = [ -0.325 -0.2075 ;  % slot 1 (far row, left)
                 0.325 -0.2075 ;  % slot 2 (far row, right)
                -0.325  0.2075 ;  % slot 3 (near row, left)
                 0.325  0.2075 ]; % slot 4 (near row, right)
L.pack.slot_size = [0.610 0.375]; % 10 mm clearance on each side
L.pack.module_yaw = 0;

% ---- derived poses -------------------------------------------------------
L.T_pick_module = [rot_z(L.infeed.module_yaw) [L.infeed.x; L.infeed.pick_y; L.infeed.top_z]; 0 0 0 1];
L.T_pack_station = [eye(3) [L.pack.x_station; L.pack.y; L.pack.z]; 0 0 0 1];
L.T_module_tcp = [rot_x(pi) [0;0;L.module.height]; 0 0 0 1];   % cups on the top face
for k = 1:4
    L.T_pack_slot{k} = [rot_z(L.pack.module_yaw) [L.pack.slot(k,:).'; L.pack.floor]; 0 0 0 1];
end

% ---- robot postures ------------------------------------------------------
L.q_rest = zeros(1,6);
L.q_home = deg2rad([0 -10 10 0 90 0]);   % compact ready pose above the cell
end
