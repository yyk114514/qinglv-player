package com.qinglv.player;

public class Lyrics {
    public int count;
    public int[] times;
    public String[] texts;
    public boolean timed;
    public String raw;
    private int[] plainTimes;
    private String[] plainTexts;
    private int plainCount;
    private int offsetMs;

    public Lyrics() {
        count = 0;
        times = new int[16];
        texts = new String[16];
        timed = true;
        raw = "";
        plainTimes = new int[16];
        plainTexts = new String[16];
        plainCount = 0;
        offsetMs = 0;
    }

    public void reset() {
        count = 0;
        plainCount = 0;
        offsetMs = 0;
        timed = true;
        if (times.length < 16) { times = new int[16]; texts = new String[16]; }
        if (plainTimes.length < 16) { plainTimes = new int[16]; plainTexts = new String[16]; }
    }

    private void ensureTimed(int n) {
        if (n <= times.length) { return; }
        int cap = times.length * 2;
        while (cap < n) { cap = cap * 2; }
        int[] nt = new int[cap];
        String[] ns = new String[cap];
        for (int i = 0; i < count; i++) { nt[i] = times[i]; ns[i] = texts[i]; }
        times = nt; texts = ns;
    }

    private void addPair(int t, String s) {
        ensureTimed(count + 1);
        times[count] = t;
        texts[count] = s;
        count = count + 1;
    }

    private void ensurePlain(int n) {
        if (n <= plainTimes.length) { return; }
        int cap = plainTimes.length * 2;
        while (cap < n) { cap = cap * 2; }
        int[] nt = new int[cap];
        String[] ns = new String[cap];
        for (int i = 0; i < plainCount; i++) { nt[i] = plainTimes[i]; ns[i] = plainTexts[i]; }
        plainTimes = nt; plainTexts = ns;
    }

    private void addPlain(String s) {
        ensurePlain(plainCount + 1);
        plainTimes[plainCount] = plainCount * 4500;
        plainTexts[plainCount] = s;
        plainCount = plainCount + 1;
    }

    public static int parseIntSafe(String s) {
        if (s == null || s.length() == 0) { return -1; }
        int v = 0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c < '0' || c > '9') { return -1; }
            v = v * 10 + (c - '0');
        }
        return v;
    }

    public static int parseTime(String tag) {
        int colon = tag.indexOf(':');
        if (colon <= 0) { return -1; }
        int min = parseIntSafe(tag.substring(0, colon));
        if (min < 0) { return -1; }
        String rest = tag.substring(colon + 1);
        int dot = rest.indexOf('.');
        int sec = 0;
        int ms = 0;
        if (dot < 0) {
            sec = parseIntSafe(rest);
            if (sec < 0) { return -1; }
        } else {
            sec = parseIntSafe(rest.substring(0, dot));
            String frac = rest.substring(dot + 1);
            int flen = frac.length();
            if (sec < 0 || flen == 0) { return -1; }
            String f3;
            if (flen == 1) { f3 = frac + "00"; }
            else if (flen == 2) { f3 = frac + "0"; }
            else if (flen == 3) { f3 = frac; }
            else { f3 = frac.substring(0, 3); }
            ms = parseIntSafe(f3);
            if (ms < 0) { return -1; }
        }
        return min * 60000 + sec * 1000 + ms;
    }

    public void parse(String src) {
        reset();
        if (src == null) { raw = ""; return; }
        raw = src;
        int pos = 0;
        int len = src.length();
        while (pos <= len) {
            int nl = src.indexOf('\n', pos);
            if (nl < 0) { nl = len; }
            String line = src.substring(pos, nl).trim();
            pos = nl + 1;
            if (line.length() == 0) { if (nl == len) { break; } continue; }
            int idx = 0;
            int[] ltimes = new int[8];
            int nt = 0;
            while (idx < line.length() && line.charAt(idx) == '[') {
                int end = line.indexOf(']', idx);
                if (end < 0) { break; }
                String tag = line.substring(idx + 1, end).trim();
                String low = tag.toLowerCase();
                if (low.startsWith("offset:")) {
                    String ov = tag.substring(7).trim();
                    int o = parseIntSafe(ov);
                    if (o >= 0) { offsetMs = o; }
                    else if (ov.startsWith("+")) { int o2 = parseIntSafe(ov.substring(1)); if (o2 >= 0) { offsetMs = o2; } }
                } else {
                    int t = parseTime(tag);
                    if (t >= 0 && nt < 8) { ltimes[nt] = t; nt = nt + 1; }
                }
                idx = end + 1;
            }
            String text = "";
            if (idx < line.length()) { text = line.substring(idx).trim(); }
            if (nt > 0) {
                if (text.length() > 0) {
                    for (int k = 0; k < nt; k++) { addPair(ltimes[k], text); }
                }
            } else if (text.length() > 0 && line.charAt(0) != '[') {
                addPlain(text);
            }
            if (nl == len) { break; }
        }
        if (count == 0 && plainCount > 0) {
            timed = false;
            for (int i = 0; i < plainCount; i++) { addPair(plainTimes[i], plainTexts[i]); }
        }
        // insertion sort by time
        for (int i = 1; i < count; i++) {
            int kt = times[i];
            String ks = texts[i];
            int j = i - 1;
            while (j >= 0 && times[j] > kt) {
                times[j + 1] = times[j];
                texts[j + 1] = texts[j];
                j = j - 1;
            }
            times[j + 1] = kt;
            texts[j + 1] = ks;
        }
        if (offsetMs != 0) {
            for (int i = 0; i < count; i++) {
                int t = times[i] - offsetMs;
                if (t < 0) { t = 0; }
                times[i] = t;
            }
        }
    }

    public boolean isEmpty() {
        return count <= 0;
    }

    public int indexAt(int posMs) {
        if (count <= 0) { return -1; }
        int lo = 0;
        int hi = count - 1;
        int ans = 0;
        while (lo <= hi) {
            int mid = (lo + hi) / 2;
            if (times[mid] <= posMs) {
                ans = mid;
                lo = mid + 1;
            } else {
                hi = mid - 1;
            }
        }
        return ans;
    }

    public String lineAt(int i) {
        if (i < 0 || i >= count) { return ""; }
        return texts[i];
    }
}
