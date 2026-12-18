package com.qinglv.player;

public class UiTask implements Runnable {
    public MainActivity act;
    public int type;
    public Track track;
    public ScrapeResult result;

    public UiTask(MainActivity act, int type, Track track, ScrapeResult result) {
        this.act = act;
        this.type = type;
        this.track = track;
        this.result = result;
    }

    public void run() {
        act.onScrapeDone(type, track, result);
    }
}
