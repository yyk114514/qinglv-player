package com.qinglv.player;

import android.view.Window;
import android.view.WindowInsetsController;

public class StyleApi30 {
    public static void apply(Window w, boolean dark) {
        w.setDecorFitsSystemWindows(false);
        w.setStatusBarColor(0);
        w.setNavigationBarColor(0);
        WindowInsetsController c = w.getInsetsController();
        if (c != null) {
            int mask = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            if (!dark) { c.setSystemBarsAppearance(mask, mask); }
            else { c.setSystemBarsAppearance(0, mask); }
        }
    }
}
