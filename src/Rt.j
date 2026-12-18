package com.qinglv.player;

public class Rt {
    public static String join(String a, String b) {
        StringBuilder sb = new StringBuilder();
        sb.append(a);
        sb.append(b);
        return sb.toString();
    }
    public static String trimToEmpty(String s) {
        if (s == null) { return ""; }
        return s.trim();
    }
    public static boolean isBlank(String s) {
        return s == null || s.trim().length() == 0;
    }
}
