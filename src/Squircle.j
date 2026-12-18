package com.qinglv.player;

import android.graphics.Path;

/**
 * Superellipse (squircle) corner builder using cubic Bezier curves.
 * Corner handle ratio 0.18 approximates a superellipse with exponent ~3.15
 * (fuller than a circular arc, smoother than a plain rounded rectangle).
 */
public class Squircle {
    public static final float HANDLE = 0.18f;

    public static void addPath(Path p, float left, float top, float right, float bottom, float radius) {
        float w = right - left;
        float h = bottom - top;
        if (w <= 0.0f || h <= 0.0f) { return; }
        float maxR = (w < h ? w : h) * 0.5f;
        if (radius > maxR) { radius = maxR; }
        if (radius < 0.0f) { radius = 0.0f; }
        p.reset();
        if (radius <= 0.01f) {
            p.moveTo(left, top);
            p.lineTo(right, top);
            p.lineTo(right, bottom);
            p.lineTo(left, bottom);
            p.close();
            return;
        }
        float k = radius * HANDLE;
        p.moveTo(left + radius, top);
        p.lineTo(right - radius, top);
        // top-right corner: cubic Bezier with vertical/horizontal tangents
        p.cubicTo(right - k, top, right, top + k, right, top + radius);
        p.lineTo(right, bottom - radius);
        p.cubicTo(right, bottom - k, right - k, bottom, right - radius, bottom);
        p.lineTo(left + radius, bottom);
        p.cubicTo(left + k, bottom, left, bottom - k, left, bottom - radius);
        p.lineTo(left, top + radius);
        p.cubicTo(left, top + k, left + k, top, left + radius, top);
        p.close();
    }

    public static void addTopPath(Path p, float left, float top, float right, float bottom, float radius) {
        float w = right - left;
        float h = bottom - top;
        if (w <= 0.0f || h <= 0.0f) { return; }
        float maxR = (w < h ? w : h) * 0.5f;
        if (radius > maxR) { radius = maxR; }
        if (radius < 0.0f) { radius = 0.0f; }
        p.reset();
        if (radius <= 0.01f) {
            p.moveTo(left, top);
            p.lineTo(right, top);
            p.lineTo(right, bottom);
            p.lineTo(left, bottom);
            p.close();
            return;
        }
        float k = radius * HANDLE;
        p.moveTo(left + radius, top);
        p.lineTo(right - radius, top);
        p.cubicTo(right - k, top, right, top + k, right, top + radius);
        p.lineTo(right, bottom);
        p.lineTo(left, bottom);
        p.lineTo(left, top + radius);
        p.cubicTo(left, top + k, left + k, top, left + radius, top);
        p.close();
    }
}
