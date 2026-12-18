package com.qinglv.player;

public class Track {
    public String key;
    public String source;
    public String path;
    public String builtinKey;
    public String title;
    public String artist;
    public String album;
    public String displayName;
    public String dataPath;
    public String mime;
    public String coverAsset;
    public boolean builtin;
    public boolean favorite;
    public boolean hidden;
    public long durationMs;
    public long id;
    public long albumId;
    public long lastPlayed;
    public int colorA;
    public int colorB;
    public int colorC;

    // curated local data (built-in samples)
    public String localLyrics;
    public String localIntro;
    public String localArtistBio;
    public String localArtistName;

    // lyrics state
    public String lyrics;
    public String lyricsSource;
    public int lyricsState; // 0 none/not tried, 1 loading, 2 ready, 3 error
    public String lyricsError;
    public String onlineLyrics;

    // intro state
    public String introBody;
    public String introSource;
    public boolean introOnline;
    public int introState; // 0 idle/local, 1 loading, 2 online ok, 3 error
    public String introError;
    public String onlineIntro;
    public String onlineIntroSource;
    public String introQuery;

    // artist state
    public String artistBody;
    public String artistSource;
    public boolean artistOnline;
    public int artistState;
    public String artistError;
    public String onlineArtist;
    public String onlineArtistSource;
    public String onlineArtistName;
    public String artistQuery;

    public Track(String source, String path, String title, String artist, String album, long durationMs, boolean builtin, String coverAsset) {
        this.source = source;
        this.path = path;
        this.title = title;
        this.artist = artist;
        this.album = album;
        this.durationMs = durationMs;
        this.builtin = builtin;
        this.coverAsset = coverAsset;
        this.key = source + ":" + path;
        this.lyricsState = 0;
        this.introState = 0;
        this.artistState = 0;
        this.introQuery = "";
        this.artistQuery = "";
        assignCoverColors();
    }

    public void assignCoverColors() {
        int h = 17;
        for (int i = 0; i < title.length(); i++) {
            h = h * 31 + title.charAt(i) - i * 7;
        }
        for (int i = 0; i < artist.length(); i++) {
            h = h * 13 + artist.charAt(i);
        }
        h = h & 0x7FFFFFFF;
        int idx = h % 6;
        if (idx == 0) { colorA = 0xFF3D2C8D; colorB = 0xFF916BBF; colorC = 0xFFF3B4C3; }
        else if (idx == 1) { colorA = 0xFF0E4D5C; colorB = 0xFF28A99E; colorC = 0xFFB8F2E6; }
        else if (idx == 2) { colorA = 0xFF5B2333; colorB = 0xFFC75B7A; colorC = 0xFFF7C59F; }
        else if (idx == 3) { colorA = 0xFF23395B; colorB = 0xFF406E8E; colorC = 0xFF8EE3F5; }
        else if (idx == 4) { colorA = 0xFF3A2E00; colorB = 0xFFB08900; colorC = 0xFFFFE08A; }
        else { colorA = 0xFF2F3E2E; colorB = 0xFF6A994E; colorC = 0xFFD7E8BA; }
    }

    public String subtitle() {
        String a = Ui.cleanText(artist, "未知歌手");
        String al = Ui.cleanText(album, "");
        if (al.length() == 0) { return a; }
        return a + " · " + al;
    }

    public String artistPrimary() {
        String a = Ui.cleanText(artist, "");
        int p = a.indexOf('/');
        if (p > 0) { return a.substring(0, p).trim(); }
        p = a.indexOf('、');
        if (p > 0) { return a.substring(0, p).trim(); }
        return a;
    }

    public String codecLabel() {
        if (builtin) { return "AAC"; }
        String n = displayName;
        if (n == null) { n = path; }
        if (n == null) { n = ""; }
        n = n.toLowerCase();
        String m = mime;
        if (m == null) { m = ""; }
        m = m.toLowerCase();
        if (n.endsWith(".m4a") || n.endsWith(".aac") || n.endsWith(".mp4") || m.contains("mp4a") || m.contains("aac")) { return "AAC"; }
        if (n.endsWith(".flac") || m.contains("flac")) { return "FLAC"; }
        if (n.endsWith(".mp3") || m.contains("mpeg")) { return "MP3"; }
        if (n.endsWith(".wav") || m.contains("wav")) { return "WAV"; }
        if (n.endsWith(".ogg") || n.endsWith(".oga") || m.contains("ogg")) { return "OGG"; }
        if (n.endsWith(".opus") || m.contains("opus")) { return "OPUS"; }
        if (n.endsWith(".amr") || m.contains("amr")) { return "AMR"; }
        if (n.endsWith(".mid") || n.endsWith(".midi") || m.contains("midi")) { return "MIDI"; }
        return "AUDIO";
    }

    public boolean hasLocalLyrics() {
        return lyrics != null && lyrics.trim().length() > 0 && (lyricsState == 2);
    }
}
