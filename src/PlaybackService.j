package com.qinglv.player;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.os.Build.VERSION;
import android.os.IBinder;

/**
 * Foreground media playback service: keeps the process alive during playback,
 * publishes the MediaStyle notification linked to our MediaSession, and
 * forwards notification buttons back to MainActivity.
 */
public class PlaybackService extends Service {
    public static final String CHANNEL_ID = "qinglv_playback";
    public static final int NOTIF_ID = 1001;
    public static final String ACTION_SHOW = "com.qinglv.player.PLAYBACK_SHOW";
    public static final String ACTION_STOP = "com.qinglv.player.PLAYBACK_STOP";
    public static final String ACTION_TOGGLE = "com.qinglv.player.PLAYBACK_TOGGLE";
    public static final String ACTION_PREV = "com.qinglv.player.PLAYBACK_PREV";
    public static final String ACTION_NEXT = "com.qinglv.player.PLAYBACK_NEXT";

    public static MainActivity host;
    public static Notification latestNotification;
    public static PlaybackService instance;
    public static boolean running;

    public NotificationManager nm;
    public boolean foregrounded;

    public void onCreate() {
        super.onCreate();
        instance = this;
        try { nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE); } catch (Throwable e) { }
        createChannel();
    }

    public void createChannel() {
        try {
            if (nm == null) { return; }
            NotificationChannel ch = new NotificationChannel(CHANNEL_ID, "音乐播放", NotificationManager.IMPORTANCE_LOW);
            ch.setDescription("正在播放的歌曲与播放控制");
            ch.setShowBadge(false);
            ch.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
            ch.enableVibration(false);
            nm.createNotificationChannel(ch);
        } catch (Throwable e) { }
    }

    public int onStartCommand(Intent intent, int flags, int startId) {
        String action = null;
        if (intent != null) { action = intent.getAction(); }
        if (ACTION_STOP.equals(action)) {
            doStop();
            return Service.START_NOT_STICKY;
        }
        if (ACTION_TOGGLE.equals(action) || ACTION_PREV.equals(action) || ACTION_NEXT.equals(action)) {
            MainActivity h = host;
            if (h != null) {
                if (ACTION_TOGGLE.equals(action)) { h.mediaToggle(); }
                else if (ACTION_PREV.equals(action)) { h.mediaPrev(); }
                else { h.mediaNext(); }
            }
            return Service.START_NOT_STICKY;
        }
        Notification n = latestNotification;
        if (n != null) {
            showOrUpdate(n, true);
        } else {
            doStop();
        }
        return Service.START_NOT_STICKY;
    }

    public void showOrUpdate(Notification n, boolean wantForeground) {
        if (n == null) { return; }
        try {
            if (wantForeground && !foregrounded) {
                if (VERSION.SDK_INT >= 29) {
                    startForeground(NOTIF_ID, n, 2); // FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK
                } else {
                    startForeground(NOTIF_ID, n);
                }
                foregrounded = true;
                running = true;
            } else if (foregrounded || wantForeground) {
                if (nm != null) { nm.notify(NOTIF_ID, n); }
                if (wantForeground) { running = true; }
            }
        } catch (Throwable e) {
            try { stopSelf(); } catch (Throwable e2) { }
        }
    }

    public void doStop() {
        try { if (foregrounded) { stopForeground(true); } } catch (Throwable e) { }
        foregrounded = false;
        running = false;
        try { if (nm != null) { nm.cancel(NOTIF_ID); } } catch (Throwable e2) { }
        stopSelf();
    }

    public void onDestroy() {
        instance = null;
        running = false;
        foregrounded = false;
        super.onDestroy();
    }

    public IBinder onBind(Intent intent) {
        return null;
    }

    public static void push(Context ctx, Notification n, boolean wantForeground) {
        latestNotification = n;
        if (running && instance != null) {
            instance.showOrUpdate(n, wantForeground);
            return;
        }
        if (!wantForeground) { return; }
        try {
            Intent i = new Intent();
            i.setClassName(Variant.PKG, "com.qinglv.player.PlaybackService");
            i.setAction(ACTION_SHOW);
            ctx.startForegroundService(i);
        } catch (Throwable e) { }
    }

    public static void stop(Context ctx) {
        latestNotification = null;
        try { if (running && instance != null) { instance.doStop(); } } catch (Throwable e) { }
        try {
            Intent i = new Intent();
            i.setClassName(Variant.PKG, "com.qinglv.player.PlaybackService");
            ctx.stopService(i);
        } catch (Throwable e2) { }
    }
}
