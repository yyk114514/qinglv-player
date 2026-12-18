package com.qinglv.player;

import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup.LayoutParams;
import android.view.ViewParent;
import android.view.animation.DecelerateInterpolator;
import android.view.animation.PathInterpolator;
import android.widget.AbsListView;
import android.widget.FrameLayout;

/**
 * List row with iOS-style swipe-left delete:
 *  - the row content (cover strip / title / favourite) sits on top and slides left;
 *  - the red delete button is anchored behind on the right, so it is progressively
 *    uncovered (occluded by the row card while partially swiped).
 */
public class SwipeRow extends FrameLayout implements View.OnClickListener, Runnable {
    public static SwipeRow openRow;

    public MainActivity act;
    public Track track;
    public View content;
    public View deleteBtn;
    public float maxOffset;
    public float offset;
    public boolean open;
    public boolean dragging;
    public boolean tracking;
    public boolean deleting;
    public boolean fromOpen;
    public float downX;
    public float downY;
    public float startOffset;
    public long lastTime;
    public float lastX;
    public float vx;
    public float touchSlop;
    public float delW;
    public float delRightMargin;

    public SwipeRow(MainActivity a) {
        super(a);
        act = a;
        touchSlop = (float) ViewConfiguration.get(a).getScaledTouchSlop();
        delW = (float) Ui.dp(a, 72.0f);
        delRightMargin = (float) Ui.dp(a, 6.0f);
        maxOffset = delW + delRightMargin;
        setClipChildren(true);
        setLayoutParams(new AbsListView.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
    }

    public void setLayers(View cont, View del) {
        content = cont;
        deleteBtn = del;
        FrameLayout.LayoutParams dlp = new FrameLayout.LayoutParams((int) delW, Ui.dp(act, 58.0f), Gravity.END | Gravity.CENTER_VERTICAL);
        dlp.rightMargin = (int) delRightMargin;
        del.setVisibility(View.INVISIBLE);
        del.setClickable(true);
        del.setFocusable(true);
        del.setOnClickListener(this);
        try { del.setOnTouchListener(new PressScaleListener(0.90f)); } catch (Throwable e0) { }
        addView(del, dlp);
        FrameLayout.LayoutParams clp = new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        if (Theme.dark) { clp.setMargins(0, Ui.dp(act, 5.0f), 0, Ui.dp(act, 5.0f)); }
        addView(cont, clp);
    }

    public View getContent() { return content; }

    public void bindTrack(Track t) {
        track = t;
        if (deleteBtn != null) {
            deleteBtn.setContentDescription(t != null ? ("删除 " + t.title) : "删除");
        }
    }

    public void resetSwipe() {
        tracking = false;
        dragging = false;
        open = false;
        deleting = false;
        fromOpen = false;
        offset = 0.0f;
        if (content != null) {
            try { content.animate().cancel(); } catch (Throwable e) { }
            content.setTranslationX(0.0f);
            content.setScaleX(1.0f);
            content.setScaleY(1.0f);
            content.setAlpha(1.0f);
        }
        if (deleteBtn != null) {
            try { deleteBtn.animate().cancel(); } catch (Throwable e2) { }
            deleteBtn.setAlpha(1.0f);
            deleteBtn.setScaleX(1.0f);
            deleteBtn.setScaleY(1.0f);
            deleteBtn.setVisibility(View.INVISIBLE);
        }
        if (openRow == this) { openRow = null; }
    }

    public void beginGesture(MotionEvent ev) {
        if (openRow != null && openRow != this) { openRow.closeAnimated(); }
        downX = ev.getX();
        downY = ev.getY();
        startOffset = content != null ? content.getTranslationX() : offset;
        offset = startOffset;
        fromOpen = open || offset < -0.5f;
        tracking = true;
        dragging = false;
        lastX = downX;
        lastTime = ev.getEventTime();
        vx = 0.0f;
        if (fromOpen && deleteBtn != null) { deleteBtn.setVisibility(View.VISIBLE); }
    }

    public boolean inDeleteArea(MotionEvent ev) {
        if (getWidth() <= 0) { return false; }
        return ev.getX() >= (float) getWidth() - maxOffset;
    }

    public void updateDrag(MotionEvent ev) {
        if (!tracking) { return; }
        float x = ev.getX();
        float y = ev.getY();
        float dx = x - downX;
        float dy = y - downY;
        if (!dragging) {
            if (Math.abs(dx) > touchSlop && Math.abs(dx) > Math.abs(dy) * 1.15f && (fromOpen || dx < 0.0f)) {
                dragging = true;
                ViewParent p = getParent();
                if (p != null) { p.requestDisallowInterceptTouchEvent(true); }
                if (deleteBtn != null) { deleteBtn.setVisibility(View.VISIBLE); }
            } else if (Math.abs(dy) > touchSlop && Math.abs(dy) > Math.abs(dx)) {
                tracking = false;
                return;
            }
        }
        if (dragging) {
            long now = ev.getEventTime();
            long dt = now - lastTime;
            if (dt > 0L) { vx = (x - lastX) / (float) dt; }
            lastX = x;
            lastTime = now;
            float raw = startOffset + dx;
            float no;
            if (startOffset >= -0.5f) {
                // Closing -> opening: slight resistance before half of the delete key is revealed;
                // after half, movement follows the finger directly so it can spring open.
                float mag = -raw;
                if (mag < 0.0f) { mag = 0.0f; }
                float half = maxOffset * 0.5f;
                float halfFinger = half / 0.78f;
                float out;
                if (mag <= halfFinger) { out = mag * 0.78f; }
                else { out = half + (mag - halfFinger); }
                if (out > maxOffset) { out = maxOffset; }
                no = -out;
            } else {
                // Open -> closing: direct follow with clamp at both ends
                no = raw;
                if (no > 0.0f) { no = 0.0f; }
                if (no < -maxOffset) { no = -maxOffset; }
            }
            offset = no;
            float frac = -offset / maxOffset;
            if (frac < 0.0f) { frac = 0.0f; }
            if (frac > 1.0f) { frac = 1.0f; }
            float sc = 1.0f - 0.018f * frac;
            if (content != null) {
                content.setTranslationX(offset);
                content.setScaleX(sc);
                content.setScaleY(sc);
            }
            if (deleteBtn != null) {
                if (offset < -0.5f) { deleteBtn.setVisibility(View.VISIBLE); }
                else { deleteBtn.setVisibility(View.INVISIBLE); }
            }
        }
    }

    public boolean onInterceptTouchEvent(MotionEvent ev) {
        int action = ev.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            beginGesture(ev);
            if (fromOpen) {
                if (inDeleteArea(ev)) { return false; }
                return true;
            }
            return false;
        }
        if (action == MotionEvent.ACTION_MOVE) {
            updateDrag(ev);
            return dragging;
        }
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            if (!dragging) { tracking = false; }
            return false;
        }
        return false;
    }

    public boolean onTouchEvent(MotionEvent ev) {
        int action = ev.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            beginGesture(ev);
            return true;
        }
        if (action == MotionEvent.ACTION_MOVE) {
            updateDrag(ev);
            return true;
        }
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            ViewParent p = getParent();
            if (p != null) { p.requestDisallowInterceptTouchEvent(false); }
            boolean wasDragging = dragging;
            dragging = false;
            tracking = false;
            if (wasDragging) {
                boolean shouldOpen = false;
                if (action == MotionEvent.ACTION_UP) {
                    if (vx < -0.35f) { shouldOpen = true; }
                    else if (vx > 0.35f) { shouldOpen = false; }
                    else { shouldOpen = offset < -maxOffset * 0.5f; }
                }
                snapTo(shouldOpen ? -maxOffset : 0.0f, true);
            } else if (fromOpen) {
                snapTo(0.0f, true);
            }
            return true;
        }
        return true;
    }

    public void snapTo(float target, boolean animate) {
        open = target < -0.5f;
        offset = target;
        if (open) { openRow = this; }
        else if (openRow == this) { openRow = null; }
        if (deleteBtn != null) { deleteBtn.setVisibility(View.VISIBLE); }
        if (content == null) { run(); return; }
        try { content.animate().cancel(); } catch (Throwable e) { }
        if (animate) {
            long dur = open ? 380L : 300L;
            float arrival = open ? 0.60f : 0.66f;
            float bounce = open ? 0.12f : 0.07f;
            content.animate().translationX(target).scaleX(1.0f).scaleY(1.0f)
                    .setDuration(dur)
                    .setInterpolator(new IosSpringInterpolator(arrival, bounce))
                    .withEndAction(this).start();
        } else {
            content.setTranslationX(target);
            content.setScaleX(1.0f);
            content.setScaleY(1.0f);
            run();
        }
    }

    public void closeAnimated() {
        if (content == null) { return; }
        if (!open && offset >= -0.5f) {
            if (deleteBtn != null) { deleteBtn.setVisibility(View.INVISIBLE); }
            return;
        }
        open = false;
        snapTo(0.0f, true);
    }

    public static void closeOpenRow() {
        SwipeRow r = openRow;
        if (r != null) {
            openRow = null;
            r.closeAnimated();
        }
    }

    public void run() {
        if (!open && offset > -0.5f && deleteBtn != null) {
            deleteBtn.setVisibility(View.INVISIBLE);
        }
    }

    public void performDelete() {
        if (deleting || track == null) { return; }
        deleting = true;
        if (openRow == this) { openRow = null; }
        open = false;
        offset = 0.0f;
        float w = getWidth() > 0 ? (float) getWidth() : 1080.0f;
        if (deleteBtn != null) {
            deleteBtn.setVisibility(View.VISIBLE);
            try {
                deleteBtn.animate().cancel();
                deleteBtn.animate().scaleX(1.08f).scaleY(1.08f).alpha(0.0f)
                        .setDuration(180L).setInterpolator(new DecelerateInterpolator(1.4f)).start();
            } catch (Throwable e) { }
        }
        if (content != null) {
            try { content.animate().cancel(); } catch (Throwable e2) { }
            content.animate().translationX(-w * 1.04f).scaleX(0.94f).scaleY(0.88f).alpha(0.0f)
                    .setDuration(230L).setInterpolator(new PathInterpolator(0.55f, 0.0f, 0.85f, 0.45f)).start();
        }
        if (act != null && act.uiHandler != null) {
            act.uiHandler.postDelayed(new DeleteRunnable(act, track), 220L);
        }
    }

    public void onClick(View v) {
        if (v == deleteBtn) { performDelete(); }
    }

    protected void onDetachedFromWindow() {
        if (content != null) { try { content.animate().cancel(); } catch (Throwable e) { } }
        if (deleteBtn != null) { try { deleteBtn.animate().cancel(); } catch (Throwable e2) { } }
        if (openRow == this) { openRow = null; }
        super.onDetachedFromWindow();
    }
}
