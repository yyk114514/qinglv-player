package com.qinglv.player;

import android.net.Uri;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;

public class Id3Lyrics {
    public static byte[] readUpTo(InputStream in, int max) {
        try {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int total = 0;
            while (total < max) {
                int want = 8192;
                if (max - total < want) { want = max - total; }
                int r = in.read(buf, 0, want);
                if (r <= 0) { break; }
                out.write(buf, 0, r);
                total = total + r;
            }
            return out.toByteArray();
        } catch (Throwable e) {
            return null;
        }
    }

    public static byte[] readN(InputStream in, int n) {
        byte[] data = readUpTo(in, n);
        if (data == null || data.length < n) { return null; }
        return data;
    }

    public static String decodeText(byte[] data) {
        if (data == null || data.length == 0) { return ""; }
        String s = "";
        try {
            if (data.length >= 3 && (data[0] & 0xFF) == 0xEF && (data[1] & 0xFF) == 0xBB && (data[2] & 0xFF) == 0xBF) {
                s = new String(data, 3, data.length - 3, "UTF-8");
            } else if (data.length >= 2 && (data[0] & 0xFF) == 0xFF && (data[1] & 0xFF) == 0xFE) {
                s = new String(data, 2, data.length - 2, "UTF-16LE");
            } else if (data.length >= 2 && (data[0] & 0xFF) == 0xFE && (data[1] & 0xFF) == 0xFF) {
                s = new String(data, 2, data.length - 2, "UTF-16BE");
            } else {
                s = new String(data, "UTF-8");
            }
        } catch (Throwable e) {
            s = "";
        }
        return s;
    }

    public static int synchsafeAt(byte[] b, int o) {
        return ((b[o] & 0x7F) << 21) | ((b[o + 1] & 0x7F) << 14) | ((b[o + 2] & 0x7F) << 7) | (b[o + 3] & 0x7F);
    }

    public static int intAt(byte[] b, int o) {
        return ((b[o] & 0xFF) << 24) | ((b[o + 1] & 0xFF) << 16) | ((b[o + 2] & 0xFF) << 8) | (b[o + 3] & 0xFF);
    }

    public static String decodeUslt(byte[] tag, int off, int size) {
        if (size < 5) { return null; }
        String result = null;
        try {
            int enc = tag[off] & 0xFF;
            int p = off + 4;
            int end = off + size;
            if (enc == 0 || enc == 3) {
                while (p < end && tag[p] != 0) { p = p + 1; }
                p = p + 1;
            } else {
                while (p + 1 < end && !(tag[p] == 0 && tag[p + 1] == 0)) { p = p + 2; }
                p = p + 2;
            }
            if (p >= end) { p = off + 4; }
            int len = end - p;
            if (len > 0) {
                String cs = "UTF-8";
                if (enc == 0) { cs = "ISO-8859-1"; }
                else if (enc == 1) { cs = "UTF-16"; }
                else if (enc == 2) { cs = "UTF-16BE"; }
                result = new String(tag, p, len, cs);
            }
        } catch (Throwable e) {
            result = null;
        }
        return result;
    }

    public static String extractFromStream(InputStream is) {
        byte[] head = readN(is, 10);
        if (head == null) { return null; }
        if (head[0] != 'I' || head[1] != 'D' || head[2] != '3') { return null; }
        int version = head[3] & 0xFF;
        int flags = head[5] & 0xFF;
        int size = synchsafeAt(head, 6);
        if (size <= 0) { return null; }
        if (size > 1500000) { size = 1500000; }
        byte[] tag = readN(is, size);
        if (tag == null) { return null; }
        int pos = 0;
        if ((flags & 0x40) != 0) {
            if (version == 4 && tag.length >= 4) { pos = synchsafeAt(tag, 0); }
            else if (version == 3 && tag.length >= 4) { pos = 4 + intAt(tag, 0); }
        }
        while (pos < tag.length) {
            String id = "";
            int fsize = 0;
            int hdr = 10;
            try {
                if (version == 2) {
                    if (pos + 6 > tag.length) { break; }
                    hdr = 6;
                    id = new String(tag, pos, 3, "ISO-8859-1");
                    fsize = ((tag[pos + 3] & 0xFF) << 16) | ((tag[pos + 4] & 0xFF) << 8) | (tag[pos + 5] & 0xFF);
                } else {
                    if (pos + 10 > tag.length) { break; }
                    id = new String(tag, pos, 4, "ISO-8859-1");
                    if (version == 4) { fsize = synchsafeAt(tag, pos + 4); }
                    else { fsize = intAt(tag, pos + 4); }
                }
            } catch (Throwable e) {
                break;
            }
            if (id.length() == 0) { break; }
            char c0 = id.charAt(0);
            if (c0 < 'A' || c0 > 'Z') { break; }
            if (fsize <= 0 || pos + hdr + fsize > tag.length) { break; }
            if (id.equals("USLT") || id.equals("ULT")) {
                String s = decodeUslt(tag, pos + hdr, fsize);
                if (s != null) {
                    String tr = s.trim();
                    if (tr.length() > 0) { return tr; }
                }
            }
            pos = pos + hdr + fsize;
        }
        return null;
    }

    public static String checkSidecar(Track t) {
        String result = null;
        if (t.dataPath == null || t.dataPath.length() == 0) { return null; }
        try {
            int dot = t.dataPath.lastIndexOf('.');
            String base = dot > 0 ? t.dataPath.substring(0, dot) : t.dataPath;
            String[] cands = new String[] { base + ".lrc", base + ".LRC" };
            for (int i = 0; i < cands.length; i++) {
                File f = new File(cands[i]);
                if (result == null && f.exists() && f.canRead()) {
                    FileInputStream fis = new FileInputStream(f);
                    byte[] data = readUpTo(fis, 262144);
                    fis.close();
                    String s = decodeText(data);
                    if (s.trim().length() > 0) { result = s; }
                }
            }
        } catch (Throwable e) {
            result = null;
        }
        return result;
    }

    public static String loadForTrack(MainActivity act, Track t) {
        if (t.builtin) { return t.localLyrics; }
        String side = checkSidecar(t);
        if (side != null) { return side; }
        InputStream is = null;
        String result = null;
        try {
            if (t.dataPath != null && t.dataPath.length() > 0) {
                File f = new File(t.dataPath);
                if (f.exists() && f.canRead()) { is = new FileInputStream(f); }
            }
            if (is == null) {
                is = act.getContentResolver().openInputStream(Uri.parse(t.path));
            }
            if (is != null) { result = extractFromStream(is); }
        } catch (Throwable e) {
            result = null;
        }
        if (is != null) {
            try { is.close(); } catch (Throwable e2) { }
        }
        return result;
    }
}
