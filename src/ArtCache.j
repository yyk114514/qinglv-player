package com.qinglv.player;

import android.content.Context;
import android.graphics.Bitmap;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.os.Build.VERSION;
import android.os.Handler;
import android.os.Looper;
import android.util.Size;
import java.util.ArrayList;
import java.util.Hashtable;
import java.util.Vector;
import java.util.concurrent.LinkedBlockingQueue;

/**
 * Lightweight in-memory cache + single background loader for local track cover art.
 * Used by list rows, the mini player and artwork fallbacks; built-in covers continue
 * to use Ui.coverSmall().
 */
public class ArtCache {
    public static final int MAX_ENTRIES = 24;
    public static final int TARGET = 160;
    public static Hashtable cache;
    public static Vector order;
    public static Hashtable pending;
    public static Hashtable failed;
    public static Hashtable waiters;
    public static LinkedBlockingQueue queue;
    public static Handler mainHandler;
    public static Thread worker;

    public static void ensureHandler() {
        if (mainHandler == null) {
            try { mainHandler = new Handler(Looper.getMainLooper()); } catch (Throwable e) { }
        }
    }

    public static void ensureInit() {
        try {
            if (cache == null) { cache = new Hashtable(); }
            if (order == null) { order = new Vector(); }
            if (pending == null) { pending = new Hashtable(); }
            if (failed == null) { failed = new Hashtable(); }
            if (waiters == null) { waiters = new Hashtable(); }
            if (queue == null) { queue = new LinkedBlockingQueue(); }
            ensureHandler();
        } catch (Throwable e) { }
    }

    public static void ensureWorker() {
        if (worker != null) { return; }
        try {
            ArtLoader loader = new ArtLoader();
            worker = new Thread(loader);
            worker.setDaemon(true);
            worker.start();
        } catch (Throwable e) { }
    }

    public static Bitmap peek(Track t) {
        if (t == null) { return null; }
        ensureInit();
        try {
            Object o = cache.get(t.key);
            if (o instanceof Bitmap) { return (Bitmap) o; }
        } catch (Throwable e) { }
        return null;
    }

    public static void clearFailed() {
        ensureInit();
        try { failed.clear(); } catch (Throwable e) { }
    }

    public static boolean isFailed(Track t) {
        if (t == null) { return true; }
        ensureInit();
        try { return failed.containsKey(t.key); } catch (Throwable e) { return false; }
    }

    public static boolean request(Context c, Track t, CoverView v) {
        if (c == null || t == null || v == null) { return false; }
        if (t.builtin || !"local".equals(t.source) || t.path == null) { return false; }
        ensureInit();
        try {
            if (cache.containsKey(t.key) || failed.containsKey(t.key)) { return false; }
            ArrayList ws = (ArrayList) waiters.get(t.key);
            if (ws == null) {
                ws = new ArrayList();
                waiters.put(t.key, ws);
            }
            if (!ws.contains(v)) { ws.add(v); }
            if (pending.containsKey(t.key)) { return false; }
            ensureHandler();
            ensureWorker();
            pending.put(t.key, Boolean.TRUE);
            queue.offer(new ArtJob(c.getApplicationContext(), t, v));
            return true;
        } catch (Throwable e) {
            return false;
        }
    }

    public static Bitmap load(Context ctx, Track t) {
        Bitmap bm = null;
        if (ctx == null || t == null || t.path == null) { return null; }
        MediaMetadataRetriever mmr = null;
        try {
            mmr = new MediaMetadataRetriever();
            mmr.setDataSource(ctx, Uri.parse(t.path));
            byte[] pic = mmr.getEmbeddedPicture();
            if (pic != null && pic.length > 0) { bm = Ui.decodeEmbedded(pic, TARGET); }
        } catch (Throwable e) {
            bm = null;
        }
        if (mmr != null) {
            try { mmr.release(); } catch (Throwable e2) { }
        }
        if (bm == null && VERSION.SDK_INT >= 29) {
            try {
                Bitmap thumb = ctx.getContentResolver().loadThumbnail(Uri.parse(t.path), new Size(TARGET, TARGET), null);
                if (thumb != null) { bm = thumb; }
            } catch (Throwable e3) { }
        }
        return bm;
    }

    public static void process(ArtJob job) {
        ensureInit();
        Bitmap bm = null;
        try { bm = load(job.ctx, job.track); } catch (Throwable e) { bm = null; }
        try {
            pending.remove(job.track.key);
            if (bm != null) {
                cache.put(job.track.key, bm);
                if (!order.contains(job.track.key)) { order.add(job.track.key); }
                while (order.size() > MAX_ENTRIES) {
                    Object old = order.remove(0);
                    if (old != null) { cache.remove(old); }
                }
            } else {
                failed.put(job.track.key, Boolean.TRUE);
            }
        } catch (Throwable e2) { }
        try {
            ensureHandler();
            if (mainHandler != null) {
                ArrayList ws = null;
                try { ws = (ArrayList) waiters.remove(job.track.key); } catch (Throwable e4) { }
                boolean posted = false;
                if (ws != null) {
                    for (int i = 0; i < ws.size(); i++) {
                        Object o = ws.get(i);
                        if (o instanceof CoverView) {
                            mainHandler.post(new ArtBind((CoverView) o, job.track, bm));
                            posted = true;
                        }
                    }
                }
                if (!posted) { mainHandler.post(new ArtBind(job.view, job.track, bm)); }
            }
        } catch (Throwable e3) { }
    }
}
