package com.qinglv.player;

import android.graphics.PorterDuff.Mode;
import android.graphics.drawable.Drawable;
import android.text.TextUtils.TruncateAt;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewGroup.LayoutParams;
import android.widget.BaseAdapter;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.ImageView.ScaleType;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.ArrayList;

public class TrackAdapter extends BaseAdapter {
    public MainActivity act;
    public ArrayList tracks;

    public TrackAdapter(MainActivity a) {
        act = a;
        tracks = new ArrayList();
    }

    public int getCount() { return tracks.size(); }

    public Object getItem(int position) { return tracks.get(position); }

    public long getItemId(int position) { return position; }

    public LinearLayout buildDeleteButton() {
        LinearLayout del = new LinearLayout(act);
        del.setOrientation(LinearLayout.HORIZONTAL);
        del.setGravity(Gravity.CENTER);
        float r = (float) Ui.dp(act, 20.0f);
        del.setBackground(Ui.rippleRound(0x40FFFFFF, new SquircleDrawable(0xFFFF3B30, 0, 0.0f, r), r));
        del.setClickable(true);
        del.setFocusable(true);
        ImageView ic = new ImageView(act);
        ic.setImageBitmap(Ui.icon(act, "delete"));
        ic.setColorFilter(0xFFFFFFFF, Mode.SRC_IN);
        ic.setScaleType(ScaleType.FIT_CENTER);
        LinearLayout.LayoutParams ilp = new LinearLayout.LayoutParams(Ui.dp(act, 20.0f), Ui.dp(act, 20.0f));
        ilp.setMargins(0, 0, Ui.dp(act, 4.0f), 0);
        ic.setLayoutParams(ilp);
        del.addView(ic);
        TextView tv = Ui.text(act, "删除", 13.0f, 0xFFFFFFFF, Theme.fontMedium);
        tv.setSingleLine(true);
        tv.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT));
        del.addView(tv);
        return del;
    }

    public SwipeRow buildRow() {
        SwipeRow sr = new SwipeRow(act);
        LinearLayout row = new LinearLayout(act);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        int ph = Ui.dp(act, 10.0f);
        int pv = Ui.dp(act, 8.0f);
        row.setPadding(ph, pv, ph, pv);
        row.setMinimumHeight(Ui.dp(act, 72.0f));
        CoverView cover = new CoverView(act);
        cover.setLayoutParams(new LinearLayout.LayoutParams(Ui.dp(act, 52.0f), Ui.dp(act, 52.0f)));
        row.addView(cover);
        LinearLayout col = new LinearLayout(act);
        col.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1.0f);
        clp.setMargins(Ui.dp(act, 14.0f), 0, Ui.dp(act, 6.0f), 0);
        col.setLayoutParams(clp);
        TextView title = Ui.text(act, "", 16.0f, Theme.onSurface, Theme.fontMedium);
        title.setSingleLine(true);
        title.setEllipsize(TruncateAt.END);
        title.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        TextView sub = Ui.text(act, "", 13.5f, Theme.onSurfaceVariant, Theme.fontRegular);
        sub.setSingleLine(true);
        sub.setEllipsize(TruncateAt.END);
        LinearLayout.LayoutParams slp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        slp.setMargins(0, Ui.dp(act, 3.0f), 0, 0);
        sub.setLayoutParams(slp);
        col.addView(title);
        col.addView(sub);
        row.addView(col);
        TextView dur = Ui.text(act, "0:00", 12.0f, Theme.onSurfaceVariant, Theme.fontMedium);
        dur.setGravity(Gravity.CENTER);
        dur.setSingleLine(true);
        LinearLayout.LayoutParams dlp = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT);
        dlp.setMargins(0, 0, Ui.dp(act, 2.0f), 0);
        dur.setLayoutParams(dlp);
        row.addView(dur);
        ImageView fav = new ImageView(act);
        int fs = Ui.dp(act, 40.0f);
        fav.setLayoutParams(new LinearLayout.LayoutParams(fs, fs));
        int fp = Ui.dp(act, 8.0f);
        fav.setPadding(fp, fp, fp, fp);
        fav.setScaleType(ScaleType.FIT_CENTER);
        fav.setBackground(Ui.rippleCircle(Theme.ripple, null));
        fav.setClickable(true);
        fav.setFocusable(true);
        fav.setOnClickListener(act.favClick);
        row.addView(fav);
        sr.setLayers(row, buildDeleteButton());
        return sr;
    }

    public View getView(int position, View convertView, ViewGroup parent) {
        SwipeRow sr;
        if (convertView instanceof SwipeRow) { sr = (SwipeRow) convertView; }
        else { sr = buildRow(); }
        sr.resetSwipe();
        ViewGroup rg = (ViewGroup) sr.getContent();
        Track t = (Track) tracks.get(position);
        sr.bindTrack(t);
        CoverView cover = (CoverView) rg.getChildAt(0);
        cover.setTrack(t);
        LinearLayout col = (LinearLayout) rg.getChildAt(1);
        TextView title = (TextView) col.getChildAt(0);
        TextView sub = (TextView) col.getChildAt(1);
        TextView dur = (TextView) rg.getChildAt(2);
        ImageView fav = (ImageView) rg.getChildAt(3);
        boolean cur = act.isCurrentTrack(t);
        boolean dk = Theme.dark;
        int rowFill;
        int titleColor;
        int subColor;
        int durColor;
        int heartColor;
        if (dk) {
            // Material 3 dark tonal cards: surfaceContainer / primaryContainer for selected
            rowFill = cur ? Theme.primaryContainer : Theme.surfaceContainer;
            titleColor = cur ? Theme.onPrimaryContainer : Theme.onSurface;
            subColor = cur ? 0xCCE5DEFF : Theme.onSurfaceVariant;
            durColor = cur ? Theme.onPrimaryContainer : Theme.onSurfaceVariant;
            heartColor = t.favorite ? Theme.primary : (cur ? Theme.onPrimaryContainer : Theme.onSurfaceVariant);
        } else {
            rowFill = cur ? Theme.surfaceContainerHigh : Theme.bg;
            titleColor = cur ? Theme.primary : Theme.onSurface;
            subColor = Theme.onSurfaceVariant;
            durColor = cur ? Theme.primary : Theme.onSurfaceVariant;
            heartColor = t.favorite ? Theme.primary : Theme.onSurfaceVariant;
        }
        title.setText(t.title);
        title.setTextColor(titleColor);
        title.setTypeface(cur ? Theme.fontBold : Theme.fontMedium);
        String st = t.codecLabel() + " · " + t.subtitle();
        if (cur) {
            if (act.isPlayingNow()) { st = "正在播放 · " + st; }
            else if (act.isPreparingNow()) { st = "正在加载 · " + st; }
            else { st = "已暂停 · " + st; }
        }
        sub.setText(st);
        if (dk) { sub.setTextColor(subColor); }
        dur.setText(Ui.formatTime((int) t.durationMs));
        dur.setTextColor(durColor);
        fav.setImageBitmap(Ui.icon(act, t.favorite ? "favorite" : "favorite_border"));
        fav.setColorFilter(heartColor, Mode.SRC_IN);
        fav.setContentDescription(t.favorite ? "取消收藏" : "收藏");
        fav.setTag(t);
        float r = (float) Ui.dp(act, 24.0f);
        Drawable content = Ui.round(rowFill, r);
        rg.setBackground(Ui.rippleRound(Theme.ripple, content, r));
        rg.setTag(t);
        rg.setOnClickListener(act.rowClick);
        rg.setContentDescription(t.title + "，" + t.subtitle() + "，左滑可删除");
        return sr;
    }
}
