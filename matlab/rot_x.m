function R = rot_x(t)
%ROT_X  Rotation matrix about x.
R = [1 0 0; 0 cos(t) -sin(t); 0 sin(t) cos(t)];
end
