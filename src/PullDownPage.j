package com.qinglv.player;

import android.content.Context;
import android.view.MotionEvent;
import android.view.ViewConfiguration;
import android.widget.ListView;

/**
 * Main page container: draw squircle background and support pull-down
 * (drag down at top of list -> page shrinks/pulls down with rounded corners).
 * On release the page smoothly returns to rest without any rebound. All corner
 * geometry uses Path + cubic Bezier.
 */
public class PullDownPage extends SquircleCard implements Runnable {
    public ListView scrollView;
    public boolean pullEnabled;
    public float touchSlop;
    public float downX;
    public float downY;
    public boolean tracking;
    public boolean dragging;
    public boolean animating;
    public long animStartNanos;
    public float animStartPull;
    public float maxPull;
    public float density;

    public PullDownPage(Context c) {
        super(c, Theme.bg, 0.0f);
        density = c.getResources().getDisplayMetrics().density;
        touchSlop = (float) ViewConfiguration.get(c).getScaledTouchSlop();
        maxPull = 72.0f * density;
        pullEnabled = true;
    }

    public boolean canPullDown() {
        if (!pullEnabled) { return false; }
        if (scrollView != null && scrollView.canScrollVertically(-1)) { return false; }
        return true;
    }

    public void applyDrag(float rawDy) {
        if (rawDy < 0.0f) { rawDy = 0.0f; }
        // smooth rubber-band resistance: asymptotically approaches 2 * maxPull
        float p = (2.0f * maxPull * rawDy) / (rawDy + 2.0f * maxPull);
        setPullVisual(p);
    }

    public void setPullVisual(float p) {
        if (p < 0.0f) { p = 0.0f; }
        float t = p / maxPull;
        if (t > 1.0f) { t = 1.0f; }
        float sc = 1.0f - 0.035f * t;
        setTranslationY(p);
        setScaleX(sc);
        setScaleY(sc);
        setCornerRadius(32.0f * density * t);
    }

    public void beginRelease() {
        removeCallbacks(this);
        animStartPull = getTranslationY();
        if (animStartPull < 1.0f) {
            animating = false;
            setPullVisual(0.0f);
            return;
        }
        animStartNanos = System.nanoTime();
        animating = true;
        postOnAnimation(this);
    }

    public void resetPull() {
        animating = false;
        dragging = false;
        tracking = false;
        removeCallbacks(this);
        setPullVisual(0.0f);
    }

    public void run() {
        if (!animating) { return; }
        float elapsed = (float) (System.nanoTime() - animStartNanos) / 1000000000.0f;
        float total = 0.32f;
        if (elapsed >= total) {
            animating = false;
            setPullVisual(0.0f);
            return;
        }
        float u = elapsed / total;
        float inv = 1.0f - u;
        float e = 1.0f - inv * inv * inv; // smooth ease-out, no rebound
        float p = animStartPull * (1.0f - e);
        setPullVisual(p);
        postOnAnimation(this);
    }

    public boolean onInterceptTouchEvent(MotionEvent ev) {
        int action = ev.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            if (animating) { resetPull(); }
            downX = ev.getRawX();
            downY = ev.getRawY();
            tracking = true;
            dragging = false;
            return false;
        }
        if (!tracking) { return false; }
        if (action == MotionEvent.ACTION_MOVE) {
            float dx = ev.getRawX() - downX;
            float dy = ev.getRawY() - downY;
            if (!dragging) {
                if (dy > touchSlop && dy > Math.abs(dx)) {
                    if (canPullDown()) {
                        dragging = true;
                        removeCallbacks(this);
                        animating = false;
                        return true;
                    }
                    tracking = false;
                } else if (Math.abs(dx) > touchSlop || dy < -touchSlop) {
                    tracking = false;
                }
            }
            return dragging;
        }
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            if (dragging) {
                beginRelease();
                dragging = false;
                tracking = false;
                return true;
            }
            tracking = false;
        }
        return false;
    }

    public boolean onTouchEvent(MotionEvent ev) {
        int action = ev.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            if (animating) { resetPull(); }
            downX = ev.getRawX();
            downY = ev.getRawY();
            tracking = true;
            dragging = false;
            return true;
        }
        if (action == MotionEvent.ACTION_MOVE) {
            if (tracking && !dragging) {
                float dx = ev.getRawX() - downX;
                float dy = ev.getRawY() - downY;
                if (dy > touchSlop && dy > Math.abs(dx) && canPullDown()) {
                    dragging = true;
                    removeCallbacks(this);
                    animating = false;
                }
            }
            if (dragging) {
                applyDrag(ev.getRawY() - downY);
            }
            return true;
        }
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            if (dragging) { beginRelease(); }
            dragging = false;
            tracking = false;
            return true;
        }
        return true;
    }

    protected void onDetachedFromWindow() {
        animating = false;
        removeCallbacks(this);
        super.onDetachedFromWindow();
    }
}
