package com.qinglv.player;

import android.content.Context;

/** A single pending album-art load request (local track + target CoverView). */
public class ArtJob {
    public Context ctx;
    public Track track;
    public CoverView view;

    public ArtJob(Context c, Track t, CoverView v) {
        ctx = c;
        track = t;
        view = v;
    }
}
