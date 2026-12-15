function R = rot_y(t)
%ROT_Y  Rotation matrix about y.
R = [cos(t) 0 sin(t); 0 1 0; -sin(t) 0 cos(t)];
end
