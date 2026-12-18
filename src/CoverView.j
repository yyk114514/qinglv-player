package com.qinglv.player;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Paint.Align;
import android.graphics.Paint.Style;
import android.graphics.Path;
import android.graphics.Path.Direction;
import android.graphics.Rect;
import android.graphics.Shader;
import android.graphics.Shader.TileMode;
import android.view.View;

public class CoverView extends View {
    public Track track;
    public Bitmap assetBmp;
    public Bitmap artBmp;
    public Paint paint;
    public Path clip;

    public CoverView(Context c) {
        super(c);
        paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        clip = new Path();
    }

    public void setTrack(Track t) {
        track = t;
        assetBmp = null;
        artBmp = null;
        if (t != null) {
            if (t.coverAsset != null) {
                assetBmp = Ui.coverSmall(getContext(), t.coverAsset);
            } else if (!t.builtin && "local".equals(t.source)) {
                artBmp = ArtCache.peek(t);
                if (artBmp == null && !ArtCache.isFailed(t)) {
                    ArtCache.request(getContext(), t, this);
                    if (artBmp == null) { artBmp = ArtCache.peek(t); }
                }
            }
        }
        invalidate();
    }

    public void onArtReady(Track t, Bitmap b) {
        if (t == null || b == null) { return; }
        if (track != null && track.key.equals(t.key)) {
            assetBmp = null;
            artBmp = b;
            invalidate();
        }
    }

    public void drawCenterCrop(Canvas canvas, Bitmap bm, float w, float h) {
        float bw = (float) bm.getWidth();
        float bh = (float) bm.getHeight();
        if (bw <= 0.0f || bh <= 0.0f) { return; }
        float scale = w / bw;
        float sy = h / bh;
        if (sy > scale) { scale = sy; }
        float sw = w / scale;
        float sh = h / scale;
        float sx0 = (bw - sw) * 0.5f;
        float sy0 = (bh - sh) * 0.5f;
        Rect src = new Rect((int) sx0, (int) sy0, (int) (sx0 + sw), (int) (sy0 + sh));
        Rect dst = new Rect(0, 0, (int) w, (int) h);
        paint.setShader(null);
        paint.setStyle(Style.FILL);
        paint.setColor(0xFFFFFFFF);
        canvas.drawBitmap(bm, src, dst, paint);
    }

    protected void onDraw(Canvas canvas) {
        float w = getWidth();
        float h = getHeight();
        if (w <= 0.0f || h <= 0.0f) { return; }
        float r = w * 0.30f;
        Squircle.addPath(clip, 0.0f, 0.0f, w, h, r);
        canvas.save();
        canvas.clipPath(clip);
        if (assetBmp != null) {
            drawCenterCrop(canvas, assetBmp, w, h);
        } else if (artBmp != null) {
            drawCenterCrop(canvas, artBmp, w, h);
        } else {
            int ca = 0xFF5B4BDB;
            int cb = 0xFF9C8CFF;
            int cc = 0xFFFFD9E3;
            String initial = "♪";
            if (track != null) {
                ca = track.colorA; cb = track.colorB; cc = track.colorC;
                if (track.title != null && track.title.length() > 0) { initial = track.title.substring(0, 1); }
            }
            LinearGradient g = new LinearGradient(0.0f, 0.0f, w, h, ca, cb, TileMode.CLAMP);
            paint.setShader(g);
            paint.setStyle(Style.FILL);
            canvas.drawRect(0.0f, 0.0f, w, h, paint);
            paint.setShader(null);
            paint.setColor((cc & 0x00FFFFFF) | 0x55000000);
            canvas.drawCircle(w * 0.84f, h * 0.16f, w * 0.42f, paint);
            paint.setColor(0x33FFFFFF);
            canvas.drawCircle(w * 0.15f, h * 0.92f, w * 0.36f, paint);
            paint.setColor(0xFFFFFFFF);
            paint.setTypeface(Theme.fontBold);
            paint.setTextAlign(Align.CENTER);
            paint.setTextSize(w * 0.40f);
            canvas.drawText(initial, w * 0.5f, h * 0.5f + w * 0.14f, paint);
        }
        canvas.restore();
    }
}
