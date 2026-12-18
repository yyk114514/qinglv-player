package com.qinglv.player;

import android.view.MotionEvent;
import android.view.View;
import android.view.animation.DecelerateInterpolator;
import android.view.animation.OvershootInterpolator;

/**
 * Tactile press feedback: a pressed button offers slight resistance (squashes down)
 * and springs back with overshoot on release, without consuming the touch event.
 */
public class PressScaleListener implements View.OnTouchListener {
    public float pressedScale;

    public PressScaleListener(float scale) {
        pressedScale = scale;
    }

    public boolean onTouch(View v, MotionEvent ev) {
        int a = ev.getActionMasked();
        if (a == MotionEvent.ACTION_DOWN) {
            try {
                v.animate().cancel();
                v.animate().scaleX(pressedScale).scaleY(pressedScale)
                        .setDuration(90L)
                        .setInterpolator(new DecelerateInterpolator(1.8f)).start();
            } catch (Throwable e) { }
        } else if (a == MotionEvent.ACTION_UP || a == MotionEvent.ACTION_CANCEL) {
            try {
                v.animate().cancel();
                v.animate().scaleX(1.0f).scaleY(1.0f)
                        .setDuration(280L)
                        .setInterpolator(new OvershootInterpolator(2.4f)).start();
            } catch (Throwable e2) { }
        }
        return false;
    }
}
