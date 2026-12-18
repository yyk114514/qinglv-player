package com.qinglv.player;

import android.graphics.Bitmap;

/** Delivers a decoded local album-art thumbnail back to the requesting CoverView on the UI thread. */
public class ArtBind implements Runnable {
    public CoverView view;
    public Track track;
    public Bitmap bmp;

    public ArtBind(CoverView v, Track t, Bitmap b) {
        view = v;
        track = t;
        bmp = b;
    }

    public void run() {
        if (view != null && track != null) {
            try { view.onArtReady(track, bmp); } catch (Throwable e) { }
        }
    }
}
