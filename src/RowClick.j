package com.qinglv.player;

import android.view.View;

public class RowClick implements View.OnClickListener {
    public MainActivity act;
    public RowClick(MainActivity a) { act = a; }
    public void onClick(View v) {
        Object tag = v.getTag();
        if (tag instanceof Track) { act.onTrackRowClick((Track) tag); }
    }
}
