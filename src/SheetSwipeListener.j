package com.qinglv.player;

import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;

/**
 * Swipe-down-to-dismiss for the full-screen player: dragging downward on the lyrics
 * card / cover / header area follows the finger with slight damping, fades the scrim,
 * and either springs back or dismisses the sheet when the drag passes the threshold
 * or has enough downward velocity.
 */
public class SheetSwipeListener implements View.OnTouchListener {
    public MainActivity act;
    public float downX;
    public float downY;
    public float startY;
    public float lastY;
    public float vy;
    public long lastTime;
    public boolean dragging;
    public float touchSlop;

    public SheetSwipeListener(MainActivity a) {
        act = a;
        touchSlop = (float) ViewConfiguration.get(a).getScaledTouchSlop();
    }

    public boolean onTouch(View v, MotionEvent ev) {
        if (act == null || !act.sheetOpen) { return false; }
        int action = ev.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            downX = ev.getRawX();
            downY = ev.getRawY();
            startY = act.sheetPanel.getTranslationY();
            lastY = downY;
            lastTime = ev.getEventTime();
            vy = 0.0f;
            dragging = false;
            return true;
        }
        if (action == MotionEvent.ACTION_MOVE) {
            float y = ev.getRawY();
            float x = ev.getRawX();
            float dy = y - downY;
            float dx = x - downX;
            if (!dragging) {
                if (dy > touchSlop && dy > Math.abs(dx) * 1.25f) {
                    dragging = true;
                    try { act.sheetPanel.animate().cancel(); } catch (Throwable e) { }
                    try { act.sheetPanel.stopFlow(); } catch (Throwable e1) { }
                }
            }
            if (dragging) {
                long now = ev.getEventTime();
                long dt = now - lastTime;
                if (dt > 0L) { vy = (y - lastY) / (float) dt; }
                lastY = y;
                lastTime = now;
                float h = (float) act.sheetPanel.getHeight();
                if (h <= 0.0f) { h = 800.0f; }
                float eff = dy - touchSlop;
                if (eff < 0.0f) { eff = 0.0f; }
                float shift = startY + eff;
                if (shift > h * 0.55f) { shift = h * 0.55f + (shift - h * 0.55f) * 0.65f; }
                act.sheetPanel.setTranslationY(shift);
                float prog = shift / h;
                if (prog > 1.0f) { prog = 1.0f; }
                act.sheetScrim.setAlpha(0.42f * (1.0f - prog * 0.85f));
            }
            return true;
        }
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            if (dragging) {
                dragging = false;
                float h = (float) act.sheetPanel.getHeight();
                if (h <= 0.0f) { h = 800.0f; }
                float shift = act.sheetPanel.getTranslationY();
                boolean dismiss = false;
                if (action == MotionEvent.ACTION_UP) {
                    if (shift > h * 0.16f || vy > 0.55f) { dismiss = true; }
                }
                if (dismiss) {
                    act.closeSheetFromSwipe();
                } else {
                    try {
                        act.sheetPanel.animate().cancel();
                        act.sheetPanel.animate().translationY(0.0f).setDuration(340L)
                                .setInterpolator(new IosSpringInterpolator(0.64f, 0.06f)).start();
                        act.sheetScrim.animate().alpha(0.42f).setDuration(220L).start();
                        act.updateAuroraFlow();
                    } catch (Throwable e) { }
                }
            }
            return true;
        }
        return true;
    }
}
