package com.qinglv.player;

import android.content.Context;
import java.lang.Thread.UncaughtExceptionHandler;

public class CrashSaver implements UncaughtExceptionHandler {
    public Context ctx;
    public UncaughtExceptionHandler prev;

    public CrashSaver(Context c) {
        ctx = c;
        prev = Thread.getDefaultUncaughtExceptionHandler();
    }

    public void uncaughtException(Thread t, Throwable e) {
        try { CrashLog.save(ctx, e); } catch (Throwable e2) { }
        if (prev != null) {
            prev.uncaughtException(t, e);
        } else {
            System.exit(1);
        }
    }
}
