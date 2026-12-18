package com.qinglv.player;

import android.view.View;
import android.view.WindowInsets;

public class InsetsHandler implements View.OnApplyWindowInsetsListener {
    public MainActivity act;
    public InsetsHandler(MainActivity a) { act = a; }
    public WindowInsets onApplyWindowInsets(View v, WindowInsets insets) {
        act.applyInsets(insets);
        return insets;
    }
}
