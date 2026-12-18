package com.qinglv.player;

import android.content.Context;
import android.os.Build.VERSION;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;

public class CrashLog {
    public static final String FILE_NAME = "last_crash.txt";

    public static String format(Throwable e) {
        StringBuilder sb = new StringBuilder();
        if (e == null) { return "未知错误"; }
        sb.append(e.toString());
        StackTraceElement[] st = e.getStackTrace();
        if (st != null) {
            int n = st.length;
            if (n > 80) { n = 80; }
            for (int i = 0; i < n; i++) {
                sb.append("\n  at ").append(st[i].toString());
            }
        }
        Throwable c = e.getCause();
        int depth = 0;
        while (c != null && depth < 3) {
            sb.append("\nCaused by: ").append(c.toString());
            StackTraceElement[] st2 = c.getStackTrace();
            if (st2 != null) {
                int n2 = st2.length;
                if (n2 > 40) { n2 = 40; }
                for (int j = 0; j < n2; j++) {
                    sb.append("\n  at ").append(st2[j].toString());
                }
            }
            c = c.getCause();
            depth++;
        }
        return sb.toString();
    }

    public static void save(Context c, Throwable e) {
        try {
            StringBuilder sb = new StringBuilder();
            sb.append("time=").append(System.currentTimeMillis()).append("\n");
            sb.append("sdk=").append(VERSION.SDK_INT).append("\n");
            sb.append("error=").append(e.toString()).append("\n");
            StackTraceElement[] st = e.getStackTrace();
            if (st != null) {
                int n = st.length;
                if (n > 80) { n = 80; }
                for (int i = 0; i < n; i++) {
                    sb.append("  at ").append(st[i].toString()).append("\n");
                }
            }
            Throwable c1 = e.getCause();
            int depth = 0;
            while (c1 != null && depth < 3) {
                sb.append("Caused by: ").append(c1.toString()).append("\n");
                StackTraceElement[] st2 = c1.getStackTrace();
                if (st2 != null) {
                    int n2 = st2.length;
                    if (n2 > 40) { n2 = 40; }
                    for (int j = 0; j < n2; j++) {
                        sb.append("  at ").append(st2[j].toString()).append("\n");
                    }
                }
                c1 = c1.getCause();
                depth++;
            }
            writeText(c, sb.toString());
        } catch (Throwable e2) { }
    }

    public static void writeText(Context c, String text) {
        FileOutputStream fos = null;
        try {
            File f = new File(c.getFilesDir(), FILE_NAME);
            fos = new FileOutputStream(f);
            byte[] data = text.getBytes("UTF-8");
            fos.write(data);
            fos.flush();
        } catch (Throwable e) {
        }
        if (fos != null) {
            try { fos.close(); } catch (Throwable e2) { }
        }
    }

    public static String read(Context c) {
        String result = "";
        FileInputStream fis = null;
        try {
            File f = new File(c.getFilesDir(), FILE_NAME);
            if (!f.exists()) { return ""; }
            fis = new FileInputStream(f);
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int total = 0;
            int r = fis.read(buf);
            while (r > 0 && total < 65536) {
                out.write(buf, 0, r);
                total = total + r;
                if (total < 65536) { r = fis.read(buf); }
            }
            byte[] data = out.toByteArray();
            result = new String(data, 0, data.length, "UTF-8");
        } catch (Throwable e) {
            result = "";
        }
        if (fis != null) {
            try { fis.close(); } catch (Throwable e2) { }
        }
        return result;
    }

    public static void clear(Context c) {
        try {
            File f = new File(c.getFilesDir(), FILE_NAME);
            f.delete();
        } catch (Throwable e) { }
    }
}
