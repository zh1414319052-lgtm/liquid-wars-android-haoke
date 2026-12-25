// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Process;
import android.system.ErrnoException;
import android.system.Os;
import android.system.OsConstants;

/** Opens the game again once its previous process is gone.
 * The engine runs once per process, so closing the game ends that process.
 * A player who reopens it straight away would otherwise land in the process
 * that is shutting down and be dropped back to the launcher with it.
 */
public final class ReopenActivity extends Activity {
    static final String PROCESS="process";
    static final int STEP_MS=40,GRACE_STEPS=25,GIVE_UP_STEPS=75;
    private final Handler clock=new Handler(Looper.getMainLooper());
    private int process,steps;

    @Override protected void onCreate(Bundle saved){
        super.onCreate(saved);
        process=getIntent().getIntExtra(PROCESS,0);
        if(process==Process.myPid())process=0;
        look();
    }
    private void look(){
        if(isFinishing()||isDestroyed())return;
        boolean running=process>0&&running(process);
        if(running&&steps==GRACE_STEPS)Process.killProcess(process);
        if(running&&steps++<GIVE_UP_STEPS){
            clock.postDelayed(this::look,STEP_MS);
            return;
        }
        startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
                .setClass(this,FjordActivity.class));
        finish();
        overridePendingTransition(0,0);
    }
    /** Signal 0 only asks. A process of another app answers EPERM. */
    static boolean running(int process){
        try{Os.kill(process,0);return true;}
        catch(ErrnoException gone){return gone.errno!=OsConstants.ESRCH&&gone.errno!=OsConstants.EPERM;}
    }
    @Override protected void onDestroy(){
        clock.removeCallbacksAndMessages(null);
        super.onDestroy();
    }
}
