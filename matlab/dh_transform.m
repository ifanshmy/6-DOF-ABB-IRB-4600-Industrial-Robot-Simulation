function A = dh_transform(a, alpha, d, theta)
%DH_TRANSFORM  Standard DH homogeneous transform (Spong, eq. 3.10).
%   A = Rot_z(theta) * Trans_z(d) * Trans_x(a) * Rot_x(alpha)
ct = cos(theta); st = sin(theta);
ca = cos(alpha); sa = sin(alpha);
A = [ ct  -st*ca   st*sa   a*ct ;
      st   ct*ca  -ct*sa   a*st ;
      0    sa      ca      d    ;
      0    0       0       1    ];
end
