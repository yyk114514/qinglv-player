package com.qinglv.player;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.View.OnClickListener;
import android.view.ViewGroup.LayoutParams;
import android.view.Window;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

public class BootActivity extends Activity implements OnClickListener {
    public String crashText;
    public TextView retryBtn;

    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        try { Thread.setDefaultUncaughtExceptionHandler(new CrashSaver(this)); } catch (Throwable e0) { }
        try { requestWindowFeature(Window.FEATURE_NO_TITLE); } catch (Throwable e) { }
        crashText = CrashLog.read(this);
        if (crashText == null) { crashText = ""; }
        if (crashText.trim().length() == 0) {
            try {
                Class.forName("com.qinglv.player.MainActivity");
            } catch (Throwable e) {
                CrashLog.save(this, e);
                crashText = CrashLog.format(e);
            }
        }
        if (crashText.trim().length() == 0) {
            if (launchMain()) { finish(); return; }
        }
        showCrashScreen();
    }

    public boolean launchMain() {
        try {
            Intent i = new Intent();
            i.setClassName(Variant.PKG, "com.qinglv.player.MainActivity");
            startActivity(i);
            return true;
        } catch (Throwable e) {
            CrashLog.save(this, e);
            crashText = CrashLog.format(e);
            return false;
        }
    }

    public void showCrashScreen() {
        float d = getResources().getDisplayMetrics().density;
        int p = (int) (d * 18.0f + 0.5f);
        int top = (int) (d * 54.0f + 0.5f);
        int pb = (int) (d * 28.0f + 0.5f);
        FrameLayout bg = new FrameLayout(this);
        bg.setBackgroundColor(0xFFF7F8FA);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(p, top, p, pb);
        box.setLayoutParams(new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        TextView title = new TextView(this);
        title.setText("轻律 · 上次启动出错");
        title.setTextSize(20.0f);
        title.setTextColor(0xFF111827);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setIncludeFontPadding(false);
        box.addView(title);
        TextView hint = new TextView(this);
        hint.setText("请截图下面这段错误信息发给开发者。修复前可点击下方按钮清除记录并重试。");
        hint.setTextSize(13.0f);
        hint.setTextColor(0xFF4B5563);
        hint.setLineSpacing(0.0f, 1.2f);
        LinearLayout.LayoutParams hlp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT);
        hlp.setMargins(0, (int) (d * 8.0f + 0.5f), 0, (int) (d * 10.0f + 0.5f));
        hint.setLayoutParams(hlp);
        box.addView(hint);
        ScrollView sc = new ScrollView(this);
        sc.setLayoutParams(new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, 0, 1.0f));
        sc.setBackgroundColor(0xFFFFFFFF);
        TextView tv = new TextView(this);
        tv.setText(crashText);
        tv.setTextSize(11.0f);
        tv.setTextColor(0xFF111827);
        tv.setTypeface(Typeface.MONOSPACE);
        tv.setTextIsSelectable(true);
        int tp = (int) (d * 10.0f + 0.5f);
        tv.setPadding(tp, tp, tp, tp);
        sc.addView(tv, new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));
        box.addView(sc);
        retryBtn = new TextView(this);
        retryBtn.setText("清除记录并重试");
        retryBtn.setTextSize(15.0f);
        retryBtn.setTextColor(0xFFFFFFFF);
        retryBtn.setTypeface(Typeface.DEFAULT_BOLD);
        retryBtn.setGravity(Gravity.CENTER);
        retryBtn.setBackgroundColor(0xFF1868F2);
        LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, (int) (d * 48.0f + 0.5f));
        blp.setMargins(0, (int) (d * 14.0f + 0.5f), 0, 0);
        retryBtn.setLayoutParams(blp);
        retryBtn.setClickable(true);
        retryBtn.setOnClickListener(this);
        box.addView(retryBtn);
        bg.addView(box);
        setContentView(bg);
    }

    public void onClick(View v) {
        if (v == retryBtn) {
            CrashLog.clear(this);
            if (launchMain()) {
                finish();
            } else {
                showCrashScreen();
            }
        }
    }
}
