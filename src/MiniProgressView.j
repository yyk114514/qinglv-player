package com.qinglv.player;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Paint.Style;
import android.graphics.Paint.Cap;
import android.view.View;

public class MiniProgressView extends View {
    public float fraction;
    public Paint bgPaint;
    public Paint fgPaint;

    public MiniProgressView(Context c) {
        super(c);
        bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        bgPaint.setStyle(Style.STROKE);
        bgPaint.setStrokeCap(Cap.ROUND);
        bgPaint.setStrokeWidth(Ui.dp(c, 3.0f));
        fgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        fgPaint.setStyle(Style.STROKE);
        fgPaint.setStrokeCap(Cap.ROUND);
        fgPaint.setStrokeWidth(Ui.dp(c, 3.0f));
    }

    public void setFraction(float f) {
        if (f < 0.0f) { f = 0.0f; }
        if (f > 1.0f) { f = 1.0f; }
        if (Math.abs(f - fraction) < 0.0005f) { return; }
        fraction = f;
        invalidate();
    }

    protected void onDraw(Canvas canvas) {
        float w = getWidth();
        float h = getHeight();
        if (w <= 0.0f || h <= 0.0f) { return; }
        float cy = h * 0.5f;
        bgPaint.setColor(Theme.surfaceContainerHighest);
        fgPaint.setColor(Theme.primary);
        canvas.drawLine(0.0f, cy, w, cy, bgPaint);
        float x = w * fraction;
        if (x > 1.0f) {
            canvas.drawLine(0.0f, cy, x, cy, fgPaint);
        }
    }
}
