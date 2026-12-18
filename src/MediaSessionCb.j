package com.qinglv.player;

import android.media.session.MediaSession.Callback;

public class MediaSessionCb extends Callback {
    public MainActivity act;

    public MediaSessionCb(MainActivity a) {
        act = a;
    }

    public void onPlay() {
        if (act != null) { act.mediaPlay(); }
    }

    public void onPause() {
        if (act != null) { act.mediaPause(); }
    }

    public void onSkipToNext() {
        if (act != null) { act.mediaNext(); }
    }

    public void onSkipToPrevious() {
        if (act != null) { act.mediaPrev(); }
    }

    public void onSeekTo(long pos) {
        if (act != null) { act.mediaSeek(pos); }
    }

    public void onStop() {
        if (act != null) { act.mediaStop(); }
    }
}
