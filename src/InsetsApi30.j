package com.qinglv.player;

import android.graphics.Insets;
import android.view.WindowInsets;
import android.view.WindowInsets.Type;

public class InsetsApi30 {
    public static void apply(MainActivity act, WindowInsets wi) {
        Insets i = wi.getInsets(Type.systemBars() | Type.displayCutout());
        act.insetTop = i.top;
        act.insetBottom = i.bottom;
        act.insetLeft = i.left;
        act.insetRight = i.right;
    }
}
