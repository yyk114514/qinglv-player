package com.qinglv.player;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Paint.Style;
import android.graphics.Path;
import android.widget.FrameLayout;

/** FrameLayout whose background and child clip use a cubic Bezier superellipse rounded rect. */
public class SquircleCard extends FrameLayout {
    public int fillColor;
    public float radius;
    public Path bgPath;
    public Paint bgPaint;

    public SquircleCard(Context c, int fill, float radiusPx) {
        super(c);
        fillColor = fill;
        radius = radiusPx;
        bgPath = new Path();
        bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        bgPaint.setStyle(Style.FILL);
        bgPaint.setColor(fill);
    }

    public void setFillColor(int c) {
        fillColor = c;
        bgPaint.setColor(c);
        invalidate();
    }

    public void setCornerRadius(float r) {
        if (r < 0.0f) { r = 0.0f; }
        if (r == radius) { return; }
        radius = r;
        invalidate();
    }

    protected void dispatchDraw(Canvas canvas) {
        int w = getWidth();
        int h = getHeight();
        if (w <= 0 || h <= 0) {
            super.dispatchDraw(canvas);
            return;
        }
        bgPaint.setColor(fillColor);
        Squircle.addPath(bgPath, 0.0f, 0.0f, (float) w, (float) h, radius);
        canvas.drawPath(bgPath, bgPaint);
        canvas.save();
        canvas.clipPath(bgPath);
        super.dispatchDraw(canvas);
        canvas.restore();
    }
}
