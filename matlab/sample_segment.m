function [q, done] = sample_segment(seg, t, q_prev, P)
%SAMPLE_SEGMENT  Joint set-point of a motion segment at time t into it.
%   joint  : quintic interpolation in joint space
%   linear : quintic interpolation of the TCP pose + closed-form IK each step
%   dwell / wait : hold q_prev
done = t >= seg.duration - 1e-9;
switch seg.type
    case 'joint'
        s = quintic_scaling(t, seg.duration);
        q = seg.q0 + s * (seg.q1 - seg.q0);
    case 'linear'
        s = quintic_scaling(t, seg.duration);
        Tb = interp_pose(seg.T0, seg.T1, s);
        [q, ok] = irb_ik(Tb, P, q_prev, P.T_flange_tcp);
        if ~ok
            error('sample_segment:ik', 'IK failed during %s', seg.name);
        end
    otherwise
        q = q_prev;
end
end
