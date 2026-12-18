package com.qinglv.player;

import android.animation.TimeInterpolator;

/**
 * iOS-like spring curve for sheet open/close:
 *  - smoothly eases toward the target by `arrival` fraction of the duration;
 *  - then dips slightly below the target (progress < 1) and settles back,
 *    producing a soft "rebound" tail without overshooting past the resting edge.
 */
public class IosSpringInterpolator implements TimeInterpolator {
    public float arrival; // 0..1: fraction of time to first reach target
    public float bounce;  // 0..1: tail dip amplitude (as fraction of total travel)

    public IosSpringInterpolator(float arrivalFrac, float bounceFrac) {
        arrival = arrivalFrac;
        bounce = bounceFrac;
    }

    public float getInterpolation(float t) {
        if (t <= 0.0f) { return 0.0f; }
        if (t >= 1.0f) { return 1.0f; }
        if (t < arrival) {
            float u = t / arrival;
            // smoothstep: gentle start, fast middle, soft landing
            return u * u * (3.0f - 2.0f * u);
        }
        float v = (t - arrival) / (1.0f - arrival);
        float s = (float) Math.sin(Math.PI * (double) v);
        // progress dips below 1: sheet moves slightly downward (rebound) then settles
        return 1.0f - bounce * s * s;
    }
}
