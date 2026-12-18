package com.qinglv.player;

import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Outline;
import android.graphics.Paint;
import android.graphics.Paint.Style;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.drawable.Drawable;

/** Drawable background using a Path built from cubic Bezier superellipse corners. */
public class SquircleDrawable extends Drawable {
    public int fillColor;
    public int strokeColor;
    public float strokeWidth;
    public float radius;
    public int alpha;
    public Paint fillPaint;
    public Paint strokePaint;
    public Path path;

    public SquircleDrawable(int fill, int stroke, float strokeW, float radiusPx) {
        fillColor = fill;
        strokeColor = stroke;
        strokeWidth = strokeW;
        radius = radiusPx;
        alpha = 255;
        fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        fillPaint.setStyle(Style.FILL);
        fillPaint.setColor(fill);
        strokePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        strokePaint.setStyle(Style.STROKE);
        strokePaint.setColor(stroke);
        strokePaint.setStrokeWidth(strokeW);
        path = new Path();
    }

    public void draw(Canvas canvas) {
        Rect b = getBounds();
        if (b == null || b.width() <= 0 || b.height() <= 0) { return; }
        float inset = strokeWidth * 0.5f;
        float r = radius - inset;
        if (r < 0.0f) { r = 0.0f; }
        float left = (float) b.left + inset;
        float top = (float) b.top + inset;
        float right = (float) b.right - inset;
        float bottom = (float) b.bottom - inset;
        Squircle.addPath(path, left, top, right, bottom, r);
        int fa = (fillColor >>> 24) & 0xFF;
        if (fa != 0) {
            fillPaint.setAlpha((fa * alpha + 127) / 255);
            canvas.drawPath(path, fillPaint);
        }
        int sa = (strokeColor >>> 24) & 0xFF;
        if (strokeWidth > 0.0f && sa != 0) {
            strokePaint.setAlpha((sa * alpha + 127) / 255);
            canvas.drawPath(path, strokePaint);
        }
    }

    public void setAlpha(int a) {
        if (a < 0) { a = 0; }
        if (a > 255) { a = 255; }
        alpha = a;
        invalidateSelf();
    }

    public void setColorFilter(ColorFilter cf) {
        fillPaint.setColorFilter(cf);
        strokePaint.setColorFilter(cf);
        invalidateSelf();
    }

    public int getOpacity() {
        return PixelFormat.TRANSLUCENT;
    }

    public void getOutline(Outline outline) {
        Rect b = getBounds();
        if (b == null) { return; }
        outline.setRoundRect(b, radius);
    }
}
