package com.qinglv.player;

public class ScrapeResult {
    public boolean ok;
    public String lyrics;
    public String intro;
    public String artist;
    public String artistName;
    public String source;
    public String error;
    public String matchedTitle;
    public String matchedArtist;

    public ScrapeResult() {
        ok = false;
        lyrics = "";
        intro = "";
        artist = "";
        artistName = "";
        source = "";
        error = "";
        matchedTitle = "";
        matchedArtist = "";
    }
}
