function R = rot_z(t)
%ROT_Z  Rotation matrix about z.
R = [cos(t) -sin(t) 0; sin(t) cos(t) 0; 0 0 1];
end
