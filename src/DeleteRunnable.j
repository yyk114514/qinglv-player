package com.qinglv.player;

/** Runs after the swipe-delete row animation finishes; removes the track from the library. */
public class DeleteRunnable implements Runnable {
    public MainActivity act;
    public Track track;

    public DeleteRunnable(MainActivity a, Track t) {
        act = a;
        track = t;
    }

    public void run() {
        if (act != null && track != null && !act.isFinishing()) {
            try { act.deleteTrack(track); } catch (Throwable e) { }
        }
    }
}
