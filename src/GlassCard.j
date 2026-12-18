package com.qinglv.player;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Paint.Style;
import android.graphics.Path;
import android.graphics.Shader.TileMode;
import android.widget.FrameLayout;

/**
 * iOS-style dark frosted glass card: smooth translucent dark-ink gradient (no hard
 * bands), a soft top sheen, hairline light edge and superellipse corners. The
 * cover-tinted aurora and its flowing colour stay visible through the glass.
 */
public class GlassCard extends FrameLayout {
    public int fillTop;
    public int fillBottom;
    public int strokeColor;
    public float strokeWidth;
    public float radius;
    public Paint fillPaint;
    public Paint strokePaint;
    public Paint sheenPaint;
    public Path clipPath;
    public LinearGradient gradient;
    public LinearGradient sheen;
    public int gradW;
    public int gradH;

    public GlassCard(Context c, int top, int bottom, int stroke, float strokeW, float radiusPx) {
        super(c);
        fillTop = top;
        fillBottom = bottom;
        strokeColor = stroke;
        strokeWidth = strokeW;
        radius = radiusPx;
        fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        fillPaint.setStyle(Style.FILL);
        strokePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        strokePaint.setStyle(Style.STROKE);
        strokePaint.setStrokeWidth(strokeW);
        sheenPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        sheenPaint.setStyle(Style.FILL);
        clipPath = new Path();
    }

    public void ensureGradients(int w, int h) {
        if (w == gradW && h == gradH && gradient != null && sheen != null) { return; }
        gradW = w;
        gradH = h;
        gradient = new LinearGradient(0.0f, 0.0f, (float) w * 0.30f, (float) h, fillTop, fillBottom, TileMode.CLAMP);
        sheen = new LinearGradient(0.0f, 0.0f, 0.0f, (float) h * 0.42f, 0x1FFFFFFF, 0x00FFFFFF, TileMode.CLAMP);
    }

    protected void dispatchDraw(Canvas canvas) {
        int w = getWidth();
        int h = getHeight();
        if (w <= 0 || h <= 0) {
            super.dispatchDraw(canvas);
            return;
        }
        ensureGradients(w, h);
        Squircle.addPath(clipPath, 0.0f, 0.0f, (float) w, (float) h, radius);
        canvas.save();
        canvas.clipPath(clipPath);
        fillPaint.setShader(gradient);
        fillPaint.setAlpha(255);
        canvas.drawPath(clipPath, fillPaint);
        fillPaint.setShader(null);
        // soft top sheen fading smoothly to transparent (no hard edge)
        sheenPaint.setShader(sheen);
        canvas.drawRect(0.0f, 0.0f, (float) w, (float) h * 0.42f, sheenPaint);
        sheenPaint.setShader(null);
        super.dispatchDraw(canvas);
        if (strokeWidth > 0.0f) {
            strokePaint.setColor(strokeColor);
            canvas.drawPath(clipPath, strokePaint);
        }
        canvas.restore();
    }
}
