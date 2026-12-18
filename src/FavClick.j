package com.qinglv.player;

import android.view.View;

public class FavClick implements View.OnClickListener {
    public MainActivity act;
    public FavClick(MainActivity a) { act = a; }
    public void onClick(View v) {
        Object tag = v.getTag();
        if (tag instanceof Track) { act.toggleFavorite((Track) tag); }
    }
}
