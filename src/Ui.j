package com.qinglv.player;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.PorterDuff.Mode;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup.LayoutParams;
import android.widget.ImageView;
import android.widget.ImageView.ScaleType;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.InputStream;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.HashMap;
import java.util.Locale;
import java.util.TimeZone;

public class Ui {
    public static HashMap iconCache;
    public static HashMap coverCache;

    public static int dp(Context c, float v) {
        return (int) (v * c.getResources().getDisplayMetrics().density + 0.5f);
    }

    public static int sp(Context c, float v) {
        return (int) (v * c.getResources().getDisplayMetrics().scaledDensity + 0.5f);
    }

    public static GradientDrawable round(int color, float radiusPx) {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.RECTANGLE);
        g.setColor(color);
        g.setCornerRadius(radiusPx);
        return g;
    }

    public static GradientDrawable roundStroke(int color, float radiusPx, int strokePx, int strokeColor) {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.RECTANGLE);
        g.setColor(color);
        g.setCornerRadius(radiusPx);
        g.setStroke(strokePx, strokeColor);
        return g;
    }

    public static GradientDrawable roundTop(int color, float radiusPx) {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.RECTANGLE);
        g.setColor(color);
        float[] r = new float[] { radiusPx, radiusPx, radiusPx, radiusPx, 0.0f, 0.0f, 0.0f, 0.0f };
        g.setCornerRadii(r);
        return g;
    }

    public static GradientDrawable circle(int color) {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        g.setColor(color);
        return g;
    }

    public static Drawable rippleRound(int rippleColor, Drawable content, float radiusPx) {
        GradientDrawable mask = new GradientDrawable();
        mask.setShape(GradientDrawable.RECTANGLE);
        mask.setColor(0xFFFFFFFF);
        mask.setCornerRadius(radiusPx);
        return new RippleDrawable(ColorStateList.valueOf(rippleColor), content, mask);
    }

    public static Drawable rippleCircle(int rippleColor, Drawable content) {
        GradientDrawable mask = new GradientDrawable();
        mask.setShape(GradientDrawable.OVAL);
        mask.setColor(0xFFFFFFFF);
        return new RippleDrawable(ColorStateList.valueOf(rippleColor), content, mask);
    }

    public static int clampByte(int v) {
        if (v < 0) { return 0; }
        if (v > 255) { return 255; }
        return v;
    }

    public static float luma(int color) {
        float r = (float) ((color >> 16) & 0xFF) / 255.0f;
        float g = (float) ((color >> 8) & 0xFF) / 255.0f;
        float b = (float) (color & 0xFF) / 255.0f;
        return 0.2126f * r + 0.7152f * g + 0.0722f * b;
    }

    public static int mixColor(int c1, int c2, float t) {
        if (t < 0.0f) { t = 0.0f; }
        if (t > 1.0f) { t = 1.0f; }
        int r1 = (c1 >> 16) & 0xFF;
        int g1 = (c1 >> 8) & 0xFF;
        int b1 = c1 & 0xFF;
        int r2 = (c2 >> 16) & 0xFF;
        int g2 = (c2 >> 8) & 0xFF;
        int b2 = c2 & 0xFF;
        int r = clampByte((int) ((float) r1 + ((float) r2 - (float) r1) * t + 0.5f));
        int g = clampByte((int) ((float) g1 + ((float) g2 - (float) g1) * t + 0.5f));
        int b = clampByte((int) ((float) b1 + ((float) b2 - (float) b1) * t + 0.5f));
        return 0xFF000000 | (r << 16) | (g << 8) | b;
    }

    public static int saturate(int color, float factor) {
        float r = (float) ((color >> 16) & 0xFF);
        float g = (float) ((color >> 8) & 0xFF);
        float b = (float) (color & 0xFF);
        float l = 0.2126f * r + 0.7152f * g + 0.0722f * b;
        int nr = clampByte((int) (l + (r - l) * factor + 0.5f));
        int ng = clampByte((int) (l + (g - l) * factor + 0.5f));
        int nb = clampByte((int) (l + (b - l) * factor + 0.5f));
        return 0xFF000000 | (nr << 16) | (ng << 8) | nb;
    }

    public static int capLuma(int color, float maxLuma) {
        int r = (color >> 16) & 0xFF;
        int g = (color >> 8) & 0xFF;
        int b = color & 0xFF;
        float l = 0.2126f * r + 0.7152f * g + 0.0722f * b;
        if (l <= maxLuma * 255.0f || l <= 1.0f) {
            return 0xFF000000 | (r << 16) | (g << 8) | b;
        }
        float f = (maxLuma * 255.0f) / l;
        int nr = clampByte((int) (r * f + 0.5f));
        int ng = clampByte((int) (g * f + 0.5f));
        int nb = clampByte((int) (b * f + 0.5f));
        return 0xFF000000 | (nr << 16) | (ng << 8) | nb;
    }

    public static int withAlpha(int color, int alpha) {
        if (alpha < 0) { alpha = 0; }
        if (alpha > 255) { alpha = 255; }
        return (color & 0x00FFFFFF) | (alpha << 24);
    }

    public static int colorScore(int px) {
        int r = (px >> 16) & 0xFF;
        int g = (px >> 8) & 0xFF;
        int b = px & 0xFF;
        int mx = Math.max(r, Math.max(g, b));
        int mn = Math.min(r, Math.min(g, b));
        return (mx - mn) * mx;
    }

    public static int colorDist(int c1, int c2) {
        int dr = ((c1 >> 16) & 0xFF) - ((c2 >> 16) & 0xFF);
        int dg = ((c1 >> 8) & 0xFF) - ((c2 >> 8) & 0xFF);
        int db = (c1 & 0xFF) - (c2 & 0xFF);
        return dr * dr + dg * dg + db * db;
    }

    public static int[] extractPalette(Bitmap bmp) {
        if (bmp == null) { return null; }
        int w = bmp.getWidth();
        int h = bmp.getHeight();
        if (w <= 0 || h <= 0) { return null; }
        int[] pool = new int[64];
        int n = 0;
        for (int gy = 0; gy < 8; gy++) {
            for (int gx = 0; gx < 8; gx++) {
                int px = bmp.getPixel((int) ((gx + 0.5f) * w / 8.0f), (int) ((gy + 0.5f) * h / 8.0f));
                if (((px >>> 24) & 0xFF) < 96) { continue; }
                int r = (px >> 16) & 0xFF;
                int g = (px >> 8) & 0xFF;
                int b = px & 0xFF;
                int mx = Math.max(r, Math.max(g, b));
                int mn = Math.min(r, Math.min(g, b));
                if (mx < 34 || mn > 246) { continue; }
                if (mx - mn < 14 && n >= 3) { continue; }
                if (n < pool.length) { pool[n] = px; n++; }
            }
        }
        if (n == 0) { return null; }
        int ai = 0;
        int bestScore = -1;
        for (int i = 0; i < n; i++) {
            int sc = colorScore(pool[i]);
            if (sc > bestScore) { bestScore = sc; ai = i; }
        }
        if (bestScore < 220) { return null; }
        int a = pool[ai];
        int bi = 0;
        int bestD = -1;
        for (int i = 0; i < n; i++) {
            int d = colorDist(pool[i], a);
            if (d > bestD) { bestD = d; bi = i; }
        }
        int b = pool[bi];
        int ci = 0;
        int bestD2 = -1;
        for (int i = 0; i < n; i++) {
            int da = colorDist(pool[i], a);
            int db = colorDist(pool[i], b);
            int d = da < db ? da : db;
            if (d > bestD2) { bestD2 = d; ci = i; }
        }
        int c = pool[ci];
        int[] out = new int[3];
        out[0] = a; out[1] = b; out[2] = c;
        return out;
    }

    public static Drawable squircleRipple(int rippleColor, int fillColor, int strokeColor, float strokeWidth, float radiusPx) {
        SquircleDrawable content = new SquircleDrawable(fillColor, strokeColor, strokeWidth, radiusPx);
        SquircleDrawable mask = new SquircleDrawable(0xFFFFFFFF, 0, 0.0f, radiusPx);
        return new RippleDrawable(ColorStateList.valueOf(rippleColor), content, mask);
    }

    public static Bitmap icon(Context c, String name) {
        if (iconCache == null) { iconCache = new HashMap(); }
        if (iconCache.containsKey(name)) {
            return (Bitmap) iconCache.get(name);
        }
        try {
            InputStream is = c.getAssets().open("icons/" + name + ".png");
            Bitmap bm = BitmapFactory.decodeStream(is);
            is.close();
            if (bm != null) { iconCache.put(name, bm); }
            return bm;
        } catch (Exception e) {
            return null;
        }
    }

    public static Bitmap decodeAssetBitmap(Context c, String path, int reqSize) {
        try {
            InputStream is = c.getAssets().open(path);
            BitmapFactory.Options bounds = new BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            BitmapFactory.decodeStream(is, null, bounds);
            is.close();
            int sample = 1;
            int w = bounds.outWidth;
            int h = bounds.outHeight;
            while (w / (sample * 2) >= reqSize && h / (sample * 2) >= reqSize) {
                sample = sample * 2;
            }
            InputStream is2 = c.getAssets().open(path);
            BitmapFactory.Options opt = new BitmapFactory.Options();
            opt.inSampleSize = sample;
            Bitmap bm = BitmapFactory.decodeStream(is2, null, opt);
            is2.close();
            return bm;
        } catch (Exception e) {
            return null;
        }
    }

    public static Bitmap coverSmall(Context c, String asset) {
        if (asset == null) { return null; }
        if (coverCache == null) { coverCache = new HashMap(); }
        if (coverCache.containsKey(asset)) {
            return (Bitmap) coverCache.get(asset);
        }
        Bitmap bm = decodeAssetBitmap(c, asset, 176);
        if (bm != null) { coverCache.put(asset, bm); }
        return bm;
    }

    public static Bitmap decodeEmbedded(byte[] data, int reqSize) {
        if (data == null) { return null; }
        try {
            BitmapFactory.Options bounds = new BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            BitmapFactory.decodeByteArray(data, 0, data.length, bounds);
            int sample = 1;
            int w = bounds.outWidth;
            int h = bounds.outHeight;
            while (w / (sample * 2) >= reqSize && h / (sample * 2) >= reqSize) {
                sample = sample * 2;
            }
            BitmapFactory.Options opt = new BitmapFactory.Options();
            opt.inSampleSize = sample;
            return BitmapFactory.decodeByteArray(data, 0, data.length, opt);
        } catch (Exception e) {
            return null;
        }
    }

    public static TextView text(Context c, String s, float sizeSp, int color, Typeface tf) {
        TextView tv = new TextView(c);
        tv.setText(s);
        tv.setTextSize(sizeSp);
        tv.setTextColor(color);
        tv.setTypeface(tf);
        tv.setIncludeFontPadding(false);
        return tv;
    }

    public static ImageView iconView(Context c, String name, int sizeDp, int tint) {
        ImageView iv = new ImageView(c);
        iv.setImageBitmap(icon(c, name));
        iv.setColorFilter(tint, Mode.SRC_IN);
        iv.setScaleType(ScaleType.FIT_CENTER);
        int s = dp(c, sizeDp);
        iv.setLayoutParams(new LinearLayout.LayoutParams(s, s));
        return iv;
    }

    public static ImageView circleButton(Context c, String name, int bgColor, int tint, int sizeDp, int iconDp) {
        ImageView iv = new ImageView(c);
        iv.setImageBitmap(icon(c, name));
        iv.setColorFilter(tint, Mode.SRC_IN);
        iv.setScaleType(ScaleType.FIT_CENTER);
        int s = dp(c, sizeDp);
        int pad = dp(c, (sizeDp - iconDp) / 2.0f);
        iv.setPadding(pad, pad, pad, pad);
        if (bgColor == 0) {
            iv.setBackground(rippleCircle(Theme.ripple, null));
        } else {
            iv.setBackground(rippleCircle(Theme.rippleStrong, round(bgColor, s / 2.0f)));
        }
        iv.setLayoutParams(new LinearLayout.LayoutParams(s, s));
        iv.setClickable(true);
        iv.setFocusable(true);
        return iv;
    }

    public static TextView pillButton(Context c, String label, int bgColor, int fgColor) {
        TextView tv = text(c, label, 14.0f, fgColor, Theme.fontMedium);
        tv.setGravity(Gravity.CENTER);
        tv.setSingleLine(true);
        int h = dp(c, 44.0f);
        int ph = dp(c, 18.0f);
        tv.setPadding(ph, 0, ph, 0);
        Drawable content = round(bgColor, h / 2.0f);
        tv.setBackground(rippleRound(Theme.ripple, content, h / 2.0f));
        tv.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, h));
        tv.setClickable(true);
        tv.setFocusable(true);
        return tv;
    }

    public static TextView badge(Context c, String label, int bg, int fg) {
        TextView tv = text(c, label, 12.0f, fg, Theme.fontMedium);
        tv.setSingleLine(true);
        int ph = dp(c, 10.0f);
        int pv = dp(c, 5.0f);
        tv.setPadding(ph, pv, ph, pv);
        tv.setBackground(round(bg, dp(c, 9.0f)));
        tv.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT));
        return tv;
    }

    public static String formatTime(int ms) {
        if (ms < 0) { ms = 0; }
        int total = ms / 1000;
        int s = total % 60;
        int m = (total / 60) % 60;
        int h = total / 3600;
        if (h > 0) {
            return h + ":" + two(m) + ":" + two(s);
        }
        return m + ":" + two(s);
    }

    public static String two(int v) {
        if (v < 10) { return "0" + v; }
        return "" + v;
    }

    public static String formatDurationCn(int ms) {
        if (ms < 0) { ms = 0; }
        int total = ms / 1000;
        int m = total / 60;
        int s = total % 60;
        if (m > 0) { return m + " 分 " + s + " 秒"; }
        return s + " 秒";
    }

    public static String formatDate(long ms) {
        try {
            SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd", Locale.CHINA);
            f.setTimeZone(TimeZone.getTimeZone("Asia/Shanghai"));
            return f.format(new Date(ms));
        } catch (Exception e) {
            return "";
        }
    }

    public static String cleanText(String s, String fallback) {
        if (s == null) { return fallback; }
        String t = s.trim();
        if (t.length() == 0) { return fallback; }
        if (t.equals("<unknown>") || t.equals("unknown") || t.equals("未知") || t.equalsIgnoreCase("null")) { return fallback; }
        return t;
    }
}
