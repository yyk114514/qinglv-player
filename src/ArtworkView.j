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
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Shader.TileMode;
import android.view.View;

public class ArtworkView extends View {
    public Track track;
    public Bitmap bitmap;
    public Paint paint;
    public Path clip;
    public Rect srcRect;
    public RectF dstRect;
    public float cornerPx;

    public ArtworkView(Context c) {
        super(c);
        paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        paint.setFilterBitmap(true);
        clip = new Path();
        srcRect = new Rect();
        dstRect = new RectF();
        cornerPx = Ui.dp(c, 28.0f);
    }

    public void setArtwork(Track t, Bitmap bmp) {
        track = t;
        bitmap = bmp;
        invalidate();
    }

    protected void onDraw(Canvas canvas) {
        float w = getWidth();
        float h = getHeight();
        if (w <= 0.0f || h <= 0.0f) { return; }
        Squircle.addPath(clip, 0.0f, 0.0f, w, h, cornerPx);
        canvas.save();
        canvas.clipPath(clip);
        if (bitmap != null && !bitmap.isRecycled()) {
            int bw = bitmap.getWidth();
            int bh = bitmap.getHeight();
            float scale = Math.max(w / bw, h / bh);
            float sw = w / scale;
            float sh = h / scale;
            float sx = (bw - sw) * 0.5f;
            float sy = (bh - sh) * 0.5f;
            srcRect.set((int) sx, (int) sy, (int) (sx + sw), (int) (sy + sh));
            dstRect.set(0.0f, 0.0f, w, h);
            canvas.drawBitmap(bitmap, srcRect, dstRect, paint);
        } else {
            int ca = 0xFF3D2C8D;
            int cb = 0xFF916BBF;
            int cc = 0xFFF3B4C3;
            String initial = "♪";
            String sub = "QINGLV · LOCAL MUSIC";
            if (track != null) {
                ca = track.colorA; cb = track.colorB; cc = track.colorC;
                if (track.title != null && track.title.length() > 0) { initial = track.title.substring(0, 1); }
                sub = Ui.cleanText(track.album, "本地音乐");
            }
            int[] cols = new int[] { ca, cb, cc };
            float[] pos = new float[] { 0.0f, 0.55f, 1.0f };
            LinearGradient g = new LinearGradient(0.0f, 0.0f, w, h, cols, pos, TileMode.CLAMP);
            paint.setShader(g);
            paint.setStyle(Style.FILL);
            canvas.drawRect(0.0f, 0.0f, w, h, paint);
            paint.setShader(null);
            paint.setColor((cc & 0x00FFFFFF) | 0x4D000000);
            canvas.drawCircle(w * 0.84f, h * 0.16f, w * 0.40f, paint);
            paint.setColor(0x22FFFFFF);
            canvas.drawCircle(w * 0.12f, h * 0.92f, w * 0.46f, paint);
            paint.setStyle(Style.STROKE);
            paint.setStrokeWidth(Ui.dp(getContext(), 2.0f));
            paint.setColor(0x44FFFFFF);
            canvas.drawCircle(w * 0.5f, h * 0.46f, w * 0.34f, paint);
            paint.setStyle(Style.FILL);
            paint.setColor(0xFFFFFFFF);
            paint.setTypeface(Theme.fontBold);
            paint.setTextAlign(Align.CENTER);
            paint.setTextSize(w * 0.34f);
            canvas.drawText(initial, w * 0.5f, h * 0.46f + w * 0.12f, paint);
            paint.setTypeface(Theme.fontMedium);
            paint.setTextSize(spToPx(11.0f));
            paint.setColor(0xCCFFFFFF);
            String upper = sub.toUpperCase();
            if (upper.length() > 22) { upper = upper.substring(0, 22); }
            canvas.drawText(upper, w * 0.5f, h - Ui.dp(getContext(), 30.0f), paint);
        }
        canvas.restore();
    }

    public float spToPx(float sp) {
        return sp * getResources().getDisplayMetrics().scaledDensity;
    }
}
