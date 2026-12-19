function plot_dh_frames(outfile)
%PLOT_DH_FRAMES  Side view of the IRB 4600 at q = 0 with every DH frame.
%   Red arrow = x axis, blue arrow = z axis, circle = axis normal to the page.
P = irb4600_params();
[~, Ta] = irb_fk(zeros(1,6), P);
T = cat(3, eye(4), Ta, Ta(:,:,6) * P.T_flange_tcp);
f = figure('Visible', 'off', 'Position', [0 0 1200 900], 'Color', 'w');
try, f.Theme = 'light'; catch, end
hold on; axis equal; grid on; box off;
p = squeeze(T([1 3], 4, :));
chain = [[0;0] [0; P.d1] p(:,2:end)];
plot(chain(1,:), chain(2,:), '-', 'Color', [1 0.55 0.1 0.45], 'LineWidth', 14);
plot(p(1,:), p(2,:), 'ko', 'MarkerFaceColor', 'k', 'MarkerSize', 6);

lbl = {'0 base','1 shoulder','2 elbow','3','4 and 5, wrist centre','','6 flange','TCP'};
off = [0.06 -0.07; 0.06 -0.08; 0.06 -0.08; -0.14 0.06; -0.46 -0.11; 0 0; -0.04 -0.11; -0.02 -0.11];
for i = 1:8
    if i == 6, continue, end            % frame 5 shares its origin with frame 4
    draw_axis(p(:,i), T([1 3],1,i), T(2,1,i), [0.85 0.1 0.1]);
    draw_axis(p(:,i), T([1 3],3,i), T(2,3,i), [0.1 0.3 0.85]);
    text(p(1,i)+off(i,1), p(2,i)+off(i,2), lbl{i}, 'FontSize', 12, 'FontWeight', 'bold');
end
dim = @(x, z, s) text(x, z, s, 'FontSize', 11, 'Color', [0.3 0.3 0.3]);
dim(-0.36, 0.25, sprintf('d_1 = %.3f', P.d1));
dim(-0.02, 0.60, sprintf('a_1 = %.3f', P.a1));
dim(-0.20, 1.10, sprintf('a_2 = %.3f', P.a2));
dim(-0.20, 1.69, sprintf('a_3 = %.3f', P.a3));
dim( 0.75, 1.84, sprintf('d_4 = %.3f', P.d4));
dim( 1.47, 1.93, sprintf('d_6 = %.3f', P.d6));
h(1) = plot(nan, nan, '-', 'Color', [0.85 0.1 0.1], 'LineWidth', 2.5);
h(2) = plot(nan, nan, '-', 'Color', [0.1 0.3 0.85], 'LineWidth', 2.5);
legend(h, {'x axis', 'z axis (circle = out of / into the page)'}, 'Location', 'southeast');
xlabel('x [m]'); ylabel('z [m]');
title('DH frames of the IRB 4600-40/2.55 at q = 0 (side view, lengths in m)');
xlim([-0.45 2.15]); ylim([-0.2 2.15]);
exportgraphics(f, outfile, 'Resolution', 150);
end

function draw_axis(p, v, vy, col)
if norm(v) > 0.5
    quiver(p(1), p(2), 0.17*v(1), 0.17*v(2), 0, 'Color', col, 'LineWidth', 2.5, 'MaxHeadSize', 0.8);
elseif abs(vy) > 0.5
    plot(p(1), p(2), 'o', 'Color', col, 'MarkerSize', 15, 'LineWidth', 2);
end
end
