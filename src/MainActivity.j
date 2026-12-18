package com.qinglv.player;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.AlertDialog.Builder;
import android.content.ContentUris;
import android.content.Context;
import android.content.DialogInterface;
import android.content.SharedPreferences;
import android.content.SharedPreferences.Editor;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.PorterDuff.Mode;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.Drawable;
import android.content.res.AssetFileDescriptor;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.AudioManager.OnAudioFocusChangeListener;
import android.media.MediaMetadataRetriever;
import android.media.MediaPlayer;
import android.media.MediaPlayer.OnCompletionListener;
import android.media.MediaPlayer.OnErrorListener;
import android.media.MediaPlayer.OnPreparedListener;
import android.net.Uri;
import android.os.Build;
import android.os.Build.VERSION;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.PowerManager.WakeLock;
import android.provider.MediaStore.Audio.Media;
import android.text.TextUtils.TruncateAt;
import android.view.Gravity;
import android.view.View;
import android.view.View.OnClickListener;
import android.view.View.OnLongClickListener;
import android.view.ViewGroup;
import android.view.ViewGroup.LayoutParams;
import android.view.Window;
import android.view.inputmethod.InputMethodManager;
import android.view.WindowInsets;
import android.view.animation.DecelerateInterpolator;
import android.view.animation.OvershootInterpolator;
import android.view.animation.PathInterpolator;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.ImageView.ScaleType;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.io.InputStream;
import java.util.ArrayList;

public class MainActivity extends Activity implements OnClickListener, OnLongClickListener, OnPreparedListener, OnCompletionListener, OnErrorListener, OnAudioFocusChangeListener {
    public static final String PREF = "qinglv_prefs_v1";
    public static final int REQ_AUDIO = 100;
    public static final int REQ_NOTIF = 101;
    public static final int TICK_MS = 250;

    public SharedPreferences prefs;
    public Handler uiHandler;
    public ActRunnable ticker;
    public RowClick rowClick;
    public FavClick favClick;
    public TrackAdapter adapter;
    public ArrayList allTracks;
    public ArrayList visibleTracks;
    public Track currentTrack;
    public int filterMode;

    // player state
    public MediaPlayer mp;
    public boolean prepared;
    public boolean playing;
    public boolean preparing;
    public boolean pendingAutoPlay;
    public int pendingSeekMs;
    public int positionMs;
    public int durationMs;
    public int repeatMode; // 0 order, 1 repeat all, 2 repeat one
    public boolean shuffleOn;
    public AudioManager audioManager;
    public AudioFocusRequest focusRequest;
    public WakeLock wakeLock;
    public MediaCenter media;
    public boolean interruptedByFocus;
    public boolean hasFocus;

    // insets
    public int insetTop;
    public int insetBottom;
    public int insetLeft;
    public int insetRight;

    // sheet state
    public boolean sheetOpen;
    public boolean sheetRevealMini;
    public int sheetTab;
    public Lyrics currentLyrics;
    public Bitmap currentArtwork;
    public String currentArtworkKey;

    // views
    public FrameLayout root;
    public PullDownPage page;
    public MainBackdropView mainBackdrop;
    public LinearLayout mainContent;
    public TextView subtitleText;
    public ImageView refreshBtn;
    public TextView chipAll;
    public TextView chipFav;
    public TextView chipRecent;
    public ListView listView;
    public TextView emptyHint;
    public FrameLayout miniCard;
    public CoverView miniCover;
    public TextView miniTitle;
    public TextView miniArtist;
    public ImageView miniPlay;
    public ImageView miniNext;
    public MiniProgressView miniProgress;

    public FrameLayout sheetRoot;
    public View sheetScrim;
    public AuroraPanel sheetPanel;
    public ImageView sheetClose;
    public ArtworkView sheetArt;
    public TextView sheetTitle;
    public TextView sheetArtist;
    public ImageView sheetFav;
    public SeekBarView seekBar;
    public TextView timeElapsed;
    public TextView timeTotal;
    public ImageView btnRepeat;
    public ImageView btnShuffle;
    public ImageView playBig;
    public ImageView btnPrev;
    public ImageView btnNext;
    public TextView tabLyrics;
    public TextView tabIntro;
    public TextView tabArtist;
    public LyricsView lyricsView;
    public LinearLayout lyricsMsgBox;
    public TextView lyricsMsgTitle;
    public TextView lyricsMsgSub;
    public TextView lyricsRetry;
    public ScrollView introScroll;
    public LinearLayout introBox;
    public ScrollView artistScroll;
    public LinearLayout artistBox;
    public TextView introAction;
    public TextView artistAction;
    public EditText introQueryInput;
    public EditText artistQueryInput;
    public TextView introQueryBtn;
    public TextView artistQueryBtn;

    public void onCreate(Bundle savedInstanceState) {
        boolean night = false;
        try {
            night = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        } catch (Throwable e0) {
            night = false;
        }
        if (Variant.DARK_ONLY) { night = true; }
        try { Theme.init(night); } catch (Throwable e1) { }
        super.onCreate(savedInstanceState);
        try {
            try { requestWindowFeature(Window.FEATURE_NO_TITLE); } catch (Throwable e2) { }
            try { applyWindowStyle(); } catch (Throwable e3) { }
            initUi();
        } catch (Throwable e) {
            showStartupError(e);
        }
    }

    public void initUi() {
        uiHandler = new Handler(Looper.getMainLooper());
        ticker = new ActRunnable(this, 1);
        rowClick = new RowClick(this);
        favClick = new FavClick(this);
        prefs = getSharedPreferences(PREF, 0);
        PlaybackService.host = this;
        media = new MediaCenter(this);
        initBack();
        allTracks = new ArrayList();
        visibleTracks = new ArrayList();
        filterMode = 0;
        sheetTab = 0;
        repeatMode = 1;
        shuffleOn = false;
        addBuiltins();
        ArrayList locals = queryLocalTracks();
        for (int i = 0; i < locals.size(); i++) { allTracks.add(locals.get(i)); }
        if (allTracks.size() > 0) { currentTrack = (Track) allTracks.get(0); durationMs = (int) currentTrack.durationMs; }
        buildUi();
        updateAuroraPalette();
        setContentView(root);
        layoutForInsets();
        root.setOnApplyWindowInsetsListener(new InsetsHandler(this));
        root.requestApplyInsets();
        refreshList();
        updateMini();
        updateTransportButtons();
        updateFavIcon();
        updateMediaCenter();
        updateAuroraPalette();
        if (!hasAudioPermission() && !prefs.getBoolean("asked_perm", false)) {
            prefs.edit().putBoolean("asked_perm", true).apply();
            requestPermissions(new String[] { audioPermission() }, REQ_AUDIO);
        }
    }

    public void showStartupError(Throwable e) {
        try { CrashLog.save(this, e); } catch (Throwable e0) { }
        try {
            FrameLayout bg = new FrameLayout(this);
            bg.setBackgroundColor(0xFFFFF8F8);
            ScrollView sc = new ScrollView(this);
            sc.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
            TextView tv = new TextView(this);
            tv.setText("轻律启动出错（请截图发给开发者）：\n\n" + CrashLog.format(e));
            tv.setTextColor(0xFF3B0A0A);
            tv.setTextSize(12.0f);
            tv.setTypeface(Typeface.MONOSPACE);
            tv.setTextIsSelectable(true);
            float d = getResources().getDisplayMetrics().density;
            int p = (int) (d * 18.0f + 0.5f);
            int top = (int) (d * 56.0f + 0.5f);
            tv.setPadding(p, top, p, p);
            sc.addView(tv, new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
            bg.addView(sc);
            setContentView(bg);
        } catch (Throwable e2) { }
    }

    public String audioPermission() {
        if (VERSION.SDK_INT >= 33) { return "android.permission.READ_MEDIA_AUDIO"; }
        return "android.permission.READ_EXTERNAL_STORAGE";
    }

    public boolean hasAudioPermission() {
        return checkSelfPermission(audioPermission()) == PackageManager.PERMISSION_GRANTED;
    }

    public void maybeRequestNotificationPermission() {
        try {
            if (VERSION.SDK_INT < 33) { return; }
            if (checkSelfPermission("android.permission.POST_NOTIFICATIONS") == PackageManager.PERMISSION_GRANTED) { return; }
            if (prefs != null && prefs.getBoolean("asked_notif", false)) { return; }
            Window w = getWindow();
            if (w == null || w.getDecorView() == null || !w.getDecorView().hasWindowFocus()) { return; }
            if (prefs != null) { prefs.edit().putBoolean("asked_notif", true).apply(); }
            requestPermissions(new String[] { "android.permission.POST_NOTIFICATIONS" }, REQ_NOTIF);
        } catch (Throwable e) { }
    }

    public void applyWindowStyle() {
        Window w = getWindow();
        if (VERSION.SDK_INT >= 30) {
            StyleApi30.apply(w, Theme.dark);
        } else {
            w.setStatusBarColor(Theme.bg);
            w.setNavigationBarColor(Theme.bg);
            View decor = w.getDecorView();
            int flags = decor.getSystemUiVisibility();
            int light = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
            if (!Theme.dark) { flags = flags | light; }
            else { flags = flags & (~light); }
            decor.setSystemUiVisibility(flags);
        }
    }

    public void initBack() {
        try {
            if (VERSION.SDK_INT >= 33) {
                getOnBackInvokedDispatcher().registerOnBackInvokedCallback(0, new BackCallback(this));
            }
        } catch (Throwable e) { }
    }

    public void onBackPressed() {
        handleBack();
    }

    public void handleBack() {
        if (sheetOpen) { closeSheet(); }
        else { finish(); }
    }

    public void applyInsets(WindowInsets insets) {
        if (VERSION.SDK_INT >= 30) {
            try {
                InsetsApi30.apply(this, insets);
            } catch (Throwable e) {
                insetTop = 0; insetBottom = 0; insetLeft = 0; insetRight = 0;
            }
        } else {
            insetTop = 0; insetBottom = 0; insetLeft = 0; insetRight = 0;
        }
        try { layoutForInsets(); } catch (Throwable e2) { }
    }

    public void layoutForInsets() {
        if (root == null) { return; }
        mainContent.setPadding(Ui.dp(this, 20.0f) + insetLeft, insetTop + Ui.dp(this, 12.0f), Ui.dp(this, 20.0f) + insetRight, 0);
        if (listView != null) {
            listView.setPadding(0, 0, 0, Ui.dp(this, 108.0f) + insetBottom);
        }
        FrameLayout.LayoutParams mlp = (FrameLayout.LayoutParams) miniCard.getLayoutParams();
        mlp.leftMargin = Ui.dp(this, 16.0f) + insetLeft;
        mlp.rightMargin = Ui.dp(this, 16.0f) + insetRight;
        mlp.bottomMargin = Ui.dp(this, 12.0f) + insetBottom;
        miniCard.setLayoutParams(mlp);
        FrameLayout.LayoutParams plp = (FrameLayout.LayoutParams) sheetPanel.getLayoutParams();
        plp.topMargin = insetTop + Ui.dp(this, 10.0f);
        sheetPanel.setLayoutParams(plp);
        sheetPanel.setPadding(Ui.dp(this, 22.0f) + insetLeft, Ui.dp(this, 4.0f), Ui.dp(this, 22.0f) + insetRight, Ui.dp(this, 12.0f) + insetBottom);
        if (sheetArt != null) {
            int sw = getResources().getDisplayMetrics().widthPixels;
            int sh = getResources().getDisplayMetrics().heightPixels;
            int availW = sw - insetLeft - insetRight - Ui.dp(this, 116.0f);
            int size = (int) (sh * 0.245f);
            if (availW < size) { size = availW; }
            int maxSize = Ui.dp(this, 300.0f);
            if (size > maxSize) { size = maxSize; }
            int minSize = Ui.dp(this, 150.0f);
            if (size < minSize) { size = minSize; }
            ViewGroup.LayoutParams alp = sheetArt.getLayoutParams();
            if (alp.width != size || alp.height != size) {
                alp.width = size;
                alp.height = size;
                sheetArt.setLayoutParams(alp);
            }
        }
    }

    // ---------------- data initialization ----------------
    public String readAsset(String path) {
        String result = "";
        try {
            InputStream is = getAssets().open(path);
            byte[] data = Id3Lyrics.readUpTo(is, 262144);
            is.close();
            result = Id3Lyrics.decodeText(data);
        } catch (Throwable e) {
            result = "";
        }
        return result;
    }

    public boolean isHiddenKey(String key) {
        if (key == null) { return false; }
        try {
            String h = prefs.getString("hidden_keys", "");
            return h.indexOf("\n" + key + "\n") >= 0;
        } catch (Throwable e) {
            return false;
        }
    }

    public boolean hasHiddenTracks() {
        try { return prefs.getString("hidden_keys", "").length() > 0; } catch (Throwable e) { return false; }
    }

    public void applyPrefs(Track t) {
        t.favorite = prefs.getBoolean("fav_" + t.key, false);
        t.hidden = isHiddenKey(t.key);
        t.lastPlayed = prefs.getLong("lp_" + t.key, 0L);
        String ol = prefs.getString("ol_" + t.key, "");
        if (ol != null && ol.trim().length() > 0) {
            t.onlineLyrics = ol;
            if (t.lyrics == null || t.lyrics.trim().length() == 0 || t.lyricsState != 2) {
                t.lyrics = ol;
                String ols = prefs.getString("ols_" + t.key, "网易云音乐");
                t.lyricsSource = ols;
                t.lyricsState = 2;
            }
        }
        String oi = prefs.getString("oi_" + t.key, "");
        if (oi != null && oi.trim().length() > 0) {
            t.onlineIntro = oi;
            String ois = prefs.getString("ois_" + t.key, "网易云音乐");
            t.onlineIntroSource = ois;
            t.introBody = oi;
            t.introSource = ois;
            t.introOnline = true;
            t.introState = 2;
        }
        String oa = prefs.getString("oa_" + t.key, "");
        if (oa != null && oa.trim().length() > 0) {
            t.onlineArtist = oa;
            String oas = prefs.getString("oas_" + t.key, "网易云音乐");
            t.onlineArtistSource = oas;
            t.onlineArtistName = prefs.getString("oan_" + t.key, "");
            t.artistBody = oa;
            t.artistSource = oas;
            t.artistOnline = true;
            t.artistState = 2;
        }
    }

    public void addBuiltins() {
        Track ode = new Track("asset", "audio/ode.m4a", "欢乐颂", "Ludwig van Beethoven", "轻律 · 古典试听", 42400L, true, "covers/ode.jpg");
        ode.builtinKey = "ode";
        ode.localLyrics = readAsset("lrc/ode.lrc");
        ode.lyrics = ode.localLyrics;
        ode.lyricsSource = "内置歌词";
        ode.lyricsState = 2;
        ode.localArtistName = "Ludwig van Beethoven";
        ode.localIntro = "《欢乐颂》（Ode to Joy）是贝多芬《第九交响曲》第四乐章的合唱主题，旋律取材自德国诗人席勒的同名颂诗。\n\n本曲为轻律内置的合成演奏试听片段：温暖的钢琴音色呈现主题旋律，配以柔和的铺底与分解和弦，适合体验歌词同步、进度拖动与播放控制。\n\n在「歌手」页可联网刮削贝多芬的详细生平，在「简介」页可联网获取网易云音乐的匹配资料。";
        ode.localArtistBio = "路德维希·范·贝多芬（Ludwig van Beethoven，1770—1827），德国作曲家、钢琴家，维也纳古典乐派代表人物之一。\n\n他的创作横跨古典主义与浪漫主义，代表作包括九部交响曲（《英雄》《命运》《田园》《合唱》等）、三十二首钢琴奏鸣曲以及《致爱丽丝》等。\n\n内置资料 · 点击下方按钮可联网刮削歌手简介与代表作品。";
        applyLocalData(ode);
        applyPrefs(ode);
        if (!ode.hidden) { allTracks.add(ode); }

        Track canon = new Track("asset", "audio/canon.m4a", "卡农", "Johann Pachelbel", "轻律 · 古典试听", 48564L, true, "covers/canon.jpg");
        canon.builtinKey = "canon";
        canon.localLyrics = readAsset("lrc/canon.lrc");
        canon.lyrics = canon.localLyrics;
        canon.lyricsSource = "内置歌词";
        canon.lyricsState = 2;
        canon.localArtistName = "Johann Pachelbel";
        canon.localIntro = "《D 大调卡农》（Canon in D）是巴洛克时期作曲家约翰·帕赫贝尔最广为人知的作品，以严格的三声部卡农与固定低音和声进行写成。\n\n本曲为轻律内置的合成演奏试听片段：竖琴般的分解和弦贯穿始终，第二遍加入主题旋律，层层叠加，展现卡农“追逐与回应”的结构之美。\n\n点击下方按钮可通过网络刮削网易云音乐中的歌曲与专辑资料。";
        canon.localArtistBio = "约翰·帕赫贝尔（Johann Pachelbel，1653—1706），德国巴洛克时期作曲家、管风琴家，曾在多座教堂担任管风琴师。\n\n他的音乐对巴赫及后世作曲家产生过影响，代表作《D 大调卡农》以简洁优美的和声进行流传至今。\n\n内置资料 · 点击下方按钮可联网刮削歌手简介与代表作品。";
        applyLocalData(canon);
        applyPrefs(canon);
        if (!canon.hidden) { allTracks.add(canon); }
    }

    public ArrayList queryLocalTracks() {
        ArrayList out = new ArrayList();
        Cursor c = null;
        try {
            String[] cols = new String[] { Media._ID, Media.TITLE, Media.ARTIST, Media.ALBUM, Media.DURATION, Media.DATA, Media.MIME_TYPE, Media.DISPLAY_NAME, Media.ALBUM_ID };
            c = getContentResolver().query(Media.EXTERNAL_CONTENT_URI, cols, "IS_MUSIC != 0", null, "TITLE ASC");
            while (c != null && c.moveToNext() && out.size() < 1500) {
                long id = c.getLong(0);
                String title = c.getString(1);
                String artist = c.getString(2);
                String album = c.getString(3);
                long dur = c.getLong(4);
                String data = c.getString(5);
                String mime = c.getString(6);
                String disp = c.getString(7);
                long albumId = c.getLong(8);
                if (dur < 1000L) { continue; }
                if ((title == null || title.trim().length() == 0) && (disp == null || disp.trim().length() == 0)) { continue; }
                String ttl = Ui.cleanText(title, Ui.cleanText(disp, "未知歌曲"));
                String art = Ui.cleanText(artist, "未知歌手");
                String alb = Ui.cleanText(album, "");
                Uri uri = ContentUris.withAppendedId(Media.EXTERNAL_CONTENT_URI, id);
                Track t = new Track("local", uri.toString(), ttl, art, alb, dur, false, null);
                t.id = id;
                t.albumId = albumId;
                t.dataPath = data;
                t.mime = mime;
                t.displayName = disp;
                applyPrefs(t);
                if (!t.hidden) { out.add(t); }
            }
        } catch (Throwable e) {
            out.clear();
        }
        if (c != null) {
            try { c.close(); } catch (Throwable e2) { }
        }
        return out;
    }

    public Track findByKey(String key) {
        for (int i = 0; i < allTracks.size(); i++) {
            Track t = (Track) allTracks.get(i);
            if (t.key.equals(key)) { return t; }
        }
        return null;
    }

    public void rescanLocal() {
        SwipeRow.closeOpenRow();
        ArtCache.clearFailed();
        String curKey = currentTrack != null ? currentTrack.key : "";
        allTracks = new ArrayList();
        addBuiltins();
        ArrayList locals = queryLocalTracks();
        for (int i = 0; i < locals.size(); i++) { allTracks.add(locals.get(i)); }
        Track found = findByKey(curKey);
        if (found != null) {
            currentTrack = found;
        } else {
            if ((playing || preparing) && curKey.length() > 0) {
                releasePlayer();
                pendingAutoPlay = false;
                updatePlayIcons();
            }
            if (allTracks.size() > 0) { currentTrack = (Track) allTracks.get(0); }
            else { currentTrack = null; }
        }
        durationMs = currentTrack != null ? (int) currentTrack.durationMs : 0;
        refreshList();
        updateMini();
        updateTransportButtons();
        updateFavIcon();
        updateAuroraPalette();
        if (sheetOpen) {
            if (currentTrack != null) { syncSheetForTrack(); }
            else { closeSheet(); }
        }
        updateMediaCenter();
    }

    public void restoreHiddenTracks() {
        try { prefs.edit().remove("hidden_keys").apply(); } catch (Throwable e) { }
        rescanLocal();
        Toast.makeText(this, "已恢复已移除的歌曲", 0).show();
    }

    public boolean onLongClick(View v) {
        if (v == refreshBtn) {
            if (hasHiddenTracks()) { restoreHiddenTracks(); }
            else { Toast.makeText(this, "没有已移除的歌曲", 0).show(); }
            return true;
        }
        return false;
    }

    public void deleteTrack(Track t) {
        if (t == null || isFinishing()) { return; }
        if (t.hidden && allTracks.indexOf(t) < 0) { return; }
        SwipeRow.closeOpenRow();
        try {
            String keys = prefs.getString("hidden_keys", "");
            if (keys.indexOf("\n" + t.key + "\n") < 0) {
                keys = keys + "\n" + t.key + "\n";
                prefs.edit().putString("hidden_keys", keys).apply();
            }
        } catch (Throwable e) { }
        t.hidden = true;
        int idx = allTracks.indexOf(t);
        if (idx < 0) { idx = 0; }
        boolean wasPlaying = playing || preparing;
        boolean wasCurrent = currentTrack != null && currentTrack.key.equals(t.key);
        allTracks.remove(t);
        if (wasCurrent) {
            if (allTracks.size() > 0) {
                int ni = idx;
                if (ni >= allTracks.size()) { ni = allTracks.size() - 1; }
                Track nxt = (Track) allTracks.get(ni);
                if (wasPlaying) {
                    selectTrack(nxt, true);
                } else {
                    releasePlayer();
                    pendingAutoPlay = false;
                    currentTrack = nxt;
                    durationMs = (int) nxt.durationMs;
                    positionMs = 0;
                    recycleArtwork();
                    currentArtworkKey = "";
                    updateMini();
                    updateFavIcon();
                    updateTransportButtons();
                    updatePlayIcons();
                    if (sheetOpen) { syncSheetForTrack(); }
                    updateAuroraPalette();
                    updateMediaCenter();
                }
            } else {
                releasePlayer();
                pendingAutoPlay = false;
                currentTrack = null;
                durationMs = 0;
                positionMs = 0;
                recycleArtwork();
                currentArtworkKey = "";
                if (sheetOpen) { closeSheet(); }
                updateMini();
                updateFavIcon();
                updateTransportButtons();
                updatePlayIcons();
                updateMediaCenter();
            }
        }
        refreshList();
        updateAuroraPalette();
        Toast.makeText(this, "已从曲库移除：" + t.title, 0).show();
    }

    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_AUDIO) {
            rescanLocal();
            if (hasAudioPermission()) {
                Toast.makeText(this, "曲库已更新，共 " + allTracks.size() + " 首歌曲", 0).show();
            } else {
                Toast.makeText(this, "未获得音频权限，仅显示内置试听曲目", 0).show();
            }
        }
    }

    public void onRefreshClick() {
        SwipeRow.closeOpenRow();
        if (!hasAudioPermission()) {
            requestPermissions(new String[] { audioPermission() }, REQ_AUDIO);
        } else {
            rescanLocal();
            Toast.makeText(this, "曲库已更新，共 " + allTracks.size() + " 首歌曲", 0).show();
        }
    }

    // ---------------- UI construction ----------------
    public void applyLocalData(Track t) {
        if (!t.introOnline && (t.introBody == null || t.introBody.length() == 0)) {
            t.introBody = t.localIntro;
            t.introSource = "内置资料";
        }
        if (!t.artistOnline && (t.artistBody == null || t.artistBody.length() == 0)) {
            t.artistBody = t.localArtistBio;
            t.artistSource = "内置资料";
        }
    }

    public TextView makeChip(String label, int mode) {
        TextView tv = Ui.text(this, label, 14.0f, Theme.onSurfaceVariant, Theme.fontMedium);
        tv.setGravity(Gravity.CENTER);
        tv.setSingleLine(true);
        int h = Ui.dp(this, 40.0f);
        int ph = Ui.dp(this, 18.0f);
        tv.setPadding(ph, 0, ph, 0);
        tv.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, h));
        tv.setClickable(true);
        tv.setFocusable(true);
        tv.setOnClickListener(this);
        tv.setContentDescription(label);
        return tv;
    }

    public void addPress(View v, float scale) {
        if (v == null) { return; }
        try { v.setOnTouchListener(new PressScaleListener(scale)); } catch (Throwable e) { }
    }

    public int sheetAccent() { return Theme.dark ? 0xFF6A4CFF : Theme.primary; }
    public int sheetOnAccent() { return Theme.dark ? 0xFFFFFFFF : Theme.onPrimary; }
    public int sheetAccentText() { return Theme.dark ? 0xFFC8BFFF : Theme.primary; }
    public int sheetMuted() { return Theme.dark ? 0xCCFFFFFF : Theme.onSurfaceVariant; }
    public int sheetSource() { return Theme.dark ? 0xB3FFFFFF : Theme.onSurfaceVariant; }
    public int sheetError() { return Theme.dark ? 0xFFFFB4AB : Theme.error; }

    public void buildUi() {
        root = new FrameLayout(this);
        root.setBackgroundColor(Theme.backdrop);
        page = new PullDownPage(this);
        page.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        root.addView(page);
        mainBackdrop = new MainBackdropView(this);
        mainBackdrop.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        mainBackdrop.setVisibility(Theme.dark ? View.VISIBLE : View.GONE);
        if (currentTrack != null) { mainBackdrop.setPalette(currentTrack.colorA, currentTrack.colorB, currentTrack.colorC); }
        page.addView(mainBackdrop);
        mainContent = new LinearLayout(this);
        mainContent.setOrientation(LinearLayout.VERTICAL);
        mainContent.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        page.addView(mainContent);

        LinearLayout headerRow = new LinearLayout(this);
        headerRow.setOrientation(LinearLayout.HORIZONTAL);
        headerRow.setGravity(Gravity.CENTER_VERTICAL);
        headerRow.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        TextView title = Ui.text(this, "歌曲", 36.0f, Theme.onBg, Theme.fontBold);
        title.setLetterSpacing(0.0f);
        title.setContentDescription("歌曲");
        LinearLayout.LayoutParams tlp = new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1.0f);
        title.setLayoutParams(tlp);
        headerRow.addView(title);
        refreshBtn = Ui.circleButton(this, "refresh", Theme.surfaceContainerHigh, Theme.onSurfaceVariant, 48, 24);
        refreshBtn.setOnClickListener(this);
        refreshBtn.setOnLongClickListener(this);
        addPress(refreshBtn, 0.92f);
        refreshBtn.setContentDescription("刷新本地曲库，长按恢复已移除的歌曲");
        headerRow.addView(refreshBtn);
        mainContent.addView(headerRow);

        subtitleText = Ui.text(this, "本地音乐 · 正在载入", 14.0f, Theme.onSurfaceVariant, Theme.fontRegular);
        LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT);
        slp.setMargins(Ui.dp(this, 2.0f), Ui.dp(this, 6.0f), 0, 0);
        subtitleText.setLayoutParams(slp);
        mainContent.addView(subtitleText);

        LinearLayout chipsRow = new LinearLayout(this);
        chipsRow.setOrientation(LinearLayout.HORIZONTAL);
        chipsRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        clp.setMargins(0, Ui.dp(this, 16.0f), 0, Ui.dp(this, 6.0f));
        chipsRow.setLayoutParams(clp);
        chipAll = makeChip("全部", 0);
        chipFav = makeChip("收藏", 1);
        chipRecent = makeChip("最近", 2);
        LinearLayout.LayoutParams c1 = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, Ui.dp(this, 40.0f));
        c1.setMargins(0, 0, Ui.dp(this, 8.0f), 0);
        chipAll.setLayoutParams(c1);
        LinearLayout.LayoutParams c2 = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, Ui.dp(this, 40.0f));
        c2.setMargins(0, 0, Ui.dp(this, 8.0f), 0);
        chipFav.setLayoutParams(c2);
        chipsRow.addView(chipAll);
        chipsRow.addView(chipFav);
        chipsRow.addView(chipRecent);
        mainContent.addView(chipsRow);

        FrameLayout listWrap = new FrameLayout(this);
        listWrap.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, 0, 1.0f));
        listView = new ListView(this);
        listView.setDivider(null);
        listView.setDividerHeight(0);
        listView.setVerticalScrollBarEnabled(false);
        listView.setOverScrollMode(View.OVER_SCROLL_NEVER);
        listView.setClipToPadding(false);
        listView.setSelector(new ColorDrawable(0x00000000));
        listView.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        adapter = new TrackAdapter(this);
        listView.setAdapter(adapter);
        page.scrollView = listView;
        listWrap.addView(listView);
        emptyHint = Ui.text(this, "", 15.0f, Theme.onSurfaceVariant, Theme.fontRegular);
        emptyHint.setGravity(Gravity.CENTER);
        emptyHint.setLineSpacing(0.0f, 1.25f);
        emptyHint.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT, Gravity.CENTER));
        emptyHint.setVisibility(View.GONE);
        listWrap.addView(emptyHint);
        mainContent.addView(listWrap);

        buildMini();
        buildSheet();
        root.addView(sheetRoot);
    }

    public void buildMini() {
        miniCard = new FrameLayout(this);
        miniCard.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT, Gravity.BOTTOM));
        float r = Ui.dp(this, 28.0f);
        miniCard.setBackground(Ui.squircleRipple(Theme.rippleStrong, Theme.surfaceContainerHigh, Theme.cardStroke, Ui.dp(this, 1.0f), r));
        miniCard.setElevation(Ui.dp(this, 4.0f));
        miniCard.setClickable(true);
        miniCard.setFocusable(true);
        miniCard.setOnClickListener(this);
        miniCard.setContentDescription("打开正在播放");
        LinearLayout inner = new LinearLayout(this);
        inner.setOrientation(LinearLayout.HORIZONTAL);
        inner.setGravity(Gravity.CENTER_VERTICAL);
        inner.setPadding(Ui.dp(this, 10.0f), Ui.dp(this, 10.0f), Ui.dp(this, 8.0f), Ui.dp(this, 14.0f));
        inner.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        miniCover = new CoverView(this);
        miniCover.setLayoutParams(new LinearLayout.LayoutParams(Ui.dp(this, 48.0f), Ui.dp(this, 48.0f)));
        inner.addView(miniCover);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1.0f);
        clp.setMargins(Ui.dp(this, 12.0f), 0, Ui.dp(this, 8.0f), 0);
        col.setLayoutParams(clp);
        miniTitle = Ui.text(this, "未在播放", 15.0f, Theme.onSurface, Theme.fontMedium);
        miniTitle.setSingleLine(true);
        miniTitle.setEllipsize(TruncateAt.END);
        col.addView(miniTitle);
        miniArtist = Ui.text(this, "选择一首歌曲开始播放", 12.5f, Theme.onSurfaceVariant, Theme.fontRegular);
        miniArtist.setSingleLine(true);
        miniArtist.setEllipsize(TruncateAt.END);
        LinearLayout.LayoutParams al = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        al.setMargins(0, Ui.dp(this, 2.0f), 0, 0);
        miniArtist.setLayoutParams(al);
        col.addView(miniArtist);
        inner.addView(col);
        miniPlay = Ui.circleButton(this, "play_arrow", Theme.primary, Theme.onPrimary, 44, 24);
        miniPlay.setOnClickListener(this);
        miniPlay.setContentDescription("播放");
        addPress(miniPlay, 0.92f);
        inner.addView(miniPlay);
        miniNext = Ui.circleButton(this, "skip_next", 0, Theme.onSurface, 44, 28);
        miniNext.setOnClickListener(this);
        miniNext.setContentDescription("下一首");
        addPress(miniNext, 0.92f);
        inner.addView(miniNext);
        miniCard.addView(inner);
        miniProgress = new MiniProgressView(this);
        FrameLayout.LayoutParams plp = new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, Ui.dp(this, 6.0f), Gravity.BOTTOM);
        plp.setMargins(Ui.dp(this, 74.0f), 0, Ui.dp(this, 18.0f), Ui.dp(this, 7.0f));
        miniProgress.setLayoutParams(plp);
        miniCard.addView(miniProgress);
        page.addView(miniCard);
    }

    public void buildSheet() {
        sheetRoot = new FrameLayout(this);
        sheetRoot.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        sheetRoot.setVisibility(View.GONE);
        sheetScrim = new View(this);
        sheetScrim.setBackgroundColor(0xFF000000);
        sheetScrim.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        sheetScrim.setOnClickListener(this);
        sheetScrim.setContentDescription("关闭正在播放");
        sheetRoot.addView(sheetScrim);
        sheetPanel = new AuroraPanel(this);
        sheetPanel.setOrientation(LinearLayout.VERTICAL);
        if (currentTrack != null) { sheetPanel.setPalette(currentTrack.colorA, currentTrack.colorB, currentTrack.colorC); }
        sheetPanel.setClickable(true);
        try { sheetPanel.setOnTouchListener(new SheetSwipeListener(this)); } catch (Throwable e0) { }
        FrameLayout.LayoutParams plp = new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT, Gravity.BOTTOM);
        plp.topMargin = Ui.dp(this, 64.0f);
        sheetPanel.setLayoutParams(plp);
        buildSheetTop();
        buildSheetArt();
        buildSheetInfo();
        buildSheetSeek();
        buildSheetControls();
        buildSheetTabs();
        buildSheetContent();
        sheetRoot.addView(sheetPanel);
    }

    public void buildSheetTop() {
        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);
        top.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, Ui.dp(this, 52.0f)));
        if (Theme.dark) {
            sheetClose = Ui.circleButton(this, "chevron_down", 0x4D0A0812, 0xFFFFFFFF, 48, 28);
        } else {
            sheetClose = Ui.circleButton(this, "chevron_down", 0, Theme.onSurface, 48, 28);
        }
        sheetClose.setOnClickListener(this);
        sheetClose.setContentDescription("收起正在播放");
        addPress(sheetClose, 0.92f);
        top.addView(sheetClose);
        TextView label = Ui.text(this, "正在播放", 15.0f, Theme.dark ? 0xE6FFFFFF : Theme.onSurfaceVariant, Theme.fontMedium);
        LinearLayout.LayoutParams llp = new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1.0f);
        llp.setMargins(Ui.dp(this, 4.0f), 0, Ui.dp(this, 6.0f), 0);
        label.setLayoutParams(llp);
        top.addView(label);
        sheetPanel.addView(top);
    }

    public void buildSheetArt() {
        sheetArt = new ArtworkView(this);
        int size = Ui.dp(this, 228.0f);
        LinearLayout.LayoutParams alp = new LinearLayout.LayoutParams(size, size);
        alp.gravity = Gravity.CENTER_HORIZONTAL;
        alp.topMargin = Ui.dp(this, 2.0f);
        sheetArt.setLayoutParams(alp);
        sheetPanel.addView(sheetArt);
    }

    public void buildSheetInfo() {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        rlp.setMargins(0, Ui.dp(this, 12.0f), 0, 0);
        row.setLayoutParams(rlp);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setLayoutParams(new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1.0f));
        sheetTitle = Ui.text(this, "", 22.0f, Theme.dark ? 0xFFFFFFFF : Theme.onSurface, Theme.fontBold);
        sheetTitle.setSingleLine(true);
        sheetTitle.setEllipsize(TruncateAt.END);
        if (Theme.dark) {
            try { sheetTitle.setShadowLayer(Ui.dp(this, 6.0f), 0.0f, Ui.dp(this, 2.0f), 0xB3000000); } catch (Throwable e) { }
        }
        col.addView(sheetTitle);
        sheetArtist = Ui.text(this, "", 14.5f, Theme.dark ? 0xCCFFFFFF : Theme.onSurfaceVariant, Theme.fontRegular);
        sheetArtist.setSingleLine(true);
        sheetArtist.setEllipsize(TruncateAt.END);
        if (Theme.dark) {
            try { sheetArtist.setShadowLayer(Ui.dp(this, 4.0f), 0.0f, Ui.dp(this, 1.0f), 0xA6000000); } catch (Throwable e) { }
        }
        LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        slp.setMargins(0, Ui.dp(this, 4.0f), 0, 0);
        sheetArtist.setLayoutParams(slp);
        col.addView(sheetArtist);
        row.addView(col);
        if (Theme.dark) {
            sheetFav = Ui.circleButton(this, "favorite_border", 0x4D0A0812, 0xFFFFFFFF, 48, 26);
        } else {
            sheetFav = Ui.circleButton(this, "favorite_border", 0, Theme.onSurfaceVariant, 48, 26);
        }
        sheetFav.setOnClickListener(this);
        sheetFav.setContentDescription("收藏");
        addPress(sheetFav, 0.92f);
        row.addView(sheetFav);
        sheetPanel.addView(row);
    }

    public void buildSheetSeek() {
        seekBar = new SeekBarView(this, this);
        seekBar.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, Ui.dp(this, 40.0f)));
        sheetPanel.addView(seekBar);
        LinearLayout times = new LinearLayout(this);
        times.setOrientation(LinearLayout.HORIZONTAL);
        times.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        timeElapsed = Ui.text(this, "0:00", 12.0f, Theme.dark ? 0xCCFFFFFF : Theme.onSurfaceVariant, Theme.fontMedium);
        timeElapsed.setLayoutParams(new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1.0f));
        timeElapsed.setGravity(Gravity.START);
        timeTotal = Ui.text(this, "0:00", 12.0f, Theme.dark ? 0xCCFFFFFF : Theme.onSurfaceVariant, Theme.fontMedium);
        timeTotal.setGravity(Gravity.END);
        times.addView(timeElapsed);
        times.addView(timeTotal);
        sheetPanel.addView(times);
    }

    public LinearLayout centerSlot(View child) {
        LinearLayout slot = new LinearLayout(this);
        slot.setOrientation(LinearLayout.HORIZONTAL);
        slot.setGravity(Gravity.CENTER);
        slot.setClipChildren(false);
        slot.setClipToPadding(false);
        slot.setLayoutParams(new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1.0f));
        slot.addView(child);
        return slot;
    }

    public LinearLayout fixedSlot(View child) {
        LinearLayout slot = new LinearLayout(this);
        slot.setOrientation(LinearLayout.HORIZONTAL);
        slot.setGravity(Gravity.CENTER);
        slot.setClipChildren(false);
        slot.setClipToPadding(false);
        slot.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT));
        slot.addView(child);
        return slot;
    }

    public void buildSheetControls() {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setClipChildren(false);
        row.setClipToPadding(false);
        LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, Ui.dp(this, 80.0f));
        rlp.setMargins(0, Ui.dp(this, 4.0f), 0, 0);
        row.setLayoutParams(rlp);
        if (Theme.dark) {
            btnRepeat = Ui.circleButton(this, "repeat", 0x400A0812, 0xCCFFFFFF, 48, 24);
            btnPrev = Ui.circleButton(this, "skip_previous", 0x400A0812, 0xFFFFFFFF, 48, 30);
            btnNext = Ui.circleButton(this, "skip_next", 0x400A0812, 0xFFFFFFFF, 48, 30);
            btnShuffle = Ui.circleButton(this, "shuffle", 0x400A0812, 0xCCFFFFFF, 48, 24);
        } else {
            btnRepeat = Ui.circleButton(this, "repeat", 0, Theme.onSurfaceVariant, 48, 24);
            btnPrev = Ui.circleButton(this, "skip_previous", 0, Theme.onSurface, 48, 30);
            btnNext = Ui.circleButton(this, "skip_next", 0, Theme.onSurface, 48, 30);
            btnShuffle = Ui.circleButton(this, "shuffle", 0, Theme.onSurfaceVariant, 48, 24);
        }
        btnRepeat.setOnClickListener(this);
        btnRepeat.setContentDescription("循环模式");
        addPress(btnRepeat, 0.92f);
        row.addView(centerSlot(btnRepeat));
        btnPrev.setOnClickListener(this);
        btnPrev.setContentDescription("上一首");
        addPress(btnPrev, 0.92f);
        row.addView(centerSlot(btnPrev));
        // 中间播放键使用固定宽度槽位，避免窄屏时被两侧等分槽位裁切/遮挡
        playBig = Ui.circleButton(this, "play_arrow", sheetAccent(), sheetOnAccent(), 72, 36);
        playBig.setOnClickListener(this);
        playBig.setContentDescription("播放");
        addPress(playBig, 0.94f);
        row.addView(fixedSlot(playBig));
        btnNext.setOnClickListener(this);
        btnNext.setContentDescription("下一首");
        addPress(btnNext, 0.92f);
        row.addView(centerSlot(btnNext));
        btnShuffle.setOnClickListener(this);
        btnShuffle.setContentDescription("随机播放");
        addPress(btnShuffle, 0.92f);
        row.addView(centerSlot(btnShuffle));
        sheetPanel.addView(row);
    }

    public void buildSheetTabs() {
        LinearLayout tabs = new LinearLayout(this);
        tabs.setOrientation(LinearLayout.HORIZONTAL);
        tabs.setClipChildren(false);
        tabs.setClipToPadding(false);
        tabs.setClickable(false);
        tabs.setFocusable(false);
        float tabR = (float) Ui.dp(this, 23.0f);
        if (Theme.dark) {
            tabs.setBackground(new SquircleDrawable(0xA61C1728, 0, 0.0f, tabR));
            tabs.setForeground(new SquircleDrawable(0x00000000, 0x3DFFFFFF, (float) Ui.dp(this, 1.0f), tabR));
        } else {
            tabs.setBackground(new SquircleDrawable(Theme.surfaceContainerHigh, 0, 0.0f, tabR));
        }
        LinearLayout.LayoutParams tlp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, Ui.dp(this, 46.0f));
        tlp.setMargins(0, Ui.dp(this, 10.0f), 0, Ui.dp(this, 6.0f));
        tabs.setLayoutParams(tlp);
        tabLyrics = Ui.text(this, "歌词", 14.5f, Theme.dark ? 0xE6FFFFFF : Theme.onSurfaceVariant, Theme.fontMedium);
        tabLyrics.setGravity(Gravity.CENTER);
        tabLyrics.setLayoutParams(new LinearLayout.LayoutParams(0, LayoutParams.MATCH_PARENT, 1.0f));
        tabLyrics.setClickable(true);
        tabLyrics.setFocusable(true);
        tabLyrics.setOnClickListener(this);
        tabLyrics.setContentDescription("歌词");
        tabIntro = Ui.text(this, "简介", 14.5f, Theme.dark ? 0xE6FFFFFF : Theme.onSurfaceVariant, Theme.fontMedium);
        tabIntro.setGravity(Gravity.CENTER);
        tabIntro.setLayoutParams(new LinearLayout.LayoutParams(0, LayoutParams.MATCH_PARENT, 1.0f));
        tabIntro.setClickable(true);
        tabIntro.setFocusable(true);
        tabIntro.setOnClickListener(this);
        tabIntro.setContentDescription("歌曲简介");
        tabArtist = Ui.text(this, "歌手", 14.5f, Theme.dark ? 0xE6FFFFFF : Theme.onSurfaceVariant, Theme.fontMedium);
        tabArtist.setGravity(Gravity.CENTER);
        tabArtist.setLayoutParams(new LinearLayout.LayoutParams(0, LayoutParams.MATCH_PARENT, 1.0f));
        tabArtist.setClickable(true);
        tabArtist.setFocusable(true);
        tabArtist.setOnClickListener(this);
        tabArtist.setContentDescription("歌手资料");
        tabs.addView(tabLyrics);
        tabs.addView(tabIntro);
        tabs.addView(tabArtist);
        sheetPanel.addView(tabs);
    }

    public void buildSheetContent() {
        FrameLayout content;
        if (Theme.dark) {
            content = new GlassCard(this, 0xA81D1829, 0x9C161222, 0x3DFFFFFF, (float) Ui.dp(this, 1.0f), (float) Ui.dp(this, 28.0f));
        } else {
            content = new SquircleCard(this, Ui.withAlpha(Theme.surfaceContainerHigh, 0xD0), Ui.dp(this, 28.0f));
        }
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, 0, 1.0f);
        clp.setMargins(0, Ui.dp(this, 6.0f), 0, 0);
        content.setLayoutParams(clp);
        int cp = Ui.dp(this, 8.0f);
        content.setPadding(cp, cp, cp, cp);
        lyricsView = new LyricsView(this);
        lyricsView.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        content.addView(lyricsView);

        lyricsMsgBox = new LinearLayout(this);
        lyricsMsgBox.setOrientation(LinearLayout.VERTICAL);
        lyricsMsgBox.setGravity(Gravity.CENTER);
        lyricsMsgBox.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        int hp = Ui.dp(this, 18.0f);
        lyricsMsgBox.setPadding(hp, 0, hp, Ui.dp(this, 16.0f));
        lyricsMsgBox.setVisibility(View.GONE);
        lyricsMsgTitle = Ui.text(this, "", 17.0f, Theme.dark ? 0xFFFFFFFF : Theme.onSurface, Theme.fontMedium);
        lyricsMsgTitle.setGravity(Gravity.CENTER);
        lyricsMsgTitle.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        lyricsMsgSub = Ui.text(this, "", 13.5f, Theme.dark ? 0xCCFFFFFF : Theme.onSurfaceVariant, Theme.fontRegular);
        lyricsMsgSub.setGravity(Gravity.CENTER);
        lyricsMsgSub.setLineSpacing(0.0f, 1.2f);
        LinearLayout.LayoutParams mslp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        mslp.setMargins(0, Ui.dp(this, 8.0f), 0, 0);
        lyricsMsgSub.setLayoutParams(mslp);
        if (Theme.dark) {
            lyricsRetry = Ui.pillButton(this, "重试", sheetAccent(), sheetOnAccent());
        } else {
            lyricsRetry = Ui.pillButton(this, "重试", Theme.primaryContainer, Theme.onPrimaryContainer);
        }
        LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, Ui.dp(this, 44.0f));
        rlp.setMargins(0, Ui.dp(this, 16.0f), 0, 0);
        rlp.gravity = Gravity.CENTER_HORIZONTAL;
        lyricsRetry.setLayoutParams(rlp);
        lyricsRetry.setOnClickListener(this);
        lyricsRetry.setContentDescription("重新搜索歌词");
        addPress(lyricsRetry, 0.94f);
        lyricsMsgBox.addView(lyricsMsgTitle);
        lyricsMsgBox.addView(lyricsMsgSub);
        lyricsMsgBox.addView(lyricsRetry);
        content.addView(lyricsMsgBox);

        introScroll = new ScrollView(this);
        introScroll.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        introScroll.setVerticalScrollBarEnabled(false);
        introScroll.setVisibility(View.GONE);
        introBox = new LinearLayout(this);
        introBox.setOrientation(LinearLayout.VERTICAL);
        introScroll.addView(introBox, new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        content.addView(introScroll);

        artistScroll = new ScrollView(this);
        artistScroll.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        artistScroll.setVerticalScrollBarEnabled(false);
        artistScroll.setVisibility(View.GONE);
        artistBox = new LinearLayout(this);
        artistBox.setOrientation(LinearLayout.VERTICAL);
        artistScroll.addView(artistBox, new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        content.addView(artistScroll);

        sheetPanel.addView(content);
    }

    // ---------------- list / mini / sheet sync ----------------
    public void styleChip(TextView tv, boolean selected) {
        tv.setTextColor(selected ? Theme.onPrimary : Theme.onSurfaceVariant);
        tv.setTypeface(selected ? Theme.fontBold : Theme.fontMedium);
        int color = selected ? Theme.primary : Theme.surfaceContainerHigh;
        float r = Ui.dp(this, 20.0f);
        tv.setBackground(Ui.rippleRound(Theme.ripple, Ui.round(color, r), r));
    }

    public void refreshList() {
        SwipeRow.closeOpenRow();
        ArrayList out = new ArrayList();
        if (filterMode == 1) {
            for (int i = 0; i < allTracks.size(); i++) {
                Track t = (Track) allTracks.get(i);
                if (t.favorite) { out.add(t); }
            }
        } else if (filterMode == 2) {
            for (int i = 0; i < allTracks.size(); i++) { out.add(allTracks.get(i)); }
            for (int i = 1; i < out.size(); i++) {
                Track key = (Track) out.get(i);
                int j = i - 1;
                while (j >= 0 && ((Track) out.get(j)).lastPlayed < key.lastPlayed) {
                    out.set(j + 1, out.get(j));
                    j = j - 1;
                }
                out.set(j + 1, key);
            }
        } else {
            for (int i = 0; i < allTracks.size(); i++) { out.add(allTracks.get(i)); }
        }
        visibleTracks = out;
        adapter.tracks = out;
        adapter.notifyDataSetChanged();
        if (subtitleText != null) { subtitleText.setText("本地音乐 · 共 " + allTracks.size() + " 首"); }
        styleChip(chipAll, filterMode == 0);
        styleChip(chipFav, filterMode == 1);
        styleChip(chipRecent, filterMode == 2);
        if (out.size() == 0) {
            String hint = "还没有收藏的歌曲\n点亮歌曲右侧的爱心即可收藏";
            if (filterMode == 2) { hint = "暂无最近播放记录\n播放任意歌曲后会出现在这里"; }
            else if (filterMode == 0) {
                if (hasHiddenTracks()) { hint = "曲库暂无歌曲\n长按右上角刷新按钮可恢复已移除的歌曲"; }
                else { hint = "未找到本地音乐\n点击右上角刷新并允许访问音频文件"; }
            }
            emptyHint.setText(hint);
            emptyHint.setVisibility(View.VISIBLE);
        } else {
            emptyHint.setVisibility(View.GONE);
        }
    }

    public boolean isCurrentTrack(Track t) {
        return currentTrack != null && t != null && currentTrack.key.equals(t.key);
    }
    public boolean isPlayingNow() { return playing; }
    public boolean isPreparingNow() { return preparing; }

    public void updateMini() {
        if (currentTrack == null) {
            if (miniCover != null) { miniCover.setTrack(null); }
            if (miniProgress != null) { miniProgress.setFraction(0.0f); }
            miniTitle.setText("未在播放");
            miniArtist.setText("选择一首歌曲开始播放");
            updatePlayIcons();
            return;
        }
        miniCover.setTrack(currentTrack);
        miniTitle.setText(currentTrack.title);
        miniArtist.setText(currentTrack.subtitle());
        updatePlayIcons();
        updateMiniProgress();
    }

    public void updateMiniProgress() {
        int dur = durationMs > 0 ? durationMs : 1;
        float f = (float) positionMs / (float) dur;
        if (f < 0.0f) { f = 0.0f; }
        if (f > 1.0f) { f = 1.0f; }
        if (miniProgress != null) { miniProgress.setFraction(f); }
    }

    public void updatePlayIcons() {
        boolean pauseIcon = playing;
        if (miniPlay != null) {
            miniPlay.setImageBitmap(Ui.icon(this, pauseIcon ? "pause" : "play_arrow"));
            miniPlay.setColorFilter(Theme.onPrimary, Mode.SRC_IN);
            miniPlay.setContentDescription(pauseIcon ? "暂停" : "播放");
        }
        if (playBig != null) {
            playBig.setImageBitmap(Ui.icon(this, pauseIcon ? "pause" : "play_arrow"));
            playBig.setColorFilter(Theme.dark ? 0xFFFFFFFF : Theme.onPrimary, Mode.SRC_IN);
            playBig.setContentDescription(pauseIcon ? "暂停" : "播放");
        }
    }

    public void updateFavIcon() {
        if (sheetFav == null) { return; }
        boolean fav = currentTrack != null && currentTrack.favorite;
        sheetFav.setImageBitmap(Ui.icon(this, fav ? "favorite" : "favorite_border"));
        if (Theme.dark) {
            sheetFav.setColorFilter(fav ? 0xFFC8BFFF : 0xFFFFFFFF, Mode.SRC_IN);
        } else {
            sheetFav.setColorFilter(fav ? Theme.primary : Theme.onSurfaceVariant, Mode.SRC_IN);
        }
        sheetFav.setContentDescription(fav ? "取消收藏" : "收藏");
    }

    public void toggleFavorite(Track t) {
        if (t == null) { return; }
        t.favorite = !t.favorite;
        prefs.edit().putBoolean("fav_" + t.key, t.favorite).apply();
        if (filterMode == 1) { refreshList(); }
        else { adapter.notifyDataSetChanged(); }
        updateFavIcon();
    }

    public void updateTransportButtons() {
        if (btnRepeat == null) { return; }
        boolean dk = Theme.dark;
        int activeC = dk ? 0xFFC8BFFF : Theme.primary;
        int idleC = dk ? 0xCCFFFFFF : Theme.onSurfaceVariant;
        if (repeatMode == 2) {
            btnRepeat.setImageBitmap(Ui.icon(this, "repeat_one"));
            btnRepeat.setColorFilter(activeC, Mode.SRC_IN);
            btnRepeat.setContentDescription("单曲循环");
        } else {
            btnRepeat.setImageBitmap(Ui.icon(this, "repeat"));
            btnRepeat.setColorFilter(repeatMode == 1 ? activeC : idleC, Mode.SRC_IN);
            btnRepeat.setContentDescription(repeatMode == 1 ? "列表循环" : "顺序播放");
        }
        btnShuffle.setColorFilter(shuffleOn ? activeC : idleC, Mode.SRC_IN);
        btnShuffle.setContentDescription(shuffleOn ? "随机播放已开启" : "随机播放已关闭");
    }

    public void cycleRepeat() {
        repeatMode = (repeatMode + 1) % 3;
        updateTransportButtons();
        String msg = "顺序播放";
        if (repeatMode == 1) { msg = "列表循环"; }
        else if (repeatMode == 2) { msg = "单曲循环"; }
        Toast.makeText(this, msg, 0).show();
    }

    public void toggleShuffle() {
        shuffleOn = !shuffleOn;
        updateTransportButtons();
        Toast.makeText(this, shuffleOn ? "已开启随机播放" : "已关闭随机播放", 0).show();
    }

    public void recycleArtwork() {
        if (currentArtwork != null && !currentArtwork.isRecycled()) {
            try { currentArtwork.recycle(); } catch (Throwable e) { }
        }
        currentArtwork = null;
    }

    public void loadArtworkForCurrent() {
        if (currentTrack == null) { return; }
        if (currentTrack.key.equals(currentArtworkKey) && sheetArt != null) {
            sheetArt.setArtwork(currentTrack, currentArtwork);
            return;
        }
        recycleArtwork();
        currentArtworkKey = currentTrack.key;
        if (currentTrack.coverAsset != null) {
            currentArtwork = Ui.decodeAssetBitmap(this, currentTrack.coverAsset, 640);
        } else if (currentTrack.source.equals("local")) {
            MediaMetadataRetriever mmr = new MediaMetadataRetriever();
            Bitmap art = null;
            try {
                mmr.setDataSource(this, Uri.parse(currentTrack.path));
                byte[] pic = mmr.getEmbeddedPicture();
                if (pic != null) { art = Ui.decodeEmbedded(pic, 640); }
            } catch (Throwable e) {
                art = null;
            }
            try { mmr.release(); } catch (Throwable e2) { }
            if (art == null) { art = ArtCache.peek(currentTrack); }
            currentArtwork = art;
        }
        if (sheetArt != null) { sheetArt.setArtwork(currentTrack, currentArtwork); }
        updateAuroraPalette();
        updateMediaCenter();
    }

    public Bitmap getMediaArtwork() {
        if (currentArtwork != null && !currentArtwork.isRecycled()) { return currentArtwork; }
        if (currentTrack != null && currentTrack.coverAsset != null) {
            return Ui.coverSmall(this, currentTrack.coverAsset);
        }
        if (currentTrack != null) { return ArtCache.peek(currentTrack); }
        return null;
    }

    public void updateMediaCenter() {
        updateAuroraFlow();
        if (media == null) { return; }
        try {
            Bitmap art = getMediaArtwork();
            media.update(currentTrack, playing, preparing, prepared, positionMs, durationMs, art);
        } catch (Throwable e) { }
    }

    public void updateAuroraPalette() {
        try {
            int[] pal = null;
            if (currentArtwork != null && !currentArtwork.isRecycled()) {
                pal = Ui.extractPalette(currentArtwork);
            }
            if (pal == null && currentTrack != null && currentTrack.coverAsset != null) {
                Bitmap bm = Ui.coverSmall(this, currentTrack.coverAsset);
                pal = Ui.extractPalette(bm);
            }
            if (pal == null && currentTrack != null) {
                Bitmap bm2 = ArtCache.peek(currentTrack);
                if (bm2 != null) { pal = Ui.extractPalette(bm2); }
            }
            int a = Theme.primary;
            int b = Theme.tertiary;
            int c = Theme.secondaryContainer;
            if (pal != null) {
                a = pal[0]; b = pal[1]; c = pal[2];
            } else if (currentTrack != null) {
                a = currentTrack.colorA; b = currentTrack.colorB; c = currentTrack.colorC;
            }
            if (sheetPanel != null) { sheetPanel.setPalette(a, b, c); }
            if (mainBackdrop != null) { mainBackdrop.setPalette(a, b, c); }
        } catch (Throwable e) { }
    }

    public void updateAuroraFlow() {
        if (sheetPanel == null) { return; }
        try {
            if (sheetOpen && (playing || preparing)) { sheetPanel.startFlow(); }
            else { sheetPanel.stopFlow(); }
        } catch (Throwable e) { }
    }

    public void mediaToggle() { try { togglePlay(); } catch (Throwable e) { } }
    public void mediaPlay() {
        try {
            if (currentTrack != null && !playing) {
                if (preparing) { pendingAutoPlay = true; }
                else if (mp != null && prepared) { resumePlayback(); }
                else { startTrack(currentTrack, true); }
            }
        } catch (Throwable e) { }
    }
    public void mediaPause() { try { if (playing) { pausePlayback(); } } catch (Throwable e) { } }
    public void mediaNext() { try { nextTrack(); } catch (Throwable e) { } }
    public void mediaPrev() { try { previousTrack(); } catch (Throwable e) { } }
    public void mediaStop() { try { if (playing) { pausePlayback(); } } catch (Throwable e) { } }
    public void mediaSeek(long posMs) {
        try {
            if (currentTrack == null) { return; }
            if (posMs < 0L) { posMs = 0L; }
            if (durationMs > 0 && posMs > (long) durationMs) { posMs = (long) durationMs; }
            positionMs = (int) posMs;
            if (mp != null && prepared) {
                try { mp.seekTo((int) posMs); } catch (Throwable e) { }
            }
            updateProgressUi();
            updateMediaCenter();
        } catch (Throwable e) { }
    }

    public void resetMiniCardTransform() {
        if (miniCard == null) { return; }
        try {
            miniCard.animate().cancel();
            miniCard.setAlpha(1.0f);
            miniCard.setScaleX(1.0f);
            miniCard.setScaleY(1.0f);
            miniCard.setTranslationY(0.0f);
        } catch (Throwable e) { }
    }

    public void showMiniWithBounce() {
        if (miniCard == null) { return; }
        try {
            miniCard.animate().cancel();
            miniCard.setAlpha(0.0f);
            miniCard.setScaleX(0.86f);
            miniCard.setScaleY(0.86f);
            miniCard.setTranslationY(Ui.dp(this, 24.0f));
            miniCard.setVisibility(View.VISIBLE);
            miniCard.animate().alpha(1.0f).scaleX(1.0f).scaleY(1.0f).translationY(0.0f)
                    .setDuration(560L).setInterpolator(new OvershootInterpolator(1.8f)).start();
        } catch (Throwable e) {
            miniCard.setVisibility(View.VISIBLE);
        }
    }

    public void openSheet() {
        if (currentTrack == null) { return; }
        if (sheetOpen) { return; }
        SwipeRow.closeOpenRow();
        sheetOpen = true;
        sheetRevealMini = false;
        if (page != null) { page.resetPull(); page.pullEnabled = false; }
        resetMiniCardTransform();
        if (miniCard != null) { miniCard.setVisibility(View.GONE); }
        sheetPanel.animate().cancel();
        sheetScrim.animate().cancel();
        syncSheetForTrack();
        sheetRoot.setVisibility(View.VISIBLE);
        int screenH = getResources().getDisplayMetrics().heightPixels;
        // 起始状态：整页从底部外滑入，并略微缩小、淡入；使用 iOS 风格弹簧曲线，
        // 到站后再做一次轻微下沉回弹（收尾回弹），全程不会越过静止位置露出底部缝隙。
        sheetPanel.setTranslationY((float) screenH);
        sheetPanel.setScaleX(0.92f);
        sheetPanel.setScaleY(0.92f);
        sheetPanel.setAlpha(0.78f);
        sheetScrim.setAlpha(0.0f);
        sheetPanel.animate().translationY(0.0f).scaleX(1.0f).scaleY(1.0f).alpha(1.0f)
                .setDuration(720L)
                .setInterpolator(new IosSpringInterpolator(0.72f, 0.018f))
                .start();
        sheetScrim.animate().alpha(0.42f).setDuration(400L)
                .setInterpolator(new DecelerateInterpolator(1.8f)).start();
        updateAuroraFlow();
    }

    public void closeSheet() {
        if (!sheetOpen) { return; }
        sheetOpen = false;
        sheetRevealMini = false;
        int dist = sheetPanel.getHeight();
        if (dist <= 0) { dist = getResources().getDisplayMetrics().heightPixels; }
        sheetPanel.animate().cancel();
        sheetScrim.animate().cancel();
        // 关闭：更舒缓的 iOS 风格曲线（轻微缩小 + 渐隐下滑），收尾由小窗弹性浮现完成回弹。
        sheetPanel.animate().translationY((float) dist).scaleX(0.97f).scaleY(0.97f).alpha(0.72f)
                .setDuration(520L)
                .setInterpolator(new PathInterpolator(0.42f, 0.0f, 0.28f, 1.0f))
                .withEndAction(new ActRunnable(this, 2)).start();
        sheetScrim.animate().alpha(0.0f).setDuration(340L)
                .setInterpolator(new DecelerateInterpolator(1.8f)).start();
        updateAuroraFlow();
    }

    public void closeSheetFromSwipe() {
        if (!sheetOpen) { return; }
        sheetOpen = false;
        sheetRevealMini = true;
        int dist = sheetPanel.getHeight();
        if (dist <= 0) { dist = getResources().getDisplayMetrics().heightPixels; }
        sheetPanel.animate().cancel();
        sheetScrim.animate().cancel();
        // The main page (including the mini player) is already laid out underneath; making it
        // visible now lets the descending sheet reveal it naturally instead of popping in at the end.
        resetMiniCardTransform();
        if (miniCard != null) { miniCard.setVisibility(View.VISIBLE); }
        if (page != null) { page.pullEnabled = true; }
        // Finish the drag with a pure translation slide (no scale/alpha transforms on the
        // full-screen custom-drawn sheet) so the dismissal stays smooth and jitter-free.
        sheetPanel.animate().translationY((float) dist)
                .setDuration(260L)
                .setInterpolator(new DecelerateInterpolator(1.8f))
                .withEndAction(new ActRunnable(this, 2)).start();
        sheetScrim.animate().alpha(0.0f).setDuration(190L).start();
        updateAuroraFlow();
    }

    public void syncSheetForTrack() {
        if (currentTrack == null || sheetPanel == null) { return; }
        sheetTitle.setText(currentTrack.title);
        sheetArtist.setText(currentTrack.subtitle());
        updateFavIcon();
        loadArtworkForCurrent();
        updateAuroraPalette();
        updateTransportButtons();
        updatePlayIcons();
        durationMs = durationMs > 0 ? durationMs : (int) currentTrack.durationMs;
        int dur = durationMs > 0 ? durationMs : 1;
        float f = (float) positionMs / (float) dur;
        if (f < 0.0f) { f = 0.0f; }
        if (f > 1.0f) { f = 1.0f; }
        seekBar.setFraction(f);
        timeElapsed.setText(Ui.formatTime(positionMs));
        timeTotal.setText(Ui.formatTime(durationMs));
        styleTabs();
        applyTabVisibility();
        if (sheetTab == 0) { ensureLyricsCurrent(false); }
        else if (sheetTab == 1) { updateIntroUi(); ensureIntroCurrent(false); }
        else { updateArtistUi(); ensureArtistCurrent(false); }
    }

    // ---------------- tabs / lyrics ----------------
    public void styleTabs() {
        styleTabOne(tabLyrics, sheetTab == 0);
        styleTabOne(tabIntro, sheetTab == 1);
        styleTabOne(tabArtist, sheetTab == 2);
    }

    public void styleTabOne(TextView tv, boolean selected) {
        if (tv == null) { return; }
        boolean dk = Theme.dark;
        tv.setTextColor(selected ? sheetOnAccent() : (dk ? 0xE6FFFFFF : Theme.onSurfaceVariant));
        tv.setTypeface(selected ? Theme.fontBold : Theme.fontMedium);
        // Same superellipse radius as the segmented container so the selected block
        // sits flush against the container border corners (no circular-vs-squircle gap).
        float r = (float) Ui.dp(this, 23.0f);
        if (selected) {
            tv.setBackground(Ui.squircleRipple(dk ? 0x33FFFFFF : Theme.rippleStrong, sheetAccent(), 0, 0.0f, r));
        } else {
            tv.setBackground(Ui.squircleRipple(dk ? 0x33FFFFFF : Theme.ripple, 0, 0, 0.0f, r));
        }
    }

    public void applyTabVisibility() {
        if (sheetTab == 1) {
            lyricsView.setVisibility(View.GONE);
            lyricsMsgBox.setVisibility(View.GONE);
            introScroll.setVisibility(View.VISIBLE);
            artistScroll.setVisibility(View.GONE);
        } else if (sheetTab == 2) {
            lyricsView.setVisibility(View.GONE);
            lyricsMsgBox.setVisibility(View.GONE);
            introScroll.setVisibility(View.GONE);
            artistScroll.setVisibility(View.VISIBLE);
        } else {
            introScroll.setVisibility(View.GONE);
            artistScroll.setVisibility(View.GONE);
        }
    }

    public void selectTab(int tab) {
        sheetTab = tab;
        styleTabs();
        applyTabVisibility();
        if (tab == 0) { ensureLyricsCurrent(false); }
        else if (tab == 1) { updateIntroUi(); ensureIntroCurrent(false); }
        else { updateArtistUi(); ensureArtistCurrent(false); }
    }

    public void ensureLyricsCurrent(boolean force) {
        Track t = currentTrack;
        if (t == null) { return; }
        if (!force) {
            if (t.lyricsState == 2 && t.lyrics != null && t.lyrics.trim().length() > 0) { applyLyricsToUi(t); return; }
            if (t.lyricsState == 1) { showLyricsLoading(); return; }
            if (t.lyricsState == 3) { showLyricsError(t); return; }
            String local = Id3Lyrics.loadForTrack(this, t);
            if (local != null && local.trim().length() > 0) {
                t.lyrics = local;
                t.lyricsSource = t.builtin ? "内置歌词" : "本地歌词";
                t.lyricsState = 2;
                t.lyricsError = "";
                applyLyricsToUi(t);
                return;
            }
            startScrape(1, t, false);
            showLyricsLoading();
        } else {
            startScrape(1, t, true);
            showLyricsLoading();
        }
    }

    public void applyLyricsToUi(Track t) {
        if (t != currentTrack) { return; }
        if (t.lyrics == null || t.lyrics.trim().length() == 0) {
            t.lyricsError = "当前歌曲没有可用歌词";
            showLyricsError(t);
            return;
        }
        currentLyrics = new Lyrics();
        currentLyrics.parse(t.lyrics);
        if (currentLyrics.isEmpty()) {
            t.lyricsError = "歌词内容为空或格式无法识别";
            showLyricsError(t);
            return;
        }
        if (sheetTab == 0) {
            lyricsView.setVisibility(View.VISIBLE);
            lyricsMsgBox.setVisibility(View.GONE);
        }
        lyricsView.setLyrics(currentLyrics);
        lyricsView.setPosition(positionMs);
    }

    public void showLyricsLoading() {
        lyricsView.setVisibility(View.GONE);
        lyricsMsgBox.setVisibility(View.VISIBLE);
        lyricsMsgTitle.setText("正在搜索歌词…");
        String sub = "正在从网易云音乐匹配歌曲与歌词";
        if (currentTrack != null) { sub = "正在从网易云音乐匹配《" + currentTrack.title + "》"; }
        lyricsMsgSub.setText(sub);
        lyricsRetry.setVisibility(View.GONE);
    }

    public void showLyricsError(Track t) {
        if (t != currentTrack) { return; }
        lyricsView.setVisibility(View.GONE);
        lyricsMsgBox.setVisibility(View.VISIBLE);
        lyricsMsgTitle.setText("暂时没有找到歌词");
        String msg = t.lyricsError;
        if (msg == null || msg.trim().length() == 0) { msg = "可以点击下方按钮重新搜索，或检查网络连接。"; }
        else { msg = msg + "\n点击下方按钮可重新搜索。"; }
        lyricsMsgSub.setText(msg);
        lyricsRetry.setVisibility(View.VISIBLE);
    }

    public void startScrape(int type, Track t, boolean force) {
        startScrapeQuery(type, t, force, "");
    }

    public void startScrapeQuery(int type, Track t, boolean force, String query) {
        if (t == null) { return; }
        String q = query;
        if (q == null) { q = ""; }
        if (type == 1) {
            if (!force && t.lyricsState == 1) { return; }
            t.lyricsState = 1;
            t.lyricsError = "";
            if (sheetOpen && t == currentTrack && sheetTab == 0) { showLyricsLoading(); }
        } else if (type == 2) {
            if (!force && t.introState == 1) { return; }
            t.introState = 1;
            t.introError = "";
            if (sheetOpen && t == currentTrack && sheetTab == 1) { updateIntroUi(); }
        } else {
            if (!force && t.artistState == 1) { return; }
            t.artistState = 1;
            t.artistError = "";
            if (sheetOpen && t == currentTrack && sheetTab == 2) { updateArtistUi(); }
        }
        try {
            Thread th = new Thread(new BgTask(this, type, t, q));
            th.start();
        } catch (Throwable e) {
            onScrapeDone(type, t, Scraper.failure("无法启动刮削任务"));
        }
    }

    public void onScrapeDone(int type, Track t, ScrapeResult res) {
        if (isFinishing() || isDestroyed()) { return; }
        if (t == null || res == null) { return; }
        if (type == 1) {
            if (res.ok && res.lyrics != null && res.lyrics.trim().length() > 0) {
                t.onlineLyrics = res.lyrics;
                t.lyrics = res.lyrics;
                t.lyricsSource = res.source;
                t.lyricsState = 2;
                t.lyricsError = "";
                prefs.edit().putString("ol_" + t.key, res.lyrics).putString("ols_" + t.key, res.source).apply();
                if (sheetOpen && t == currentTrack && sheetTab == 0) { applyLyricsToUi(t); }
            } else {
                boolean hasOld = t.lyrics != null && t.lyrics.trim().length() > 0;
                t.lyricsError = res.error;
                if (hasOld) {
                    t.lyricsState = 2;
                    Toast.makeText(this, "在线歌词更新失败：" + res.error, 0).show();
                    if (sheetOpen && t == currentTrack && sheetTab == 0) { applyLyricsToUi(t); }
                } else {
                    t.lyricsState = 3;
                    if (sheetOpen && t == currentTrack && sheetTab == 0) { showLyricsError(t); }
                }
            }
        } else if (type == 2) {
            if (res.ok && res.intro != null && res.intro.trim().length() > 0) {
                t.onlineIntro = res.intro;
                t.onlineIntroSource = res.source;
                t.introBody = res.intro;
                t.introSource = res.source;
                t.introOnline = true;
                t.introState = 2;
                t.introError = "";
                prefs.edit().putString("oi_" + t.key, res.intro).putString("ois_" + t.key, res.source).apply();
            } else {
                t.introState = 3;
                t.introError = res.error;
            }
            if (sheetOpen && t == currentTrack && sheetTab == 1) { updateIntroUi(); }
        } else {
            if (res.ok && res.artist != null && res.artist.trim().length() > 0) {
                t.onlineArtist = res.artist;
                t.onlineArtistSource = res.source;
                t.onlineArtistName = res.artistName;
                t.artistBody = res.artist;
                t.artistSource = res.source;
                t.artistOnline = true;
                t.artistState = 2;
                t.artistError = "";
                prefs.edit().putString("oa_" + t.key, res.artist).putString("oas_" + t.key, res.source).putString("oan_" + t.key, res.artistName).apply();
            } else {
                t.artistState = 3;
                t.artistError = res.error;
            }
            if (sheetOpen && t == currentTrack && sheetTab == 2) { updateArtistUi(); }
        }
    }

    public void ensureIntroCurrent(boolean force) {
        Track t = currentTrack;
        if (t == null) { return; }
        if (!force) {
            if (t.introState == 1 || t.introState == 2 || t.introState == 3) { updateIntroUi(); return; }
            boolean hasLocal = t.introBody != null && t.introBody.trim().length() > 0;
            if (hasLocal) { updateIntroUi(); return; }
            startScrape(2, t, false);
            updateIntroUi();
        } else {
            startScrape(2, t, true);
            updateIntroUi();
        }
    }

    public void ensureArtistCurrent(boolean force) {
        Track t = currentTrack;
        if (t == null) { return; }
        if (!force) {
            if (t.artistState == 1 || t.artistState == 2 || t.artistState == 3) { updateArtistUi(); return; }
            boolean hasLocal = t.artistBody != null && t.artistBody.trim().length() > 0;
            if (hasLocal) { updateArtistUi(); return; }
            startScrape(3, t, false);
            updateArtistUi();
        } else {
            startScrape(3, t, true);
            updateArtistUi();
        }
    }

    public void clearBox(LinearLayout box) {
        box.removeAllViews();
        box.setPadding(0, Ui.dp(this, 4.0f), 0, Ui.dp(this, 24.0f));
    }

    public void addInfoBadge(LinearLayout box, String text, boolean online) {
        int bg;
        int fg;
        if (Theme.dark) {
            bg = online ? 0x336A4CFF : 0x26FFFFFF;
            fg = online ? 0xFFE5DEFF : 0xCCFFFFFF;
        } else {
            bg = online ? Theme.badgeBg : Theme.surfaceContainerHigh;
            fg = online ? Theme.badgeText : Theme.onSurfaceVariant;
        }
        TextView b = Ui.badge(this, text, bg, fg);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, Ui.dp(this, 2.0f), 0, 0);
        b.setLayoutParams(lp);
        box.addView(b);
    }

    public void addInfoTitle(LinearLayout box, String text) {
        TextView tv = Ui.text(this, text, 21.0f, Theme.dark ? 0xFFFFFFFF : Theme.onSurface, Theme.fontBold);
        tv.setLineSpacing(0.0f, 1.18f);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, Ui.dp(this, 12.0f), 0, 0);
        tv.setLayoutParams(lp);
        box.addView(tv);
    }

    public void addInfoBody(LinearLayout box, String text) {
        TextView tv = Ui.text(this, text, 15.0f, Theme.dark ? 0xFFF2EEF8 : Theme.onSurface, Theme.fontRegular);
        tv.setLineSpacing(Ui.dp(this, 4.0f), 1.22f);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, Ui.dp(this, 12.0f), 0, 0);
        tv.setLayoutParams(lp);
        box.addView(tv);
    }

    public void addInfoLine(LinearLayout box, String text, float sizeSp, int color, Typeface tf, int topDp) {
        TextView tv = Ui.text(this, text, sizeSp, color, tf);
        tv.setLineSpacing(Ui.dp(this, 2.0f), 1.18f);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, Ui.dp(this, (float) topDp), 0, 0);
        tv.setLayoutParams(lp);
        box.addView(tv);
    }

    public TextView addInfoButton(LinearLayout box, String label, boolean disabled) {
        TextView btn;
        if (Theme.dark) {
            btn = Ui.pillButton(this, label, sheetAccent(), sheetOnAccent());
        } else {
            btn = Ui.pillButton(this, label, Theme.primaryContainer, Theme.onPrimaryContainer);
        }
        LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, Ui.dp(this, 44.0f));
        blp.setMargins(0, Ui.dp(this, 16.0f), 0, 0);
        btn.setLayoutParams(blp);
        btn.setOnClickListener(this);
        if (disabled) { btn.setEnabled(false); btn.setAlpha(0.6f); }
        addPress(btn, 0.94f);
        box.addView(btn);
        return btn;
    }

    public void updateIntroUi() {
        if (introBox == null) { return; }
        clearBox(introBox);
        introAction = null;
        Track t = currentTrack;
        if (t == null) { return; }
        boolean online = t.introOnline;
        boolean loading = t.introState == 1;
        boolean failed = t.introState == 3;
        boolean hasBody = t.introBody != null && t.introBody.trim().length() > 0;
        addInfoBadge(introBox, online ? "网络刮削 · 网易云音乐" : "本地资料", online);
        if (loading) { addInfoLine(introBox, "正在联网刮削歌曲简介…", 13.5f, sheetAccentText(), Theme.fontMedium, 12); }
        if (failed) {
            String err = "刮削失败：" + t.introError;
            if (hasBody) { err = err + "（已保留本地资料）"; }
            addInfoLine(introBox, err, 13.5f, sheetError(), Theme.fontRegular, 10);
        }
        if (hasBody) {
            addInfoBody(introBox, t.introBody);
        } else if (!loading) {
            addInfoTitle(introBox, "暂无歌曲简介");
            addInfoLine(introBox, "点击下方按钮，联网刮削网易云音乐中的歌曲与专辑资料。", 14.0f, sheetMuted(), Theme.fontRegular, 8);
        }
        if (hasBody && t.introSource != null && t.introSource.length() > 0) {
            addInfoLine(introBox, "资料来源：" + t.introSource, 12.0f, sheetSource(), Theme.fontRegular, 12);
        }
        String label = "联网刮削";
        if (loading) { label = "刮削中…"; }
        else if (online) { label = "重新刮削"; }
        else if (failed) { label = "重试刮削"; }
        introAction = addInfoButton(introBox, label, loading);
        if (!loading && (failed || !online)) {
            addCustomScrape(introBox, t, true);
        }
    }

    public void updateArtistUi() {
        if (artistBox == null) { return; }
        clearBox(artistBox);
        artistAction = null;
        Track t = currentTrack;
        if (t == null) { return; }
        boolean online = t.artistOnline;
        boolean loading = t.artistState == 1;
        boolean failed = t.artistState == 3;
        boolean hasBody = t.artistBody != null && t.artistBody.trim().length() > 0;
        addInfoBadge(artistBox, online ? "网络刮削 · 网易云音乐" : "本地资料", online);
        if (loading) { addInfoLine(artistBox, "正在联网刮削歌手资料…", 13.5f, sheetAccentText(), Theme.fontMedium, 12); }
        if (failed) {
            String err = "刮削失败：" + t.artistError;
            if (hasBody) { err = err + "（已保留本地资料）"; }
            addInfoLine(artistBox, err, 13.5f, sheetError(), Theme.fontRegular, 10);
        }
        if (hasBody) {
            addInfoBody(artistBox, t.artistBody);
        } else if (!loading) {
            addInfoTitle(artistBox, "暂无歌手资料");
            addInfoLine(artistBox, "点击下方按钮，联网刮削网易云音乐中的歌手简介与代表作品。", 14.0f, sheetMuted(), Theme.fontRegular, 8);
        }
        if (hasBody && t.artistSource != null && t.artistSource.length() > 0) {
            addInfoLine(artistBox, "资料来源：" + t.artistSource, 12.0f, sheetSource(), Theme.fontRegular, 12);
        }
        String label = "联网刮削";
        if (loading) { label = "刮削中…"; }
        else if (online) { label = "重新刮削"; }
        else if (failed) { label = "重试刮削"; }
        artistAction = addInfoButton(artistBox, label, loading);
        if (!loading && (failed || !online)) {
            addCustomScrape(artistBox, t, false);
        }
    }

    public void addCustomScrape(LinearLayout box, Track t, boolean intro) {
        if (intro) {
            introQueryInput = null;
            introQueryBtn = null;
        } else {
            artistQueryInput = null;
            artistQueryBtn = null;
        }
        addInfoLine(box, "未找到想要的内容？可输入搜索词手动刮削：", 12.5f, sheetSource(), Theme.fontRegular, 16);
        EditText et = new EditText(this);
        et.setHint(intro ? "例如：歌名 歌手 / 专辑名" : "例如：歌手名 / 歌手 + 代表作");
        et.setSingleLine(true);
        et.setTextSize(14.0f);
        et.setGravity(Gravity.CENTER_VERTICAL);
        if (Theme.dark) {
            et.setTextColor(0xFFFFFFFF);
            et.setHintTextColor(0x99FFFFFF);
            et.setPadding(Ui.dp(this, 14.0f), 0, Ui.dp(this, 14.0f), 0);
            et.setBackground(Ui.squircleRipple(0x33FFFFFF, 0x26FFFFFF, 0x4DFFFFFF, Ui.dp(this, 1.0f), Ui.dp(this, 16.0f)));
        } else {
            et.setTextColor(Theme.onSurface);
            et.setHintTextColor(Theme.onSurfaceVariant);
            et.setPadding(Ui.dp(this, 14.0f), 0, Ui.dp(this, 14.0f), 0);
            et.setBackground(Ui.squircleRipple(Theme.ripple, Theme.surfaceLowest, Theme.cardStroke, Ui.dp(this, 1.0f), Ui.dp(this, 16.0f)));
        }
        LinearLayout.LayoutParams elp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, Ui.dp(this, 46.0f));
        elp.setMargins(0, Ui.dp(this, 8.0f), 0, 0);
        et.setLayoutParams(elp);
        String saved = intro ? t.introQuery : t.artistQuery;
        if (saved != null && saved.length() > 0) { et.setText(saved); }
        box.addView(et);
        TextView btn = Ui.pillButton(this, "按搜索词刮削", sheetAccent(), sheetOnAccent());
        LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, Ui.dp(this, 42.0f));
        blp.setMargins(0, Ui.dp(this, 10.0f), 0, 0);
        btn.setLayoutParams(blp);
        btn.setOnClickListener(this);
        btn.setContentDescription(intro ? "按自定义搜索词刮削歌曲简介" : "按自定义搜索词刮削歌手资料");
        addPress(btn, 0.94f);
        box.addView(btn);
        if (intro) {
            introQueryInput = et;
            introQueryBtn = btn;
        } else {
            artistQueryInput = et;
            artistQueryBtn = btn;
        }
    }

    public void hideKeyboard(View v) {
        try {
            InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
            if (imm != null && v != null) { imm.hideSoftInputFromWindow(v.getWindowToken(), 0); }
        } catch (Throwable e) { }
    }

    public void applyCustomIntroQuery() {
        Track t = currentTrack;
        if (t == null || introQueryInput == null) { return; }
        String q = introQueryInput.getText().toString().trim();
        if (q.length() == 0) {
            Toast.makeText(this, "请先输入搜索词", 0).show();
            return;
        }
        t.introQuery = q;
        hideKeyboard(introQueryInput);
        startScrapeQuery(2, t, true, q);
        updateIntroUi();
    }

    public void applyCustomArtistQuery() {
        Track t = currentTrack;
        if (t == null || artistQueryInput == null) { return; }
        String q = artistQueryInput.getText().toString().trim();
        if (q.length() == 0) {
            Toast.makeText(this, "请先输入搜索词", 0).show();
            return;
        }
        t.artistQuery = q;
        hideKeyboard(artistQueryInput);
        startScrapeQuery(3, t, true, q);
        updateArtistUi();
    }

    public void forceScrapeLyrics() {
        Track t = currentTrack;
        if (t == null) { return; }
        startScrape(1, t, true);
        showLyricsLoading();
    }

    public void forceScrapeIntro() {
        Track t = currentTrack;
        if (t == null) { return; }
        String q = t.introQuery;
        if (q == null) { q = ""; }
        startScrapeQuery(2, t, true, q);
        updateIntroUi();
    }

    public void forceScrapeArtist() {
        Track t = currentTrack;
        if (t == null) { return; }
        String q = t.artistQuery;
        if (q == null) { q = ""; }
        startScrapeQuery(3, t, true, q);
        updateArtistUi();
    }

    public void showCodecInfo() {
        String fmt = "AAC";
        if (currentTrack != null) { fmt = currentTrack.codecLabel(); }
        String msg = "当前曲目：" + fmt + "（由系统 MediaPlayer / MediaCodec 解码）\n\n"
            + "本机解码\n支持 AAC-LC、HE-AAC（.aac / .m4a），并兼容系统可解码的 MP3、FLAC、OGG / Opus、WAV 等格式。\n\n"
            + "蓝牙输出\nSBC、AAC、LHDC 为蓝牙 A2DP 传输编解码器，由 Android 系统蓝牙协议栈与耳机协商并解码；连接支持 LHDC 的耳机时，系统会自动使用 LHDC。\n\n"
            + "轻律不内置原生解码库、不申请系统特权，直接复用系统解码通路，以保持极低的内存占用与安装包体积。";
        AlertDialog.Builder b = new Builder(this, Theme.dark ? 0x010302d1 : 0x010302d2);
        b.setTitle("解码与输出");
        b.setMessage(msg);
        b.setPositiveButton("知道了", (DialogInterface.OnClickListener) null);
        b.show();
    }

    // ---------------- playback engine ----------------
    public AudioAttributes buildAudioAttributes() {
        AudioAttributes attrs = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build();
        return attrs;
    }

    public void requestAudioFocus() {
        try {
            if (audioManager == null) { audioManager = (AudioManager) getSystemService(Context.AUDIO_SERVICE); }
            if (audioManager == null) { return; }
            if (focusRequest == null) {
                AudioFocusRequest.Builder b = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN);
                b.setAudioAttributes(buildAudioAttributes());
                b.setOnAudioFocusChangeListener(this);
                focusRequest = b.build();
            }
            audioManager.requestAudioFocus(focusRequest);
            hasFocus = true;
        } catch (Throwable e) { }
    }

    public void abandonAudioFocus() {
        try {
            if (audioManager != null && focusRequest != null) {
                audioManager.abandonAudioFocusRequest(focusRequest);
            }
        } catch (Throwable e) { }
        hasFocus = false;
    }

    public void acquireWakeLock() {
        try {
            if (wakeLock == null) {
                PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
                if (pm != null) {
                    wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "QingLv:playback");
                    wakeLock.setReferenceCounted(false);
                }
            }
            if (wakeLock != null) { wakeLock.acquire(); }
        } catch (Throwable e) { }
    }

    public void releaseWakeLock() {
        try { if (wakeLock != null && wakeLock.isHeld()) { wakeLock.release(); } } catch (Throwable e) { }
    }

    public void onAudioFocusChange(int focusChange) {
        if (focusChange == AudioManager.AUDIOFOCUS_LOSS || focusChange == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) {
            if (playing) {
                interruptedByFocus = true;
                pausePlayback();
            } else if (preparing) {
                interruptedByFocus = true;
                pendingAutoPlay = false;
            }
        } else if (focusChange == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK) {
            if (mp != null) {
                try { mp.setVolume(0.25f, 0.25f); } catch (Throwable e) { }
            }
        } else if (focusChange == AudioManager.AUDIOFOCUS_GAIN) {
            if (mp != null) {
                try { mp.setVolume(1.0f, 1.0f); } catch (Throwable e) { }
            }
        }
    }

    public void releasePlayer() {
        releaseWakeLock();
        if (mp != null) {
            try { if (playing) { mp.stop(); } } catch (Throwable e) { }
            try { mp.release(); } catch (Throwable e2) { }
        }
        mp = null;
        prepared = false;
        preparing = false;
        playing = false;
    }

    public int indexOfTrack(Track t) {
        if (t == null) { return 0; }
        for (int i = 0; i < allTracks.size(); i++) {
            Track x = (Track) allTracks.get(i);
            if (x.key.equals(t.key)) { return i; }
        }
        return 0;
    }

    public Track pickNext(int dir) {
        int n = allTracks.size();
        if (n == 0) { return null; }
        int cur = indexOfTrack(currentTrack);
        if (shuffleOn && n > 1) {
            int r = cur;
            int guard = 0;
            while (r == cur && guard < 30) {
                r = (int) (Math.random() * n);
                if (r >= n) { r = n - 1; }
                guard = guard + 1;
            }
            if (r == cur) { r = (cur + 1) % n; }
            return (Track) allTracks.get(r);
        }
        if (currentTrack == null) { return (Track) allTracks.get(0); }
        int idx = cur;
        if (dir > 0) {
            idx = idx + 1;
            if (idx >= n) {
                if (repeatMode == 1) { idx = 0; }
                else { return null; }
            }
        } else {
            idx = idx - 1;
            if (idx < 0) {
                if (repeatMode == 1) { idx = n - 1; }
                else { idx = 0; }
            }
        }
        return (Track) allTracks.get(idx);
    }

    public void selectTrack(Track t, boolean autoplay) {
        if (t == null) { return; }
        SwipeRow.closeOpenRow();
        if (currentTrack == null || !currentTrack.key.equals(t.key)) {
            currentTrack = t;
            currentLyrics = null;
            lyricsView.setLyrics(null);
            positionMs = 0;
            pendingSeekMs = 0;
            durationMs = (int) t.durationMs;
            currentArtworkKey = "";
            if (!sheetOpen) { recycleArtwork(); }
            t.lastPlayed = System.currentTimeMillis();
            prefs.edit().putLong("lp_" + t.key, t.lastPlayed).apply();
            if (filterMode == 2) { refreshList(); }
            else { adapter.notifyDataSetChanged(); }
            updateMini();
            updateAuroraPalette();
            if (sheetOpen) { syncSheetForTrack(); }
        }
        startTrack(t, autoplay);
    }

    public void startTrack(Track t, boolean autoplay) {
        startTrackAt(t, 0, autoplay);
    }

    public void startTrackAt(Track t, int startMs, boolean autoplay) {
        if (t == null) { return; }
        interruptedByFocus = false;
        releasePlayer();
        durationMs = (int) t.durationMs;
        if (durationMs < 0) { durationMs = 0; }
        if (startMs < 0) { startMs = 0; }
        if (durationMs > 0 && startMs > durationMs) { startMs = durationMs; }
        positionMs = startMs;
        pendingSeekMs = startMs;
        pendingAutoPlay = autoplay;
        try {
            MediaPlayer p = new MediaPlayer();
            p.setAudioAttributes(buildAudioAttributes());
            p.setOnPreparedListener(this);
            p.setOnCompletionListener(this);
            p.setOnErrorListener(this);
            if (t.builtin) {
                AssetFileDescriptor afd = getAssets().openFd(t.path);
                p.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
                afd.close();
            } else if (t.source.equals("local")) {
                p.setDataSource(this, Uri.parse(t.path));
            } else {
                p.setDataSource(t.path);
            }
            mp = p;
            preparing = true;
            prepared = false;
            playing = false;
            p.prepareAsync();
        } catch (Throwable e) {
            releasePlayer();
            pendingAutoPlay = false;
            Toast.makeText(this, "无法播放：" + t.title, 0).show();
        }
        updatePlayIcons();
        updateMini();
        updateSheetSeekDisplay();
        adapter.notifyDataSetChanged();
        updateMediaCenter();
    }

    public void onPrepared(MediaPlayer player) {
        if (player != mp) { return; }
        preparing = false;
        prepared = true;
        try {
            int d = player.getDuration();
            if (d > 0) {
                durationMs = d;
                if (currentTrack != null) { currentTrack.durationMs = (long) d; }
            }
        } catch (Throwable e) { }
        if (pendingSeekMs > 0) {
            try { player.seekTo(pendingSeekMs); } catch (Throwable e) { }
            positionMs = pendingSeekMs;
            pendingSeekMs = 0;
        }
        if (pendingAutoPlay) {
            maybeRequestNotificationPermission();
            requestAudioFocus();
            try {
                player.start();
                playing = true;
                acquireWakeLock();
            } catch (Throwable e) {
                playing = false;
                Toast.makeText(this, "无法开始播放", 0).show();
            }
        }
        pendingAutoPlay = false;
        updatePlayIcons();
        updateMiniProgress();
        updateSheetSeekDisplay();
        adapter.notifyDataSetChanged();
        updateMediaCenter();
    }

    public void onCompletion(MediaPlayer player) {
        if (player != mp) { return; }
        playing = false;
        if (repeatMode == 2) {
            requestAudioFocus();
            try {
                player.seekTo(0);
                player.start();
                playing = true;
                positionMs = 0;
                acquireWakeLock();
            } catch (Throwable e) { playing = false; }
            updatePlayIcons();
            updateSheetSeekDisplay();
            adapter.notifyDataSetChanged();
            updateMediaCenter();
            return;
        }
        Track next = pickNext(1);
        if (next != null) {
            selectTrack(next, true);
            return;
        }
        positionMs = 0;
        try { player.seekTo(0); } catch (Throwable e) { }
        releaseWakeLock();
        updatePlayIcons();
        updateMiniProgress();
        updateSheetSeekDisplay();
        adapter.notifyDataSetChanged();
        updateMediaCenter();
    }

    public boolean onError(MediaPlayer player, int what, int extra) {
        if (player != mp) { return true; }
        releaseWakeLock();
        releasePlayer();
        pendingAutoPlay = false;
        if (media != null) { media.hide(); }
        Toast.makeText(this, "播放出错，请检查音频文件", 0).show();
        updatePlayIcons();
        updateSheetSeekDisplay();
        adapter.notifyDataSetChanged();
        return true;
    }

    public void togglePlay() {
        if (currentTrack == null) { return; }
        if (preparing) { pendingAutoPlay = true; return; }
        if (mp == null || !prepared) {
            startTrack(currentTrack, true);
            return;
        }
        if (playing) { pausePlayback(); }
        else { resumePlayback(); }
    }

    public void pausePlayback() {
        if (mp != null && prepared && playing) {
            try {
                int p = mp.getCurrentPosition();
                if (p >= 0) { positionMs = p; }
            } catch (Throwable e0) { }
            try { mp.pause(); } catch (Throwable e) { }
            playing = false;
            releaseWakeLock();
            abandonAudioFocus();
            updatePlayIcons();
            updateMiniProgress();
            updateSheetSeekDisplay();
            adapter.notifyDataSetChanged();
            updateMediaCenter();
        }
    }

    public void resumePlayback() {
        if (mp != null && prepared && !playing) {
            if (interruptedByFocus) {
                interruptedByFocus = false;
                int pos = positionMs;
                if (pos < 0) { pos = 0; }
                // 音频焦点被视频/其他音频抢占后，重建 MediaPlayer 并从暂停位置恢复，
                // 避免复用旧实例导致的播放速度异常（加速）。
                startTrackAt(currentTrack, pos, true);
                return;
            }
            maybeRequestNotificationPermission();
            requestAudioFocus();
            try {
                mp.start();
                playing = true;
                acquireWakeLock();
            } catch (Throwable e) {
                playing = false;
            }
            updatePlayIcons();
            updateSheetSeekDisplay();
            adapter.notifyDataSetChanged();
            updateMediaCenter();
        }
    }

    public void nextTrack() {
        Track next = pickNext(1);
        if (next != null) { selectTrack(next, true); }
    }

    public void previousTrack() {
        if (currentTrack == null) { return; }
        if (positionMs > 3000 && mp != null && prepared) {
            onSeekCommit(0.0f);
            return;
        }
        Track prev = pickNext(-1);
        if (prev != null) { selectTrack(prev, true); }
    }

    public void onTrackRowClick(Track t) {
        if (t == null) { return; }
        if (currentTrack != null && currentTrack.key.equals(t.key)) {
            if (mp == null || (!prepared && !preparing)) { startTrack(t, true); }
            else { togglePlay(); }
            return;
        }
        selectTrack(t, true);
    }

    public void updateSheetSeekDisplay() {
        if (seekBar == null) { return; }
        int dur = durationMs > 0 ? durationMs : 1;
        float f = (float) positionMs / (float) dur;
        if (f < 0.0f) { f = 0.0f; }
        if (f > 1.0f) { f = 1.0f; }
        seekBar.setFraction(f);
        timeElapsed.setText(Ui.formatTime(positionMs));
        timeTotal.setText(Ui.formatTime(durationMs));
    }

    public void onSeekPreview(float f) {
        if (durationMs <= 0) { return; }
        int ms = (int) (f * durationMs);
        if (timeElapsed != null) { timeElapsed.setText(Ui.formatTime(ms)); }
        if (sheetTab == 0 && currentLyrics != null) { lyricsView.setPosition(ms); }
    }

    public void onSeekCommit(float f) {
        if (durationMs <= 0) { return; }
        int ms = (int) (f * durationMs);
        positionMs = ms;
        if (mp != null && prepared) {
            try { mp.seekTo(ms); } catch (Throwable e) { }
        } else {
            pendingSeekMs = ms;
        }
        updateProgressUi();
        updateMediaCenter();
    }

    public void updateProgressUi() {
        updateMiniProgress();
        if (sheetOpen) {
            updateSheetSeekDisplay();
            if (sheetTab == 0 && currentLyrics != null) { lyricsView.setPosition(positionMs); }
        }
    }

    public void onTick() {
        if (currentTrack == null) { return; }
        if (mp != null && prepared) {
            int p = positionMs;
            try { p = mp.getCurrentPosition(); } catch (Throwable e) { p = positionMs; }
            if (p < 0) { p = 0; }
            if (durationMs > 0 && p > durationMs) { p = durationMs; }
            positionMs = p;
        }
        updateProgressUi();
    }

    public void handleRunnable(int what) {
        if (what == 1) {
            onTick();
            uiHandler.postDelayed(ticker, TICK_MS);
        } else if (what == 2) {
            if (!sheetOpen) {
                sheetRoot.setVisibility(View.GONE);
                sheetPanel.setTranslationY(0.0f);
                sheetPanel.setScaleX(1.0f);
                sheetPanel.setScaleY(1.0f);
                sheetPanel.setAlpha(1.0f);
                sheetScrim.setAlpha(0.0f);
                if (sheetRevealMini) {
                    sheetRevealMini = false;
                    resetMiniCardTransform();
                    if (miniCard != null) { miniCard.setVisibility(View.VISIBLE); }
                } else {
                    showMiniWithBounce();
                }
                if (page != null) { page.pullEnabled = true; }
                updateAuroraFlow();
            }
        }
    }

    public void onClick(View v) {
        if (v == refreshBtn) { onRefreshClick(); }
        else if (v == chipAll) { filterMode = 0; refreshList(); }
        else if (v == chipFav) { filterMode = 1; refreshList(); }
        else if (v == chipRecent) { filterMode = 2; refreshList(); }
        else if (v == miniCard) { openSheet(); }
        else if (v == miniPlay || v == playBig) { togglePlay(); }
        else if (v == miniNext || v == btnNext) { nextTrack(); }
        else if (v == btnPrev) { previousTrack(); }
        else if (v == sheetFav) { toggleFavorite(currentTrack); }
        else if (v == btnRepeat) { cycleRepeat(); }
        else if (v == btnShuffle) { toggleShuffle(); }
        else if (v == sheetClose || v == sheetScrim) { closeSheet(); }
        else if (v == tabLyrics) { selectTab(0); }
        else if (v == tabIntro) { selectTab(1); }
        else if (v == tabArtist) { selectTab(2); }
        else if (v == lyricsRetry) { forceScrapeLyrics(); }
        else if (v == introAction) { forceScrapeIntro(); }
        else if (v == artistAction) { forceScrapeArtist(); }
        else if (v == introQueryBtn) { applyCustomIntroQuery(); }
        else if (v == artistQueryBtn) { applyCustomArtistQuery(); }
    }

    public boolean isNightConfig(Configuration cfg) {
        boolean night = false;
        try {
            night = (cfg.uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        } catch (Throwable e) { night = false; }
        return night;
    }

    public void onResume() {
        super.onResume();
        if (Variant.DARK_ONLY) { return; }
        try {
            boolean night = isNightConfig(getResources().getConfiguration());
            if (night) {
                if (!Theme.dark) { applyThemeMode(true); }
            } else {
                if (Theme.dark) { applyThemeMode(false); }
            }
        } catch (Throwable e) { }
    }

    public void applyThemeMode(boolean night) {
        try {
            Theme.init(night);
            applyWindowStyle();
            rebuildUiForTheme();
        } catch (Throwable e) { }
    }

    public void onConfigurationChanged(Configuration conf) {
        super.onConfigurationChanged(conf);
        if (Variant.DARK_ONLY) {
            try { layoutForInsets(); } catch (Throwable e0) { }
            return;
        }
        boolean night = isNightConfig(conf);
        if (night) {
            if (!Theme.dark) { applyThemeMode(true); }
            else { try { layoutForInsets(); } catch (Throwable e2) { } }
        } else {
            if (Theme.dark) { applyThemeMode(false); }
            else { try { layoutForInsets(); } catch (Throwable e3) { } }
        }
    }

    public void rebuildUiForTheme() {
        if (isFinishing()) { return; }
        SwipeRow.closeOpenRow();
        boolean wasOpen = sheetOpen;
        String curKey = currentTrack != null ? currentTrack.key : "";
        if (uiHandler != null) {
            try { uiHandler.removeCallbacksAndMessages(null); } catch (Throwable e) { }
        }
        if (sheetPanel != null) {
            try { sheetPanel.animate().cancel(); } catch (Throwable e2) { }
            try { sheetPanel.stopFlow(); } catch (Throwable e3) { }
        }
        if (sheetScrim != null) { try { sheetScrim.animate().cancel(); } catch (Throwable e4) { } }
        if (miniCard != null) { try { miniCard.animate().cancel(); } catch (Throwable e5) { } }
        sheetOpen = false;
        buildUi();
        updateAuroraPalette();
        setContentView(root);
        layoutForInsets();
        root.setOnApplyWindowInsetsListener(new InsetsHandler(this));
        root.requestApplyInsets();
        Track found = findByKey(curKey);
        if (found != null) { currentTrack = found; }
        refreshList();
        updateMini();
        updateTransportButtons();
        updateFavIcon();
        updatePlayIcons();
        if (uiHandler != null && ticker != null) {
            uiHandler.removeCallbacks(ticker);
            uiHandler.postDelayed(ticker, TICK_MS);
        }
        if (wasOpen && currentTrack != null) {
            openSheet();
        } else {
            updateMediaCenter();
        }
    }

    public void onStart() {
        super.onStart();
        if (uiHandler != null && ticker != null) {
            uiHandler.removeCallbacks(ticker);
            uiHandler.postDelayed(ticker, TICK_MS);
        }
        updateAuroraFlow();
    }

    public void onStop() {
        super.onStop();
        SwipeRow.closeOpenRow();
        if (uiHandler != null && ticker != null) { uiHandler.removeCallbacks(ticker); }
        if (sheetPanel != null) { sheetPanel.stopFlow(); }
    }

    public void onDestroy() {
        SwipeRow.closeOpenRow();
        if (sheetPanel != null) { sheetPanel.stopFlow(); }
        if (uiHandler != null && ticker != null) { uiHandler.removeCallbacks(ticker); }
        releaseWakeLock();
        releasePlayer();
        abandonAudioFocus();
        if (media != null) { media.release(); }
        media = null;
        PlaybackService.host = null;
        recycleArtwork();
        super.onDestroy();
    }
}
