package com.qinglv.player;

import android.window.OnBackInvokedCallback;

public class BackCallback implements OnBackInvokedCallback {
    public MainActivity act;
    public BackCallback(MainActivity a) { act = a; }
    public void onBackInvoked() { act.handleBack(); }
}
