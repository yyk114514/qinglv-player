package com.qinglv.player;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Paint.Style;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.graphics.Shader.TileMode;
import android.view.View;

/**
 * Dark-mode main page backdrop (Material 3 dark): a deep saturated indigo-violet
 * base with soft cover-tinted glows (saturation-boosted, luminance-capped) so the
 * background is darker and richer while foreground text keeps M3 contrast. Static
 * and lightweight; updated when the current track/cover palette changes.
 */
public class MainBackdropView extends View {
    public int colorA;
    public int colorB;
    public int colorC;
    public Paint blobPaint;
    public Shader shaderA;
    public Shader shaderB;
    public Shader shaderC;
    public int shaderW;
    public int shaderH;

    public MainBackdropView(Context c) {
        super(c);
        colorA = Theme.primary;
        colorB = Theme.tertiary;
        colorC = Theme.secondaryContainer;
        blobPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        blobPaint.setStyle(Style.FILL);
    }

    public void setPalette(int a, int b, int c) {
        colorA = Ui.capLuma(Ui.saturate(a, 1.70f), 0.42f);
        colorB = Ui.capLuma(Ui.saturate(b, 1.85f), 0.48f);
        colorC = Ui.capLuma(Ui.saturate(c, 1.80f), 0.44f);
        shaderA = null;
        shaderB = null;
        shaderC = null;
        invalidate();
    }

    public void ensureShaders(int w, int h) {
        if (w == shaderW && h == shaderH && shaderA != null && shaderB != null && shaderC != null) { return; }
        shaderW = w;
        shaderH = h;
        float r = (w > h ? (float) w : (float) h) * 0.85f;
        shaderA = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorA, 0x59), Ui.withAlpha(colorA, 0), TileMode.CLAMP);
        shaderB = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorB, 0x4D), Ui.withAlpha(colorB, 0), TileMode.CLAMP);
        shaderC = new RadialGradient(0.0f, 0.0f, r, Ui.withAlpha(colorC, 0x59), Ui.withAlpha(colorC, 0), TileMode.CLAMP);
    }

    public void onSizeChanged(int w, int h, int ow, int oh) {
        super.onSizeChanged(w, h, ow, oh);
        shaderA = null;
        shaderB = null;
        shaderC = null;
    }

    protected void onDraw(Canvas canvas) {
        int w = getWidth();
        int h = getHeight();
        if (w <= 0 || h <= 0) { return; }
        ensureShaders(w, h);
        canvas.drawColor(Theme.bg);
        float r = (w > h ? (float) w : (float) h) * 0.85f;
        blobPaint.setShader(shaderA);
        canvas.save();
        canvas.translate((float) w * 0.86f, (float) h * 0.10f);
        canvas.drawCircle(0.0f, 0.0f, r, blobPaint);
        canvas.restore();
        blobPaint.setShader(shaderB);
        canvas.save();
        canvas.translate((float) w * 0.08f, (float) h * 0.48f);
        canvas.drawCircle(0.0f, 0.0f, r, blobPaint);
        canvas.restore();
        blobPaint.setShader(shaderC);
        canvas.save();
        canvas.translate((float) w * 0.78f, (float) h * 0.90f);
        canvas.drawCircle(0.0f, 0.0f, r, blobPaint);
        canvas.restore();
        blobPaint.setShader(null);
    }
}
