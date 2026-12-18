package com.qinglv.player;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Paint.Style;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.graphics.Shader.TileMode;
import android.widget.LinearLayout;

/**
 * Full-screen sheet background: cover-tinted flowing "aurora" light.
 *  - Light mode: the original v1.0.8 pastel aurora (bright cover-tinted blobs on a
 *    light surface with a soft translucent veil).
 *  - Dark mode: deep, highly saturated cover-tinted aurora (saturation-boosted,
 *    luminance-capped colours over a dark ink base with a dark unifying veil).
 * The cover artwork itself is drawn by children and is never tinted or dimmed.
 */
public class AuroraPanel extends LinearLayout implements Runnable {
    public int baseColor;
    public int colorA;
    public int colorB;
    public int colorC;
    public boolean darkStyle;
    public Paint blobPaint;
    public Paint veilPaint;
    public Path clipPath;
    public float radius;
    public Shader shaderA;
    public Shader shaderB;
    public Shader shaderC;
    public int shaderW;
    public int shaderH;
    public float phase;
    public boolean running;
    public long lastFrame;
    public float density;

    public AuroraPanel(Context c) {
        super(c);
        density = c.getResources().getDisplayMetrics().density;
        darkStyle = Theme.dark;
        baseColor = darkStyle ? 0xFF0C0914 : Theme.surfaceLow;
        colorA = darkStyle ? 0xFF6A4CFF : Theme.primary;
        colorB = darkStyle ? 0xFFB85A8A : Theme.tertiary;
        colorC = darkStyle ? 0xFF2FA79A : Theme.secondaryContainer;
        blobPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        blobPaint.setStyle(Style.FILL);
        veilPaint = new Paint();
        veilPaint.setStyle(Style.FILL);
        veilPaint.setColor(darkStyle ? 0xFF0A0812 : baseColor);
        clipPath = new Path();
        radius = 32.0f * density;
        phase = 0.6f;
    }

    public void setPalette(int a, int b, int c) {
        if (darkStyle) {
            int va = Ui.capLuma(Ui.saturate(a, 1.72f), 0.40f);
            int vb = Ui.capLuma(Ui.saturate(b, 1.90f), 0.48f);
            int vc = Ui.capLuma(Ui.saturate(c, 1.80f), 0.42f);
            colorA = va;
            colorB = vb;
            colorC = vc;
            baseColor = Ui.mixColor(0xFF0C0914, va, 0.46f);
            if (Ui.luma(baseColor) > 0.22f) { baseColor = Ui.capLuma(baseColor, 0.20f); }
            veilPaint.setColor(0xFF0A0812);
        } else {
            colorA = a;
            colorB = b;
            colorC = c;
            baseColor = Theme.surfaceLow;
            veilPaint.setColor(baseColor);
        }
        shaderA = null;
        shaderB = null;
        shaderC = null;
        invalidate();
    }

    public void ensureShaders(int w, int h) {
        if (w == shaderW && h == shaderH && shaderA != null && shaderB != null && shaderC != null) { return; }
        shaderW = w;
        shaderH = h;
        if (darkStyle) {
            float r = (w > h ? (float) w : (float) h) * 0.78f;
            shaderA = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorA, 0xE6), Ui.withAlpha(colorA, 0), TileMode.CLAMP);
            shaderB = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorB, 0xE0), Ui.withAlpha(colorB, 0), TileMode.CLAMP);
            shaderC = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorC, 0xE6), Ui.withAlpha(colorC, 0), TileMode.CLAMP);
        } else {
            float r = (w > h ? (float) w : (float) h) * 0.72f;
            shaderA = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorA, 0xDD), Ui.withAlpha(colorA, 0), TileMode.CLAMP);
            shaderB = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorB, 0xDD), Ui.withAlpha(colorB, 0), TileMode.CLAMP);
            shaderC = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorC, 0xDD), Ui.withAlpha(colorC, 0), TileMode.CLAMP);
        }
    }

    public void onSizeChanged(int w, int h, int ow, int oh) {
        super.onSizeChanged(w, h, ow, oh);
        shaderA = null;
        shaderB = null;
        shaderC = null;
    }

    protected void dispatchDraw(Canvas canvas) {
        int w = getWidth();
        int h = getHeight();
        if (w <= 0 || h <= 0) {
            super.dispatchDraw(canvas);
            return;
        }
        ensureShaders(w, h);
        Squircle.addTopPath(clipPath, 0.0f, 0.0f, (float) w, (float) h, radius);
        canvas.save();
        canvas.clipPath(clipPath);
        canvas.drawColor(baseColor);
        float r = (w > h ? (float) w : (float) h) * (darkStyle ? 0.78f : 0.72f);
        float p = phase;
        float x1 = (float) w * (0.22f + 0.18f * (float) Math.sin((double) p));
        float y1 = (float) h * (0.16f + 0.12f * (float) Math.cos((double) (p * 0.8f + 0.5f)));
        float x2 = (float) w * (0.80f + 0.16f * (float) Math.cos((double) (p * 0.85f + 0.7f)));
        float y2 = (float) h * (0.34f + 0.14f * (float) Math.sin((double) (p * 0.7f + 1.4f)));
        float x3 = (float) w * (0.50f + 0.24f * (float) Math.sin((double) (p * 0.55f + 2.1f)));
        float y3 = (float) h * (0.74f + 0.16f * (float) Math.cos((double) (p * 0.9f + 0.3f)));
        blobPaint.setShader(shaderA);
        canvas.save();
        canvas.translate(x1, y1);
        canvas.drawCircle(0.0f, 0.0f, r, blobPaint);
        canvas.restore();
        blobPaint.setShader(shaderB);
        canvas.save();
        canvas.translate(x2, y2);
        canvas.drawCircle(0.0f, 0.0f, r, blobPaint);
        canvas.restore();
        blobPaint.setShader(shaderC);
        canvas.save();
        canvas.translate(x3, y3);
        canvas.drawCircle(0.0f, 0.0f, r, blobPaint);
        canvas.restore();
        blobPaint.setShader(null);
        if (darkStyle) {
            veilPaint.setColor(0xFF0A0812);
            veilPaint.setAlpha(0x4D);
        } else {
            veilPaint.setColor(Theme.surfaceLow);
            veilPaint.setAlpha(0x90);
        }
        canvas.drawRect(0.0f, 0.0f, (float) w, (float) h, veilPaint);
        super.dispatchDraw(canvas);
        canvas.restore();
    }

    public void startFlow() {
        if (running) { return; }
        running = true;
        lastFrame = System.nanoTime();
        removeCallbacks(this);
        postOnAnimation(this);
    }

    public void stopFlow() {
        running = false;
        removeCallbacks(this);
    }

    public void run() {
        if (!running) { return; }
        long now = System.nanoTime();
        float dt = (float) (now - lastFrame) / 1000000000.0f;
        lastFrame = now;
        if (dt < 0.0f) { dt = 0.0f; }
        if (dt > 0.12f) { dt = 0.12f; }
        phase = phase + dt * 0.38f;
        if (phase > 628.0f) { phase = 0.0f; }
        invalidate();
        postOnAnimation(this);
    }

    protected void onDetachedFromWindow() {
        running = false;
        removeCallbacks(this);
        super.onDetachedFromWindow();
    }
}
