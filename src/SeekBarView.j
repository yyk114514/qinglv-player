package com.qinglv.player;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Paint.Style;
import android.graphics.Paint.Cap;
import android.view.MotionEvent;
import android.view.View;
import android.view.View.MeasureSpec;

public class SeekBarView extends View {
    public MainActivity act;
    public float fraction;
    public boolean dragging;
    public Paint trackPaint;
    public Paint activePaint;
    public Paint thumbPaint;
    public Paint thumbStrokePaint;
    public float thumbR;
    public float pad;

    public SeekBarView(Context c, MainActivity act) {
        super(c);
        this.act = act;
        trackPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        trackPaint.setStyle(Style.STROKE);
        trackPaint.setStrokeCap(Cap.ROUND);
        trackPaint.setStrokeWidth(Ui.dp(c, 5.0f));
        activePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        activePaint.setStyle(Style.STROKE);
        activePaint.setStrokeCap(Cap.ROUND);
        activePaint.setStrokeWidth(Ui.dp(c, 5.0f));
        thumbPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        thumbPaint.setStyle(Style.FILL);
        thumbStrokePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        thumbStrokePaint.setStyle(Style.FILL);
        thumbR = Ui.dp(c, 8.0f);
        pad = Ui.dp(c, 12.0f);
        setClickable(true);
    }

    public void setFraction(float f) {
        if (dragging) { return; }
        if (f < 0.0f) { f = 0.0f; }
        if (f > 1.0f) { f = 1.0f; }
        fraction = f;
        invalidate();
    }

    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        int w = MeasureSpec.getSize(widthMeasureSpec);
        int h = Ui.dp(getContext(), 40.0f);
        setMeasuredDimension(w, h);
    }

    protected void onDraw(Canvas canvas) {
        float w = getWidth();
        float h = getHeight();
        if (w <= pad * 2.0f) { return; }
        float left = pad;
        float right = w - pad;
        float cy = h * 0.5f;
        float x = left + (right - left) * fraction;
        if (Theme.dark) {
            trackPaint.setColor(0x40FFFFFF);
            activePaint.setColor(0xFFC8BFFF);
        } else {
            trackPaint.setColor(Theme.surfaceContainerHighest);
            activePaint.setColor(Theme.primary);
        }
        canvas.drawLine(left, cy, right, cy, trackPaint);
        canvas.drawLine(left, cy, x, cy, activePaint);
        float r = thumbR;
        if (dragging) { r = thumbR * 1.25f; }
        if (Theme.dark) {
            thumbStrokePaint.setColor(0xFFFFFFFF);
            canvas.drawCircle(x, cy, r + Ui.dp(getContext(), 2.0f), thumbStrokePaint);
            thumbPaint.setColor(0xFFC8BFFF);
        } else {
            thumbStrokePaint.setColor(Theme.surfaceLowest);
            canvas.drawCircle(x, cy, r + Ui.dp(getContext(), 2.0f), thumbStrokePaint);
            thumbPaint.setColor(Theme.primary);
        }
        canvas.drawCircle(x, cy, r, thumbPaint);
    }

    public boolean onTouchEvent(MotionEvent e) {
        int action = e.getAction();
        if (action == MotionEvent.ACTION_DOWN || action == MotionEvent.ACTION_MOVE) {
            dragging = true;
            float w = getWidth();
            float left = pad;
            float right = w - pad;
            float f = (e.getX() - left) / (right - left);
            if (f < 0.0f) { f = 0.0f; }
            if (f > 1.0f) { f = 1.0f; }
            fraction = f;
            invalidate();
            if (act != null) { act.onSeekPreview(f); }
            return true;
        }
        if (action == MotionEvent.ACTION_UP) {
            dragging = false;
            invalidate();
            if (act != null) { act.onSeekCommit(fraction); }
            return true;
        }
        if (action == MotionEvent.ACTION_CANCEL) {
            dragging = false;
            invalidate();
            return true;
        }
        return true;
    }
}
