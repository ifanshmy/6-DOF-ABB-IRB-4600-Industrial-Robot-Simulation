<p align="center"><img src="docs/media/banner.jpg" alt="EV Battery Module Loading with a 6-DOF ABB IRB 4600" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/Webots-R2025a-0e1b2c?style=flat-square" alt="Webots R2025a">
  <img src="https://img.shields.io/badge/MATLAB-R2026b-ff6e14?style=flat-square" alt="MATLAB R2026b">
  <img src="https://img.shields.io/badge/Robot-ABB%20IRB%204600--40%2F2.55-0e1b2c?style=flat-square" alt="ABB IRB 4600-40/2.55">
  <img src="https://img.shields.io/badge/Course-KKMM4833-ff6e14?style=flat-square" alt="KKMM4833">
</p>

<p align="center">
  <a href="#video">Video</a> &nbsp;|&nbsp;
  <a href="#process">Process</a> &nbsp;|&nbsp;
  <a href="#system">System</a> &nbsp;|&nbsp;
  <a href="#kinematics">Kinematics</a> &nbsp;|&nbsp;
  <a href="#results">Results</a> &nbsp;|&nbsp;
  <a href="#station">Station</a> &nbsp;|&nbsp;
  <a href="#run-it">Run it</a> &nbsp;|&nbsp;
  <a href="#limits">Limits</a>
</p>

An EV battery pack is built from heavy modules. This project simulates one station of that line: an ABB IRB 4600 picks four 26 kg modules from a conveyor and loads them into a pack housing. The robot moves with forward and inverse kinematics that we derived and coded in MATLAB, not with a built-in solver.

<p align="center"><img src="docs/media/results.svg" alt="4 of 4 modules placed, 13.7 s robot cycle, 0.29 mm placement error, 0.0004 mm model error, 37.5 kg payload" width="100%"></p>

## Video

<p align="center"><a href="docs/media/multiview.mp4"><img src="docs/media/multiview.webp" alt="One complete cycle seen from six cameras" width="100%"></a></p>
<p align="center"><em>One complete run from six cameras, 5x speed.</em></p>

| File | Content |
|---|---|
| [**film.mp4**](docs/media/film.mp4) | Edited film with captions, 1080p |
| [**multiview.mp4**](docs/media/multiview.mp4) | Full run, six views side by side, real time |

<table>
  <tr>
    <td width="33%"><img src="docs/media/loop_pick.webp" alt="Robot picking a module"><br><b>Pick</b><br>Six vacuum cups grip the module.</td>
    <td width="33%"><img src="docs/media/loop_place.webp" alt="Robot placing a module"><br><b>Place</b><br>The last 40 mm run at 0.12 m/s.</td>
    <td width="33%"><img src="docs/media/loop_tool.webp" alt="View from the gripper"><br><b>Tool camera</b><br>One cycle seen from the gripper.</td>
  </tr>
</table>

## Process

<table>
  <tr>
    <td width="33%"><img src="docs/media/step1_arrive.jpg" alt="Pack arrives"><br><b>1. Arrive</b><br>The empty pack rolls in and is locked at the stopper.</td>
    <td width="33%"><img src="docs/media/step2_pick.jpg" alt="Pick"><br><b>2. Pick</b><br>A photo-eye confirms the module, then the vacuum turns on.</td>
    <td width="33%"><img src="docs/media/step3_transfer.jpg" alt="Transfer"><br><b>3. Transfer</b><br>All joints start and stop together.</td>
  </tr>
  <tr>
    <td><img src="docs/media/step4_place.jpg" alt="Place"><br><b>4. Place</b><br>The module goes straight down into its slot.</td>
    <td><img src="docs/media/step5_full.jpg" alt="Full pack"><br><b>5. Repeat</b><br>Steps 2 to 4 run until four slots are full.</td>
    <td><img src="docs/media/step6_leave.jpg" alt="Pack leaves"><br><b>6. Release</b><br>The stopper drops and the conveyor takes the pack away.</td>
  </tr>
</table>

## System

```mermaid
flowchart LR
    P["Parameters<br/>DH table, limits, layout"] --> K["Kinematics<br/>FK, IK, Jacobian"]
    K --> T["Motion planner<br/>joint and straight-line moves"]
    T --> A["Offline analysis<br/>tests, figures, cycle time"]
    T --> C["Webots controller<br/>16 ms loop"]
    C <--> W["Webots station<br/>robot, gripper, conveyors"]
    W --> R["Results<br/>error, cycle time"]
    A -. "compared" .- R
    classDef m fill:#ff6e14,stroke:#b94a05,color:#ffffff
    classDef w fill:#0e1b2c,stroke:#42597a,color:#ffffff
    class P,K,T,A m
    class C,W,R w
```

The analysis and the controller call the same MATLAB functions, so the maths below is the maths that moves the robot.

| Item | Value |
|---|---|
| Robot | ABB IRB 4600-40/2.55, 6 axes, 2.55 m reach, 40 kg payload |
| Module | 590 x 355 x 130 mm, 26 kg, 12S2P, 44.4 V, 4.44 kWh |
| Pack | 4 slots of 610 x 375 mm, 177.6 V, 17.8 kWh |
| Gripper | 6-cup vacuum tool, 11.5 kg |
| Safety | 2.2 m fence, interlocked gate, light curtains, e-stops |

## Kinematics

### DH parameters

<table>
  <tr>
    <td width="52%"><img src="results/figures/dh_frames.png" alt="DH frames drawn on the robot"></td>
    <td>

| i | a (m) | α | d (m) | θ |
|:-:|--:|--:|--:|:--|
| 1 | 0.1784 | −90° | 0.4944 | q₁ |
| 2 | 1.0956 | 0° | 0 | q₂ − 90.18° |
| 3 | 0.1750 | −90° | 0 | q₃ + 0.18° |
| 4 | 0 | 90° | 1.2700 | q₄ |
| 5 | 0 | −90° | 0 | q₅ |
| 6 | 0 | 0° | 0.1850 | q₆ − 90° |

Standard convention. Lengths come from the Webots IRB 4600 model. The 0.18° offset is a small tilt of the upper arm in that model. The cup face (TCP) is 0.240 m beyond frame 6.

</td>
  </tr>
</table>

### Forward kinematics

```math
T_0^6 = \prod_{i=1}^{6} A_i ,\qquad
A_i = \begin{bmatrix}
c_{\theta_i} & -s_{\theta_i}c_{\alpha_i} & s_{\theta_i}s_{\alpha_i} & a_i c_{\theta_i}\\
s_{\theta_i} & c_{\theta_i}c_{\alpha_i} & -c_{\theta_i}s_{\alpha_i} & a_i s_{\theta_i}\\
0 & s_{\alpha_i} & c_{\alpha_i} & d_i\\
0 & 0 & 0 & 1
\end{bmatrix}
```

### Inverse kinematics

The last three axes meet at one point, so position and orientation are solved separately.

| Step | Solve | Equation |
|:-:|---|---|
| 1 | Wrist centre | $p_w = p_6 - d_6 z_6$ |
| 2 | Base joint | $q_1 = \mathrm{atan2}(y_w, x_w)$ |
| 3 | Shoulder and elbow | $\cos\psi = \dfrac{r^2 + s^2 - a_2^2 - L_3^2}{2 a_2 L_3}$ |
| 4 | Wrist joints | $R_3^6 = (R_0^3)^T R_0^6$ |

Here $r$ and $s$ are the horizontal and vertical distances from shoulder to wrist centre, and $L_3 = \sqrt{a_3^2 + d_4^2}$. This gives up to eight solutions. The code keeps the one inside the joint limits that is closest to the current pose.

### Jacobian

```math
J_i = \begin{bmatrix} z_{i-1} \times (p_e - o_{i-1}) \\ z_{i-1} \end{bmatrix},\qquad w = \sqrt{\det(JJ^T)}
```

A singularity means $w = 0$. Along the whole path $w$ stays above 1.76.

<details>
<summary><b>Worked example: module 1 into slot 1</b></summary>

<br>

| Quantity | Value |
|---|---|
| Target TCP in the base frame | (−0.3250, −1.8575, 0.7650) m, tool pointing down |
| Wrist centre | (−0.3250, −1.8575, 1.1900) m |
| r, s, L₃ | 1.7073 m, 0.6956 m, 1.2820 m |
| cos ψ | 0.1975 |
| Joint angles q₁ to q₆ | −99.92°, 25.04°, −3.73°, 0.00°, 68.69°, −9.92° |
| FK of those angles minus target | 7 × 10⁻¹⁶ m |
| det J, condition number | −2.42, 5.2 |

Of the eight solutions, four are inside the joint limits. Run `main_kinematics_analysis` to print every matrix.

</details>

## Results

| Module | Predicted cycle (s) | Simulated cycle (s) | Position error (mm) |
|:-:|--:|--:|--:|
| 1 | 13.41 | 20.27 * | 0.292 |
| 2 | 13.71 | 13.70 | 0.292 |
| 3 | 13.76 | 13.74 | 0.292 |
| 4 | 13.71 | 13.70 | 0.292 |

\* Module 1 also waits for the pack to arrive.

| Throughput | Value |
|---|---|
| Full pack, arrival to exit | 76.7 s |
| Station output | 46.9 packs/h |
| Robot alone, no waiting | 263 modules/h |

<table>
  <tr>
    <td width="50%"><img src="results/figures/joint_trajectories.png" alt="Joint angles over time"><br>Joint angles while loading four modules</td>
    <td width="50%"><img src="results/figures/joint_speeds.png" alt="Joint speeds over time"><br>Joint speeds, capped at 60 % of the ABB rating</td>
  </tr>
  <tr>
    <td><img src="results/figures/tcp_path_3d.png" alt="TCP path in 3D"><br>Path of the gripper from pick point to each slot</td>
    <td><img src="results/figures/workspace_section.png" alt="Robot workspace"><br>All targets sit well inside the workspace</td>
  </tr>
</table>

### How we checked the maths

The DH model also gives the same working range as the ABB data sheet:

| Wrist centre, arm stretched | DH model | ABB data sheet |
|---|--:|--:|
| Maximum reach | 2.556 m | 2.552 m |
| Maximum height | 2.872 m | 2.872 m |

Numerical checks:

| Check | Largest error | Result |
|---|--:|:-:|
| DH model against the Webots joint chain, 1000 poses | 1.5 × 10⁻¹⁵ m | Pass |
| IK then FK returns the same pose, 1000 poses | 2.7 × 10⁻¹⁵ m | Pass |
| Jacobian against a numerical derivative | 8.7 × 10⁻⁸ | Pass |
| All pick and place targets inside joint limits | | Pass |
| Same DH table in MATLAB Robotics System Toolbox | 8.9 × 10⁻¹⁶ m | Pass |
| DH model against the running simulation, 1528 samples at rest | 4.2 × 10⁻⁷ m | Pass |

## Station

<p align="center"><img src="docs/media/station_hall.jpg" alt="Overview of the factory hall" width="100%"></p>

<table>
  <tr>
    <td width="33%"><img src="docs/media/station_module.jpg" alt="Battery module on the conveyor"><br><b>Battery module</b><br>24 cells, busbars, HV covers, serial label</td>
    <td width="33%"><img src="docs/media/station_signs.jpg" alt="Safety signs on the fence"><br><b>Guarding</b><br>Fence, signs and light curtains</td>
    <td width="33%"><img src="docs/media/station_control.jpg" alt="Controller cabinet and operator panel"><br><b>Control</b><br>Cabinet, operator panel, signal tower</td>
  </tr>
  <tr>
    <td><img src="docs/media/station_forklift.jpg" alt="Forklift with a module crate"><br><b>Logistics</b><br>Forklift, racking, marked walkways</td>
    <td><img src="docs/media/station_rework.jpg" alt="Rework bench"><br><b>Rework</b><br>ESD bench for rejected modules</td>
    <td><img src="results/figures/cell_layout_top.png" alt="Station layout from above"><br><b>Layout</b><br>Every target is within the 2.55 m reach</td>
  </tr>
</table>

The robot model comes from Webots. The other 31 station models and all the signs were made for this project.

## Run it

**You need:** Webots R2025a, MATLAB on the system PATH, and internet on the first start (Webots downloads the robot model).

| Goal | Do this |
|---|---|
| Watch the station | Open `worlds/ev_battery_module_loading.wbt` and press **Play**. MATLAB takes up to 40 s to start. |
| Run it again | Click the 3D view and press **R** |
| Save a screenshot | Click the 3D view and press **S** |
| Repeat the calculations | In MATLAB: `cd matlab`, then `main_kinematics_analysis` |
| Run only the checks | In MATLAB: `cd matlab`, then `test_kinematics` |

> [!IMPORTANT]
> Do not save the world from the Webots window after a run. That stores the modules in their final position. To restore it, run `py -3 tools/build_world.py`.

<details>
<summary><b>Repository layout</b></summary>

<br>

| Folder | Content |
|---|---|
| `matlab/` | DH table, FK, IK, Jacobian, motion planner, tests, analysis |
| `controllers/` | MATLAB controller that runs the station in Webots |
| `worlds/` | The Webots world |
| `protos/` | 3D models and textures of the station |
| `results/` | Tables and figures produced by the code |
| `tools/` | Scripts that build the world, textures and videos |
| `docs/media/` | Images and videos on this page |

</details>

## Limits

| Simplification | What it means |
|---|---|
| The vacuum grip is not a force model | The module follows the gripper while the vacuum is on. Cup force and slipping are not tested. |
| Placement error is a simulator value | It comes from the arm settling. For comparison, ABB rates the real robot's repeatability at 0.05 to 0.06 mm. |
| Payload is close to the limit | 37.5 kg is 94 % of the rating. A real design must also check the load diagram for centre of gravity. |
| Joint accelerations are assumed | ABB does not list them in the data sheet, so the real cycle time may differ. |
| No automatic collision check | Clearance was checked by eye and by the safe travel height. |
| Wall boards are decoration | Output and quality figures on the shift board in the hall are made up. |

## References

1. M. W. Spong, S. Hutchinson, M. Vidyasagar, *Robot Modeling and Control*, 2nd ed., Wiley, 2020.
2. ABB Robotics, [IRB 4600 data sheet](https://library.e.abb.com/public/e8aea76a73a738e1c1257b130057a58c/ROB0109EN_F%20LR.pdf).
3. ABB Robotics, [IRB 4600 product specification, 3HAC080366](https://library.e.abb.com/public/b3ef096c0ce74d2382eb2ddeadae17c1/3HAC080366%20PS%20IRB%204600%20on%20OmniCore-en.pdf).
4. Cyberbotics, [Webots documentation](https://cyberbotics.com/doc/guide/index).

<p align="center"><sub>Group 5, KKMM4833 Manufacturing Automation</sub></p>
