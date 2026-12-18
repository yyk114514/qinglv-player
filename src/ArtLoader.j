package com.qinglv.player;

/** Single daemon worker thread that extracts embedded album art for local tracks off the UI thread. */
public class ArtLoader implements Runnable {
    public void run() {
        ArtCache.ensureInit();
        while (true) {
            ArtJob job = null;
            try {
                job = (ArtJob) ArtCache.queue.take();
            } catch (Throwable e) {
                job = null;
            }
            if (job == null) { continue; }
            try {
                ArtCache.process(job);
            } catch (Throwable e2) { }
        }
    }
}
