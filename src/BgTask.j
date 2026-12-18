package com.qinglv.player;

public class BgTask implements Runnable {
    public MainActivity act;
    public int type;
    public Track track;
    public String query;

    public BgTask(MainActivity act, int type, Track track, String query) {
        this.act = act;
        this.type = type;
        this.track = track;
        this.query = query;
    }

    public void run() {
        ScrapeResult res = null;
        try {
            if (type == 1) { res = Scraper.fetchLyrics(track, query); }
            else if (type == 2) { res = Scraper.fetchIntro(track, query); }
            else { res = Scraper.fetchArtist(track, query); }
        } catch (Throwable e) {
            res = Scraper.failure("刮削失败，请稍后重试");
        }
        if (res == null) { res = Scraper.failure("刮削失败，请稍后重试"); }
        act.runOnUiThread(new UiTask(act, type, track, res));
    }
}
