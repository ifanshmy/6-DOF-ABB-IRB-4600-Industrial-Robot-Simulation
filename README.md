# 6-DOF ABB IRB 4600 – EV Battery Module Loading (Group 5)

**Implementation of a 6-DOF ABB IRB 4600 Industrial Robot Simulation for Battery Module Loading in EV Battery Pack Assembly**
KKMM4833 Manufacturing Automation, Webots R2025a + MATLAB R2026b.

Station **ST-050** of an EV battery pack line. An empty pack housing arrives on a pallet conveyor and is located by a stopper. An ABB IRB 4600-40/2.55 with a vacuum gripper takes four 26 kg battery modules off an infeed belt and puts each one into its slot in the pack. The full pack then travels on to ST-060 (bolting and busbar welding). The robot moves by the DH model, forward and inverse kinematics computed in `matlab/`. The same code runs the offline analysis and the Webots controller, so the maths in the report and the simulation are linked.

---

## 1. How to run

### Requirements
* Webots R2025a, from cyberbotics.com
* MATLAB R2019b or newer. The Robotics System Toolbox is optional and only used for a cross-check.
* An internet connection the first time Webots opens the world. It downloads the IRB 4600 model and the background from the Webots asset server, then caches them.
* MATLAB must be in your PATH. If Webots cannot start MATLAB, set the MATLAB command under **Tools → Preferences → Python/MATLAB** to `C:\Program Files\MATLAB\R2026b\bin\matlab.exe`.

### Run the simulation
1. Open `worlds/ev_battery_module_loading.wbt` in Webots.
2. Press **Play** (real-time). MATLAB starts in the background. The first start takes about 20–40 s while MATLAB loads the Webots library, and later starts are faster.
3. Watch what happens:
   * the empty pack arrives from ST-040, the stopper holds it, and lift-and-locate engages
   * the infeed belt moves module 1 up to the hard stop (the photo-eye turns green)
   * the robot does MoveJ to the approach point, MoveL down, vacuum ON (the gripper LED turns green), MoveL up, MoveJ over the slot, MoveL down with a slow last 40 mm, vacuum OFF
   * the belt brings the next module forward while the robot is away
   * after module 4, the stopper drops and the full pack leaves for ST-060
4. The on-screen dashboard shows the time, the state, the cycle time and the placement error for each module, and the DH-model-vs-Webots error.
5. **Reset**: click the 3D view and press **R**. The station goes back to its start state and runs again without restarting MATLAB. The Webots **Reset simulation** button also works, but it restarts MATLAB.
6. Press **S** to save a screenshot to `results/`.

Andon stack light: green = automatic run, amber steady = waiting for a part or the pack, amber blinking = pack complete and waiting for reset.

### Automatic test runs (optional)
Set an environment variable before starting Webots from a terminal:

```powershell
$env:EVLINE_AUTOTEST="1"; & "C:\Program Files\Webots\msys64\mingw64\bin\webots.exe" --mode=realtime --batch worlds\ev_battery_module_loading.wbt
```
`EVLINE_AUTOTEST=1` runs the whole pack, saves `results/auto_view_1..4.png`, presses reset, runs the pack again and quits. `EVLINE_FKTEST=1` runs 7 s, prints the DH-vs-Webots flange error at rest and quits.

### Run the calculations (report sections 4, 5 and 7)
```matlab
cd matlab
test_kinematics            % 5 self-checks, errors out if any fails
main_kinematics_analysis   % DH table, worked example, IK, Jacobian, cycle time, figures
```
Outputs go to `results/`: `dh_table.csv`, `jacobian_slot1.csv`, `predicted_cycle_times.csv`, `offline_trajectory.csv` and `figures/*.png`.

---

## 2. Project structure

| Path | Contents |
|---|---|
| `matlab/irb4600_params.m` | **Single source of truth**: DH table, joint limits, axis speeds, tool, motion settings |
| `matlab/irb_fk.m`, `dh_transform.m` | Forward kinematics (Spong standard DH) |
| `matlab/irb_fk_proto.m` | Independent FK built joint by joint from the Webots PROTO, used to check the DH table |
| `matlab/irb_ik.m` | Closed-form IK by wrist partitioning (8 solutions, picks the in-limit one closest to the current pose) |
| `matlab/irb_jacobian.m` | Geometric Jacobian and manipulability |
| `matlab/plan_module_cycle.m`, `sample_segment.m` | Motion program (MoveJ / MoveL / vacuum / WaitDI), quintic time scaling |
| `matlab/cell_layout.m` | Station layout: module and pack dimensions, slot positions, conveyors |
| `matlab/test_kinematics.m` | Verification tests |
| `matlab/main_kinematics_analysis.m` | All report numbers and figures (`figures/cell_layout_top.png`, `tcp_path_3d.png`, `joint_trajectories.png`, `joint_speeds.png`, `manipulability.png`, `workspace_section.png`) |
| `controllers/ev_loader_supervisor/` | MATLAB Webots controller (robot, gripper, both conveyors, andon, dashboard, results) |
| `worlds/ev_battery_module_loading.wbt` | The Webots world, **generated** by `tools/build_world.py`. Edit the script, not the .wbt |
| `tools/build_world.py` | Builds the world. Fence signs are placed from the fence panel geometry, so each one is centred on a panel and clamped to the mesh |
| `tools/review_shots.ps1` | Renders a 13-view camera tour to `results/review/` for visual checks |
| `protos/` | Props designed for this project (see §4) and their textures |
| `tools/generate_textures.py` | Draws every sign, label and material texture (Python + Pillow) |
| `tools/write_props.py` | Generates the smaller prop PROTOs |
| `results/` | Analysis and simulation outputs |

---

## 3. Kinematics (summary)

DH parameters, standard convention, θᵢ = qᵢ + offsetᵢ. Lengths come from the joint anchors of the Webots `Irb4600-40.proto`, which matches the ABB dimension drawing (495 / 175 / 1095 / 175 / 1270 mm):

| i | aᵢ [m] | αᵢ | dᵢ [m] | θ offset |
|---|---|---|---|---|
| 1 | 0.178445 | −90° | 0.494386 | 0 |
| 2 | 1.095599 | 0 | 0 | −90.18° |
| 3 | 0.174998 | −90° | 0 | +0.18° |
| 4 | 0 | +90° | 1.269983 | 0 |
| 5 | 0 | −90° | 0 | 0 |
| 6 | 0 | 0 | 0.185 | −90° |

The ±0.18° offsets come from a 3.4 mm tilt of the upper arm in the model. Frame 6 is the tool flange (the Webots handSlot). The TCP is 0.240 m further along z₆, at the face of the suction cups.

Verification (run `test_kinematics`):
1. DH FK vs the PROTO joint chain over 1000 random poses: error 1.5e-15 m. The 4.6 µrad rotation difference comes from rounding of 2π/3 in the PROTO file.
2. IK round trip over 1000 poses: error 3e-15 m.
3. Jacobian vs numerical derivative: 9e-8.
4. Every pick and place target is reachable inside the joint limits.
5. Robotics System Toolbox `rigidBodyTree` built from the same table: error 9e-16 m.
6. In the simulation, every time the arm is at rest the controller compares its DH flange pose with the pose Webots reports. The maximum is shown on screen and in `simulation_summary.txt` (0.000 mm).

Worked example (module 1 → slot 1): q = [−99.92, 25.04, −3.73, 0.00, 68.69, −9.92]°, TCP = [−0.325, −1.8575, 0.765] m in the base frame. det J = −2.42 and the condition number is 5.2, so the pose is well away from any singularity.

---

## 4. Props designed for this project

| PROTO | Real-world reference |
|---|---|
| `EVBatteryModule` | VDA-style 590 module, 12S2P, 24 prismatic NMC cells (173×45×115 mm), cast Al end plates, steel side straps, Cu/Al busbars, CSC cover, orange HV terminal covers, serial label with data matrix and UN3480 marking. 590×355×130 mm, 26 kg, 44.4 V, 4.44 kWh |
| `BatteryPackOnPallet` | Extruded aluminium pack tray: 4 slots of 610×375 mm, cooling-plate floor, gap-filler pads, lid flange with bolt holes, vehicle brackets, BJB compartment with contactors, HV connector, coolant ports, pack label. Sits on a fixture pallet with RFID tag |
| `BeltConveyor` | Module infeed: Al frame, ribbed rubber belt whose texture moves with the modules, drums, gear motor, hard stop with buffer, photo-eye and reflector, UHMW guides |
| `PalletChainConveyor` | Twin-strand pallet transfer system with moving chains, pallet guides, pneumatic stopper (animated), lift-and-locate unit, drive units |
| `ModuleVacuumGripper` | ISO 9409 adapter, tool changer, Al profile frame, 6 bellows cups, ejector + silencer, vacuum switch, hoses, status LED ring |
| `SafetyFence`, `LightCurtain`, `EmergencyStopPillar` | ISO 14120 mesh fence with an interlocked gate, type-4 light curtains at the conveyor openings, e-stops |
| `ControlCabinet`, `StackLight`, `HMIPanel` | Robot controller cabinet (RAL 7035), andon tower driven by the controller, operator panel with HMI screen and e-stop |
| `SignBoard` + textures | ANSI Z535 / ISO 7010-style DANGER / WARNING / CAUTION / NOTICE signs clamped onto the fence panels, PPE sign, station banner on a free-standing steel gantry, flow signs on posts, KPI and safety boards, first aid, forklift traffic and rack load notices |
| `FactoryHall`, `FloorMarking`, `FireExtinguisherStation`, `QuarantineContainer`, `ModuleCrate`, `RobotPedestal` | Hall with columns (with impact guards), trusses and high-bay lights; hazard tape, walkways and forklift aisle lines; free-standing lithium fire point; battery quarantine bin; Class 9 module crates; robot riser |
| `ElectricForklift` | 2.5 t electric counterbalance forklift: chassis, counterweight, overhead guard, seat, steering, levers, duplex mast with cylinder and chains, carriage, backrest, forks, work lights, beacon, blue warning spot. One delivers a module crate, one is parked on charge |
| `PalletRack`, `HandPalletTruck`, `ForkliftCharger` | Selective pallet racking (blue uprights, orange beams, mesh decks, column guards, load notice) with varied loads; hand pallet truck; wall charger and charging bay |
| `ReworkBench`, `WasteBinSet`, `CableDuct` | Module rework/MRB bench (ESD mat, tool board, monitor, task light, drawers, chair) with a module on it; colour-coded waste station including Li-ion waste; floor cable protector from the controller cabinet to the robot |
| `SafetyBarrier`, `Bollard`, `RollerShutterDoor`, `ExitDoor` | Pedestrian/forklift barriers with a gap at the operator panel, bollards, roller shutter door with jambs and controls, fire exits with lit signs |

All artwork is drawn by `tools/generate_textures.py`. No images were downloaded.

---

## 5. Notes for the report
* Sections 4 and 5 (Member B): the output of `main_kinematics_analysis` items 1–5 and `figures/workspace_section.png`.
* Sections 6 and 7 (Member A): §1 and §4 of this file, `results/simulation_results.csv`, `results/simulation_summary.txt`, `results/auto_view_*.png`, `figures/joint_trajectories.png`, `figures/tcp_path_3d.png`.
* Joint angles of one placement pose for Member B: see the worked example above.
* Physics: `WorldInfo` uses `CFM 1e-9` and `ERP 0.6`. With the Webots defaults, the heavy IRB 4600 links sag by about 4.7 mm in the ODE joint constraints, and the joints chatter. With the stiffer settings, the simulated flange matches the DH forward kinematics exactly.
* `ModuleVacuumGripper` must not be called `VacuumGripper`, because that is a built-in Webots device node. With that name, Webots silently puts an invisible device in the hand slot.
* Gripping is modelled kinematically. While the vacuum is on, the module follows the TCP that the DH model computes from the measured joint angles. This is the usual way to model a vacuum gripper for cycle-time and accuracy studies, and it keeps the simulation deterministic.
