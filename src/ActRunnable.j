package com.qinglv.player;

public class ActRunnable implements Runnable {
    public MainActivity act;
    public int what;
    public ActRunnable(MainActivity a, int w) { act = a; what = w; }
    public void run() { act.handleRunnable(what); }
}
