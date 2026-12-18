package com.qinglv.player;

import android.app.Notification;
import android.app.Notification.MediaStyle;
import android.app.PendingIntent;
import android.content.Intent;
import android.graphics.Bitmap;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.SystemClock;

/** Publishes MediaSession metadata/state and the media notification (lock screen / control center). */
public class MediaCenter {
    public static final int ICON_STAT = 0x7f020004;
    public static final int ICON_PLAY = 0x7f020005;
    public static final int ICON_PAUSE = 0x7f020006;
    public static final int ICON_NEXT = 0x7f020007;
    public static final int ICON_PREV = 0x7f020008;

    public MainActivity act;
    public MediaSession session;
    public MediaSessionCb cb;
    public PendingIntent contentPI;

    public MediaCenter(MainActivity a) {
        act = a;
        try {
            Intent open = new Intent();
            open.setClassName(Variant.PKG, "com.qinglv.player.MainActivity");
            open.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            contentPI = PendingIntent.getActivity(a, 90, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            session = new MediaSession(a, "QingLv");
            session.setFlags(MediaSession.FLAG_HANDLES_MEDIA_BUTTONS | MediaSession.FLAG_HANDLES_TRANSPORT_CONTROLS);
            cb = new MediaSessionCb(a);
            session.setCallback(cb);
            session.setSessionActivity(contentPI);
            session.setPlaybackToLocal(a.buildAudioAttributes());
        } catch (Throwable e) { }
    }

    public PendingIntent servicePI(String action, int req) {
        try {
            Intent i = new Intent();
            i.setClassName(Variant.PKG, "com.qinglv.player.PlaybackService");
            i.setAction(action);
            return PendingIntent.getService(act, req, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        } catch (Throwable e) {
            return null;
        }
    }

    public Notification buildNotification(Track t, boolean playing, boolean preparing, Bitmap art, String title, String artist) {
        Notification.Builder b = new Notification.Builder(act, PlaybackService.CHANNEL_ID);
        b.setSmallIcon(ICON_STAT);
        b.setContentTitle(title);
        b.setContentText(artist);
        if (art != null && !art.isRecycled()) { b.setLargeIcon(art); }
        if (contentPI != null) { b.setContentIntent(contentPI); }
        PendingIntent stopPI = servicePI(PlaybackService.ACTION_STOP, 94);
        if (stopPI != null) { b.setDeleteIntent(stopPI); }
        b.setVisibility(Notification.VISIBILITY_PUBLIC);
        b.setOngoing(playing);
        b.setOnlyAlertOnce(true);
        b.setShowWhen(false);
        b.setCategory(Notification.CATEGORY_TRANSPORT);
        try {
            MediaStyle style = new MediaStyle();
            if (session != null) { style.setMediaSession(session.getSessionToken()); }
            style.setShowActionsInCompactView(new int[] { 0, 1, 2 });
            b.setStyle(style);
        } catch (Throwable e) { }
        PendingIntent prevPI = servicePI(PlaybackService.ACTION_PREV, 91);
        PendingIntent togglePI = servicePI(PlaybackService.ACTION_TOGGLE, 92);
        PendingIntent nextPI = servicePI(PlaybackService.ACTION_NEXT, 93);
        if (prevPI != null) { b.addAction(ICON_PREV, "上一首", prevPI); }
        if (togglePI != null) { b.addAction(playing ? ICON_PAUSE : ICON_PLAY, playing ? "暂停" : "播放", togglePI); }
        if (nextPI != null) { b.addAction(ICON_NEXT, "下一首", nextPI); }
        return b.build();
    }

    public void update(Track t, boolean playing, boolean preparing, boolean prepared, int positionMs, int durationMs, Bitmap art) {
        try {
            if (session == null) { return; }
            if (t == null) {
                session.setActive(false);
                PlaybackService.stop(act);
                return;
            }
            boolean active = playing || preparing || prepared;
            if (!active) {
                session.setActive(false);
                try { PlaybackService.stop(act); } catch (Throwable e0) { }
                return;
            }
            String title = Ui.cleanText(t.title, "未知歌曲");
            String artist = Ui.cleanText(t.artist, "未知歌手");
            String album = Ui.cleanText(t.album, "");
            try {
                MediaMetadata.Builder mb = new MediaMetadata.Builder();
                mb.putString(MediaMetadata.METADATA_KEY_TITLE, title);
                mb.putString(MediaMetadata.METADATA_KEY_ARTIST, artist);
                if (album.length() > 0) { mb.putString(MediaMetadata.METADATA_KEY_ALBUM, album); }
                long dur = 0L;
                if (durationMs > 0) { dur = (long) durationMs; }
                else if (t.durationMs > 0L) { dur = t.durationMs; }
                mb.putLong(MediaMetadata.METADATA_KEY_DURATION, dur);
                if (art != null && !art.isRecycled()) {
                    mb.putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, art);
                    mb.putBitmap(MediaMetadata.METADATA_KEY_ART, art);
                }
                session.setMetadata(mb.build());
            } catch (Throwable e) { }
            try {
                long actions = PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE
                        | PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS
                        | PlaybackState.ACTION_SEEK_TO | PlaybackState.ACTION_STOP;
                int state = PlaybackState.STATE_PAUSED;
                if (preparing) { state = PlaybackState.STATE_BUFFERING; }
                else if (playing) { state = PlaybackState.STATE_PLAYING; }
                float speed = playing ? 1.0f : 0.0f;
                long pos = positionMs > 0 ? (long) positionMs : 0L;
                PlaybackState ps = new PlaybackState.Builder().setActions(actions)
                        .setState(state, pos, speed, SystemClock.elapsedRealtime()).build();
                session.setPlaybackState(ps);
                session.setActive(true);
            } catch (Throwable e) { }
            try {
                Notification n = buildNotification(t, playing, preparing, art, title, artist);
                boolean wantFg = playing || preparing;
                PlaybackService.push(act, n, wantFg);
            } catch (Throwable e) { }
        } catch (Throwable e) { }
    }

    public void hide() {
        try { if (session != null) { session.setActive(false); } } catch (Throwable e) { }
        PlaybackService.stop(act);
    }

    public void release() {
        try {
            if (session != null) {
                session.setActive(false);
                session.setCallback(null);
                session.release();
            }
        } catch (Throwable e) { }
        session = null;
        PlaybackService.stop(act);
    }
}
