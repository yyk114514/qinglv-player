package com.qinglv.player;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Paint.Align;
import android.view.View;

public class LyricsView extends View {
    public Lyrics lyrics;
    public int currentIndex;
    public boolean needTarget;
    public boolean hasTarget;
    public float scrollY;
    public float targetY;
    public int layoutWidth;
    public boolean layoutDirty;
    public Paint paint;
    public String[] rows;
    public int[] rowOwner;
    public float[] rowTop;
    public float rowH;
    public int rowCount;
    public float[] lineTop;
    public float[] lineBottom;
    public float sidePad;

    public LyricsView(Context c) {
        super(c);
        paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        paint.setTextAlign(Align.CENTER);
        lyrics = null;
        currentIndex = -1;
        needTarget = false;
        hasTarget = false;
        scrollY = 0.0f;
        targetY = 0.0f;
        layoutWidth = -1;
        layoutDirty = true;
        rows = new String[64];
        rowOwner = new int[64];
        rowTop = new float[64];
        rowCount = 0;
        rowH = 0.0f;
        lineTop = new float[0];
        lineBottom = new float[0];
        sidePad = Ui.dp(c, 6.0f);
    }

    public void setLyrics(Lyrics l) {
        lyrics = l;
        currentIndex = -1;
        needTarget = true;
        hasTarget = false;
        layoutDirty = true;
        scrollY = 0.0f;
        targetY = 0.0f;
        invalidate();
    }

    public void setPosition(int posMs) {
        if (lyrics == null || lyrics.isEmpty()) { return; }
        int idx = lyrics.indexAt(posMs);
        if (idx != currentIndex) {
            currentIndex = idx;
            needTarget = true;
            invalidate();
        }
    }

    protected void onSizeChanged(int w, int h, int ow, int oh) {
        layoutDirty = true;
        needTarget = true;
    }

    public void ensureRowCap(int n) {
        if (n <= rows.length) { return; }
        int cap = rows.length * 2;
        while (cap < n) { cap = cap * 2; }
        String[] nr = new String[cap];
        int[] no = new int[cap];
        float[] nt = new float[cap];
        for (int i = 0; i < rowCount; i++) { nr[i] = rows[i]; no[i] = rowOwner[i]; nt[i] = rowTop[i]; }
        rows = nr; rowOwner = no; rowTop = nt;
    }

    public void layoutRows(int w) {
        layoutWidth = w;
        layoutDirty = false;
        rowCount = 0;
        if (lyrics == null || lyrics.isEmpty()) { return; }
        float density = getResources().getDisplayMetrics().scaledDensity;
        float activePx = 20.0f * density;
        float lineH = activePx * 1.42f;
        float gap = Ui.dp(getContext(), 5.0f);
        rowH = lineH;
        float maxW = w - sidePad * 2.0f;
        if (maxW < 40.0f) { maxW = 40.0f; }
        paint.setTypeface(Theme.fontBold);
        paint.setTextSize(activePx);
        float[] measured = new float[1];
        lineTop = new float[lyrics.count];
        lineBottom = new float[lyrics.count];
        float y = 0.0f;
        for (int li = 0; li < lyrics.count; li++) {
            String text = lyrics.lineAt(li);
            lineTop[li] = y;
            if (text != null && text.length() > 0) {
                String rem = text.trim();
                while (rem.length() > 0) {
                    int cnt = paint.breakText(rem, true, maxW, measured);
                    if (cnt <= 0) { cnt = 1; }
                    if (cnt > rem.length()) { cnt = rem.length(); }
                    String part = rem.substring(0, cnt);
                    rem = rem.substring(cnt).trim();
                    ensureRowCap(rowCount + 1);
                    rows[rowCount] = part;
                    rowOwner[rowCount] = li;
                    rowTop[rowCount] = y;
                    rowCount = rowCount + 1;
                    y = y + lineH;
                }
            }
            lineBottom[li] = y;
            y = y + gap;
        }
    }

    protected void onDraw(Canvas canvas) {
        if (lyrics == null || lyrics.isEmpty()) { return; }
        int w = getWidth();
        int h = getHeight();
        if (w <= 0 || h <= 0) { return; }
        if (layoutDirty || layoutWidth != w) { layoutRows(w); }
        float centerY = h * 0.36f;
        if (needTarget) {
            if (currentIndex >= 0 && currentIndex < lyrics.count) {
                targetY = centerY - (lineTop[currentIndex] + lineBottom[currentIndex]) * 0.5f;
                if (!hasTarget) { scrollY = targetY; hasTarget = true; }
            }
            needTarget = false;
        }
        float diff = targetY - scrollY;
        if (diff > 0.4f || diff < -0.4f) {
            scrollY = scrollY + diff * 0.22f;
            postInvalidateOnAnimation();
        } else {
            scrollY = targetY;
        }
        float density = getResources().getDisplayMetrics().scaledDensity;
        float activePx = 20.0f * density;
        float otherPx = 15.5f * density;
        for (int r = 0; r < rowCount; r++) {
            float top = scrollY + rowTop[r];
            if (top + rowH < -Ui.dp(getContext(), 8.0f)) { continue; }
            if (top > h + Ui.dp(getContext(), 8.0f)) { break; }
            int owner = rowOwner[r];
            boolean dk = Theme.dark;
            if (owner == currentIndex) {
                paint.setTypeface(Theme.fontBold);
                paint.setTextSize(activePx);
                paint.setColor(dk ? 0xFFC8BFFF : Theme.primary);
                paint.setAlpha(255);
                canvas.drawText(rows[r], w * 0.5f, top + rowH * 0.5f + activePx * 0.36f, paint);
            } else {
                int d = owner - currentIndex;
                if (d < 0) { d = -d; }
                int alpha = dk ? 150 : 120;
                if (currentIndex < 0) { alpha = dk ? 225 : 200; }
                else if (d == 1) { alpha = dk ? 245 : 235; }
                else if (d == 2) { alpha = dk ? 190 : 170; }
                paint.setTypeface(Theme.fontRegular);
                paint.setTextSize(otherPx);
                paint.setColor(dk ? 0xFFFFFFFF : Theme.onSurfaceVariant);
                paint.setAlpha(alpha);
                canvas.drawText(rows[r], w * 0.5f, top + rowH * 0.5f + otherPx * 0.36f, paint);
            }
        }
    }
}
