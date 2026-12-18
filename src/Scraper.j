package com.qinglv.player;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import org.json.JSONArray;
import org.json.JSONObject;

public class Scraper {
    public static final String UA = "Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36";
    public static final String REFERER = "https://music.163.com/";
    public static final String API_SEARCH = "https://music.163.com/api/search/get/web?s=";
    public static final String API_LYRIC = "https://music.163.com/api/song/lyric?id=";
    public static final String API_ALBUM = "https://music.163.com/api/album/";
    public static final String API_ARTIST_HEAD = "https://music.163.com/api/artist/head/info/get?id=";
    public static final String API_ARTIST = "https://music.163.com/api/artist/";

    public static ScrapeResult failure(String msg) {
        ScrapeResult r = new ScrapeResult();
        r.ok = false;
        r.error = msg;
        return r;
    }

    public static String clean(String s) {
        if (s == null) { return ""; }
        String t = s.trim();
        if (t.equals("null") || t.equals("NULL")) { return ""; }
        return t;
    }

    public static String httpGet(String urlStr) {
        HttpURLConnection conn = null;
        String result = null;
        try {
            URL u = new URL(urlStr);
            conn = (HttpURLConnection) u.openConnection();
            conn.setConnectTimeout(8000);
            conn.setReadTimeout(12000);
            conn.setRequestMethod("GET");
            conn.setRequestProperty("User-Agent", UA);
            conn.setRequestProperty("Referer", REFERER);
            conn.setRequestProperty("Accept", "application/json, text/plain, */*");
            int code = conn.getResponseCode();
            InputStream is = null;
            if (code >= 200 && code < 300) {
                is = conn.getInputStream();
            } else {
                is = conn.getErrorStream();
            }
            if (is != null) {
                BufferedReader br = new BufferedReader(new InputStreamReader(is, "UTF-8"));
                StringBuilder sb = new StringBuilder();
                String line = br.readLine();
                while (line != null) {
                    sb.append(line);
                    sb.append('\n');
                    line = br.readLine();
                }
                br.close();
                result = sb.toString();
            }
        } catch (Throwable e) {
            result = null;
        }
        if (conn != null) {
            try { conn.disconnect(); } catch (Throwable e2) { }
        }
        return result;
    }

    public static String encode(String s) {
        String r = "";
        try {
            String e = URLEncoder.encode(s, "UTF-8");
            if (e != null) { r = e.replace("+", "%20"); }
        } catch (Throwable ex) {
            r = "";
        }
        return r;
    }

    public static String norm(String s) {
        if (s == null) { return ""; }
        StringBuilder sb = new StringBuilder();
        int n = s.length();
        for (int i = 0; i < n; i++) {
            char c = s.charAt(i);
            if (Character.isLetterOrDigit(c)) {
                sb.append(Character.toLowerCase(c));
            }
        }
        return sb.toString();
    }

    public static String allArtists(JSONObject song) {
        try {
            JSONArray ar = song.optJSONArray("artists");
            if (ar == null) { return ""; }
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < ar.length(); i++) {
                JSONObject a = ar.optJSONObject(i);
                if (a != null) {
                    if (sb.length() > 0) { sb.append("/"); }
                    sb.append(a.optString("name", ""));
                }
            }
            return sb.toString();
        } catch (Throwable e) {
            return "";
        }
    }

    public static int scoreSong(JSONObject song, String tt, String ta) {
        String name = norm(song.optString("name", ""));
        String ar = norm(allArtists(song));
        int s = 0;
        if (name.length() > 0 && name.equals(tt)) {
            s = s + 60;
        } else if (tt.length() > 0 && name.contains(tt)) {
            s = s + 36;
        } else if (name.length() > 0 && tt.contains(name)) {
            s = s + 22;
        }
        if (ta.length() > 0) {
            if (ar.equals(ta)) {
                s = s + 40;
            } else if (ar.contains(ta) || ta.contains(ar)) {
                s = s + 26;
            }
        }
        return s;
    }

    public static JSONObject chooseBestSong(JSONArray songs, String title, String artist) {
        if (songs == null || songs.length() == 0) { return null; }
        String tt = norm(title);
        String ta = norm(artist);
        JSONObject best = null;
        int bestScore = -1;
        for (int i = 0; i < songs.length(); i++) {
            JSONObject s = songs.optJSONObject(i);
            if (s == null) { continue; }
            int sc = scoreSong(s, tt, ta);
            if (sc > bestScore) {
                bestScore = sc;
                best = s;
            }
        }
        return best;
    }

    public static JSONArray searchSongsQuery(String query) {
        String q = query;
        if (q == null) { q = ""; }
        String url = API_SEARCH + encode(q.trim()) + "&type=1&limit=8&offset=0";
        String body = httpGet(url);
        if (body == null) { throw new RuntimeException("网络不可用，请检查网络连接"); }
        JSONObject root = new JSONObject(body);
        JSONObject res = root.optJSONObject("result");
        if (res == null) { return null; }
        return res.optJSONArray("songs");
    }

    public static JSONArray searchSongs(String title, String artist) {
        String q = title + " " + artist;
        return searchSongsQuery(q.trim());
    }

    public static ScrapeResult fetchLyrics(Track t) {
        return fetchLyrics(t, "");
    }

    public static ScrapeResult fetchLyrics(Track t, String query) {
        ScrapeResult r = new ScrapeResult();
        try {
            String title = Ui.cleanText(t.title, "");
            String q = clean(query);
            if (q.length() == 0 && title.length() == 0) { throw new RuntimeException("缺少歌曲标题"); }
            JSONArray songs;
            JSONObject best;
            if (q.length() > 0) {
                songs = searchSongsQuery(q);
                best = chooseBestSong(songs, q, "");
            } else {
                songs = searchSongs(title, t.artistPrimary());
                best = chooseBestSong(songs, title, t.artistPrimary());
            }
            if (best == null) { throw new RuntimeException("未找到匹配的歌曲"); }
            long id = best.optLong("id", 0L);
            if (id <= 0L) { throw new RuntimeException("未找到匹配的歌曲"); }
            r.matchedTitle = best.optString("name", "");
            r.matchedArtist = allArtists(best);
            String body = httpGet(API_LYRIC + id + "&lv=1&kv=1&tv=-1");
            if (body == null) { throw new RuntimeException("网络不可用，请检查网络连接"); }
            JSONObject root = new JSONObject(body);
            JSONObject lrc = root.optJSONObject("lrc");
            String text = "";
            if (lrc != null) { text = clean(lrc.optString("lyric", "")); }
            if (text.length() == 0) { throw new RuntimeException("网易云音乐未提供该歌曲歌词"); }
            r.ok = true;
            r.lyrics = text;
            r.source = "网易云音乐 · " + r.matchedTitle + " — " + r.matchedArtist;
        } catch (Throwable e) {
            String msg = e.getMessage();
            if (msg == null || msg.length() == 0) { msg = "歌词刮削失败，请稍后重试"; }
            r = failure(msg);
        }
        return r;
    }

    public static ScrapeResult fetchIntro(Track t) {
        return fetchIntro(t, "");
    }

    public static ScrapeResult fetchIntro(Track t, String query) {
        ScrapeResult r = new ScrapeResult();
        try {
            String title = Ui.cleanText(t.title, "");
            String q = clean(query);
            if (q.length() == 0 && title.length() == 0) { throw new RuntimeException("缺少歌曲标题"); }
            JSONArray songs;
            JSONObject best;
            if (q.length() > 0) {
                songs = searchSongsQuery(q);
                best = chooseBestSong(songs, q, "");
            } else {
                songs = searchSongs(title, t.artistPrimary());
                best = chooseBestSong(songs, title, t.artistPrimary());
            }
            if (best == null) { throw new RuntimeException("未找到匹配的歌曲资料"); }
            String mTitle = clean(best.optString("name", title));
            if (mTitle.length() == 0) { mTitle = title.length() > 0 ? title : q; }
            String headingTitle = title.length() > 0 ? title : mTitle;
            String mArtist = allArtists(best);
            long mDur = best.optLong("duration", t.durationMs);
            JSONObject album = best.optJSONObject("album");
            String albumName = "";
            long albumId = 0L;
            if (album != null) {
                albumName = clean(album.optString("name", ""));
                albumId = album.optLong("id", 0L);
            }
            String desc = "";
            String company = "";
            long publish = 0L;
            if (albumId > 0L) {
                String ab = httpGet(API_ALBUM + albumId);
                if (ab != null) {
                    JSONObject aroot = new JSONObject(ab);
                    JSONObject aobj = aroot.optJSONObject("album");
                    if (aobj != null) {
                        String d1 = clean(aobj.optString("description", ""));
                        String d2 = clean(aobj.optString("briefDesc", ""));
                        if (d1.length() > 0) { desc = d1; }
                        else if (d2.length() > 0) { desc = d2; }
                        company = clean(aobj.optString("company", ""));
                        publish = aobj.optLong("publishTime", 0L);
                        String an = clean(aobj.optString("name", ""));
                        if (albumName.length() == 0 && an.length() > 0) { albumName = an; }
                    }
                }
            }
            StringBuilder sb = new StringBuilder();
            sb.append("《");
            sb.append(headingTitle);
            sb.append("》");
            if (mArtist.length() > 0) {
                sb.append("  ·  ").append(mArtist);
            }
            sb.append("\n\n");
            sb.append("网易云音乐匹配：");
            sb.append(mTitle);
            if (mArtist.length() > 0) {
                sb.append(" — ").append(mArtist);
            }
            if (albumName.length() > 0) {
                sb.append("\n收录专辑：《").append(albumName).append("》");
                String extra = "";
                if (company != null && company.trim().length() > 0) { extra = extra + " · " + company.trim(); }
                if (publish > 0L) {
                    String ds = Ui.formatDate(publish);
                    if (ds.length() > 0) { extra = extra + " · 发行于 " + ds; }
                }
                sb.append(extra);
            }
            if (mDur > 0L) {
                sb.append("\n歌曲时长：").append(Ui.formatDurationCn((int) mDur));
            }
            sb.append("\n\n");
            if (desc.length() > 0) {
                sb.append("专辑简介\n").append(desc);
            } else {
                sb.append("暂无公开专辑简介，以上为网易云音乐匹配到的基础资料。切换到「歌手」页可查看艺人介绍与代表作品。");
            }
            r.ok = true;
            r.intro = sb.toString();
            r.matchedTitle = mTitle;
            r.matchedArtist = mArtist;
            r.source = "网易云音乐 · " + mTitle + (mArtist.length() > 0 ? " — " + mArtist : "");
        } catch (Throwable e) {
            String msg = e.getMessage();
            if (msg == null || msg.length() == 0) { msg = "资料刮削失败，请稍后重试"; }
            r = failure(msg);
        }
        return r;
    }

    public static String joinArray(JSONArray arr, String sep, int max) {
        if (arr == null) { return ""; }
        StringBuilder sb = new StringBuilder();
        int n = arr.length();
        if (n > max) { n = max; }
        for (int i = 0; i < n; i++) {
            String s = clean(arr.optString(i, ""));
            if (s.length() == 0) { continue; }
            if (sb.length() > 0) { sb.append(sep); }
            sb.append(s);
        }
        return sb.toString();
    }

    public static String hotSongs(JSONArray hot, int max) {
        if (hot == null) { return ""; }
        StringBuilder sb = new StringBuilder();
        int n = hot.length();
        if (n > max) { n = max; }
        for (int i = 0; i < n; i++) {
            JSONObject s = hot.optJSONObject(i);
            if (s == null) { continue; }
            String name = clean(s.optString("name", ""));
            if (name.length() == 0) { continue; }
            if (sb.length() > 0) { sb.append("  ·  "); }
            sb.append(name);
        }
        return sb.toString();
    }

    public static ScrapeResult fetchArtist(Track t) {
        return fetchArtist(t, "");
    }

    public static int scoreArtistName(String nn, String target) {
        if (nn.length() == 0 || target.length() == 0) { return 0; }
        if (nn.equals(target)) { return 100; }
        if (nn.contains(target) || target.contains(nn)) { return 60; }
        return 0;
    }

    public static ScrapeResult fetchArtist(Track t, String query) {
        ScrapeResult r = new ScrapeResult();
        try {
            String rawArtist = t.artistPrimary();
            String q = clean(query);
            String term = q.length() > 0 ? q : rawArtist;
            if (Rt.isBlank(term)) { throw new RuntimeException("缺少歌手信息"); }
            String url = API_SEARCH + encode(term) + "&type=100&limit=5&offset=0";
            String body = httpGet(url);
            if (body == null) { throw new RuntimeException("网络不可用，请检查网络连接"); }
            JSONObject root = new JSONObject(body);
            JSONObject res = root.optJSONObject("result");
            JSONArray artists = null;
            if (res != null) { artists = res.optJSONArray("artists"); }
            if (artists == null || artists.length() == 0) { throw new RuntimeException("未找到匹配的歌手"); }
            String target = norm(term);
            String rawTarget = norm(rawArtist);
            JSONObject best = null;
            int bestScore = -1;
            for (int i = 0; i < artists.length(); i++) {
                JSONObject a = artists.optJSONObject(i);
                if (a == null) { continue; }
                String nn = norm(clean(a.optString("name", "")));
                int sc = 0;
                if (q.length() > 0) {
                    // 自定义搜索词：优先精确匹配歌手的条目，否则优先采用搜索排名第一的结果
                    int c1 = scoreArtistName(nn, target);
                    int c2 = scoreArtistName(nn, rawTarget);
                    if (c1 == 100 || c2 == 100) { sc = 200; }
                    else if (i == 0) { sc = 50; }
                    else { sc = 20 - i; }
                } else {
                    int c1 = scoreArtistName(nn, target);
                    int c2 = scoreArtistName(nn, rawTarget);
                    sc = c1 > c2 ? c1 : c2;
                    if (i == 0 && best == null) { sc = sc + 1; }
                }
                if (sc > bestScore) { bestScore = sc; best = a; }
            }
            if (best == null) { throw new RuntimeException("未找到匹配的歌手"); }
            long aid = best.optLong("id", 0L);
            String aname = clean(best.optString("name", rawArtist));
            if (aname.length() == 0) { aname = term; }
            String brief = "";
            String trans = "";
            long musicSize = -1L;
            long albumSize = -1L;
            String hb = httpGet(API_ARTIST_HEAD + aid);
            if (hb != null) {
                JSONObject hroot = new JSONObject(hb);
                JSONObject data = hroot.optJSONObject("data");
                if (data != null) {
                    JSONObject art = data.optJSONObject("artist");
                    if (art != null) {
                        brief = clean(art.optString("briefDesc", ""));
                        trans = joinArray(art.optJSONArray("transNames"), " / ", 3);
                        musicSize = art.optLong("musicSize", -1L);
                        albumSize = art.optLong("albumSize", -1L);
                        String hn = clean(art.optString("name", ""));
                        if (hn.length() > 0) { aname = hn; }
                    }
                }
            }
            String hot = "";
            String db = httpGet(API_ARTIST + aid);
            if (db != null) {
                JSONObject droot = new JSONObject(db);
                if (brief == null || brief.trim().length() == 0) {
                    JSONObject art2 = droot.optJSONObject("artist");
                    if (art2 != null) { brief = clean(art2.optString("briefDesc", "")); }
                }
                hot = hotSongs(droot.optJSONArray("hotSongs"), 6);
            }
            JSONObject chosen = best.optJSONObject("artist");
            StringBuilder sb = new StringBuilder();
            sb.append(aname);
            if (trans.length() > 0) {
                sb.append("（").append(trans).append("）");
            }
            if (musicSize > 0L || albumSize > 0L) {
                sb.append("\n");
                if (musicSize > 0L) { sb.append("单曲 ").append(musicSize).append(" 首"); }
                if (albumSize > 0L) {
                    if (musicSize > 0L) { sb.append("  ·  "); }
                    sb.append("专辑 ").append(albumSize).append(" 张");
                }
            }
            sb.append("\n\n");
            if (brief != null && brief.trim().length() > 0) {
                sb.append("歌手简介\n").append(brief.trim());
            } else {
                sb.append("网易云音乐暂未收录该歌手的公开简介。你可以点击下方按钮重新刮削，或返回「简介」页查看歌曲资料。");
            }
            if (hot.length() > 0) {
                sb.append("\n\n代表作品\n").append(hot);
            }
            r.ok = true;
            r.artist = sb.toString();
            r.artistName = aname;
            r.source = "网易云音乐 · 歌手 " + aname;
        } catch (Throwable e) {
            String msg = e.getMessage();
            if (msg == null || msg.length() == 0) { msg = "歌手资料刮削失败，请稍后重试"; }
            r = failure(msg);
        }
        return r;
    }
}
