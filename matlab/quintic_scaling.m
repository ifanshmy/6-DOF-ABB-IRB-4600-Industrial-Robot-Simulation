function [s, sd, sdd] = quintic_scaling(t, T)
%QUINTIC_SCALING  Rest-to-rest quintic time scaling s(t) in [0,1].
%   s = 10 tau^3 - 15 tau^4 + 6 tau^5, tau = t/T
%   Zero velocity and acceleration at both ends.
tau = min(max(t ./ T, 0), 1);
s   = 10*tau.^3 - 15*tau.^4 + 6*tau.^5;
sd  = (30*tau.^2 - 60*tau.^3 + 30*tau.^4) ./ T;
sdd = (60*tau - 180*tau.^2 + 120*tau.^3) ./ T.^2;
end
