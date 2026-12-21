//    This file is part of Liquid Wars.
//
//    Copyright (C) 2013 Henry Shepperd (hshepperd@gmail.com)
//
//    Liquid Wars is free software: you can redistribute it and/or modify
//    it under the terms of the GNU General Public License as published by
//    the Free Software Foundation, either version 3 of the License, or
//    (at your option) any later version.
//
//    Liquid Wars is distributed in the hope that it will be useful,
//    but WITHOUT ANY WARRANTY; without even the implied warranty of
//    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
//    GNU General Public License for more details.
//
//    You should have received a copy of the GNU General Public License
//    along with Liquid Wars.  If not, see <http://www.gnu.org/licenses/>.

package com.xenris.liquidwarsos.activities;

import android.app.AlertDialog;
import android.os.Bundle;
import android.os.SystemClock;
import android.widget.TextView;
import android.view.Window;
import android.view.WindowManager;
import android.view.MotionEvent;
import android.view.KeyEvent;
import android.view.Gravity;
import android.content.Context;
import android.content.Intent;
import android.content.DialogInterface;

import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;

import com.xenris.liquidwarsos.MatchResultDialog;
import com.xenris.liquidwarsos.MyGLSurfaceView;
import com.xenris.liquidwarsos.TouchTargets;
import com.xenris.liquidwarsos.NativeInterface;
import com.xenris.liquidwarsos.R;
import com.xenris.liquidwarsos.StaticBits;
import com.xenris.liquidwarsos.ClassicPair;
import com.xenris.liquidwarsos.Util;

public class GameActivity extends LocalizedActivity implements Runnable, MyGLSurfaceView.SurfaceCallbacks {
    private MyGLSurfaceView myGLSurfaceView = null;
    private volatile boolean running;
    private volatile boolean paused = true;
    private Thread gameThread;
    private boolean resumed;
    private boolean windowFocused;
    private final Object clockLock = new Object();
    private long elapsedPlayMillis;
    private long resumedAt;
    private short[][] xs = new short[10][5];
    private short[][] ys = new short[10][5];
    private Context context;
    private volatile boolean gameFinished;
    private volatile boolean lostGame;
    private AlertDialog dialog;
    private boolean leavingMatch;
    private boolean spectator;
    private int itemEpoch;
    private int aiStartDelay=6;
    private com.xenris.liquidwarsos.MatchIntroView intro;
    private volatile boolean introDone;
    private long introStartedActive=-1;
    private com.xenris.liquidwarsos.cloud.ModelGameSupport models;
    private com.xenris.liquidwarsos.GardenSession gardenSession;
    private int modeFlags;
    private int sandboxItem = -1;
    public boolean trySandboxItem(int kind) {
        if(!(this instanceof ClassicSandboxActivity) || !running || gameFinished) return false;
        if(!NativeInterface.spawnSandboxItem(kind))return false;
        sandboxItem=kind;
        getIntent().putExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_SANDBOX_ITEM,kind);
        android.util.Log.i("Classic2D","sandbox test kind="+kind);
        return true;
    }
    private volatile boolean genePromptShown;
    private static final float[] SPEED_STEPS = {0.5f, 1.0f, 1.5f, 2.0f};
    private volatile float speedMult = 1.0f;
    private volatile boolean tacticalPaused;
    public float speedMult() { return speedMult; }
    public float cycleSpeed() {
        for (int i = 0; i < SPEED_STEPS.length; i++) {
            if (Math.abs(speedMult - SPEED_STEPS[i]) < 0.05f) {
                speedMult = SPEED_STEPS[(i + 1) % SPEED_STEPS.length];
                return speedMult;
            }
        }
        speedMult = 1.0f;
        return speedMult;
    }
    public boolean isTacticalPaused() { return tacticalPaused; }
    public boolean toggleTacticalPause() {
        if (gameFinished || !introDone) return tacticalPaused;
        tacticalPaused = !tacticalPaused;
        updatePauseState();
        return tacticalPaused;
    }
    public boolean expedition(){return gardenSession!=null&&com.xenris.liquidwarsos.GardenSession.expeditionSeats>0;}
    private boolean createGarden(){return NativeInterface.createExpeditionGame(StaticBits.team,com.xenris.liquidwarsos.GardenSession.expeditionSeats,StaticBits.seed);}

    @Override
    public void onCreate(Bundle savedInstanceState) {
        try { requestWindowFeature(Window.FEATURE_NO_TITLE); } catch (Throwable ignored) {}
        super.onCreate(savedInstanceState);
        ClassicPair.prepare(this);
        if(this instanceof ClassicSandboxActivity)((ClassicSandboxActivity)this).prepareSandbox();
        try {
            Window window = getWindow();
            WindowInsetsControllerCompat windowInsetsController =
                    WindowCompat.getInsetsController(window, window.getDecorView());
            if (windowInsetsController != null) {
                windowInsetsController.hide(WindowInsetsCompat.Type.systemBars());
            }
        } catch (Throwable ignored) {}

        context = this;
        spectator=getIntent().getBooleanExtra("spectator",false);
        if(getIntent().getBooleanExtra(com.xenris.liquidwarsos.GardenSession.EXTRA,false))gardenSession=new com.xenris.liquidwarsos.GardenSession(getIntent().getIntExtra("expedition_seats",6));
        sandboxItem = getIntent().getIntExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_SANDBOX_ITEM, -1);
        int defaultFlags = expedition() ? com.xenris.liquidwarsos.TacticalModes.loadExpeditionFlags(this) : 0;
        modeFlags = getIntent().getIntExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_MODE_FLAGS, defaultFlags);
        if(spectator) modeFlags = com.xenris.liquidwarsos.TacticalModes.FLAG_ENDGAME_FAIR;
        else if(!expedition() && (modeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_SANDBOX) == 0) {
            modeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_ENDGAME_FAIR;
        }

        // Private local reproducibility fixture.
        if(com.xenris.liquidwarsos.BuildConfig.DEBUG&&expedition())try{
            java.io.File seedFile=new java.io.File(getCacheDir(),"expedition192-seed");
            if(seedFile.isFile())try(java.io.BufferedReader r=new java.io.BufferedReader(new java.io.FileReader(seedFile))){StaticBits.seed=Integer.parseInt(r.readLine().trim());}
        }catch(Exception ignored){}
        final int fullscreen = WindowManager.LayoutParams.FLAG_FULLSCREEN;
        final int keepOn = WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON;
        getWindow().addFlags(fullscreen | keepOn);

        setContentView(R.layout.game);
        com.xenris.liquidwarsos.GameWindow.apply(this);
        myGLSurfaceView = (MyGLSurfaceView) findViewById(R.id.mySurfaceView);
        myGLSurfaceView.setSurfaceCallbacks(this);

        NativeInterface.init(getAssets());
        if(gardenSession!=null){
            if(!createGarden()){
                NativeInterface.uninit();
                android.widget.Toast.makeText(this,R.string.garden_unavailable,android.widget.Toast.LENGTH_LONG).show();finish();return;
            }
        }else NativeInterface.createGame(StaticBits.team, StaticBits.map, StaticBits.seed, StaticBits.dotsPerTeam);
        Util.loadPlayerInitialPositions(xs, ys);
        NativeInterface.configureAlliances(StaticBits.alliances);
        NativeInterface.configureOperations(StaticBits.operationsMode);
        if(getIntent().hasExtra("ai_difficulty")){
            StaticBits.aiDifficulty=com.xenris.liquidwarsos.AiDifficulty.valid(getIntent().getIntExtra("ai_difficulty",StaticBits.aiDifficulty));
        }
        NativeInterface.setAiDifficulty(StaticBits.aiDifficulty);
        if(modeFlags!=0)NativeInterface.configureModes(modeFlags,sandboxItem);
        genePromptShown=false;

        if(ClassicPair.active(this)||this instanceof ClassicSandboxActivity) {
            android.util.Log.i("Classic2D","match map="+StaticBits.map+" per="+StaticBits.dotsPerTeam+
                " total="+(6*StaticBits.dotsPerTeam)+" team="+StaticBits.team+" time="+StaticBits.timeLimit+
                " mode="+StaticBits.operationsMode+" ai="+StaticBits.aiDifficulty+" flags="+modeFlags+
                " watch="+spectator+" sandbox="+sandboxItem+" flip="+ClassicPair.orientation(this,StaticBits.map)+" seed="+StaticBits.seed);
        }
        if(!expedition() && !ClassicPair.active(this) && !(this instanceof ClassicSandboxActivity))models=new com.xenris.liquidwarsos.cloud.ModelGameSupport(this,spectator,spectator?0x3f:(0x3f & ~(1<<StaticBits.team)));
        intro=findViewById(R.id.match_intro);
        intro.bind(StaticBits.team,spectator,NativeInterface.initialPositions());
        running = true;
        gameThread = new Thread(this, "Solo match");
        gameThread.start();
        if(gardenSession!=null)myGLSurfaceView.postDelayed(new Runnable(){public void run(){
            if(!running||isFinishing())return;
            if(!resumed||!windowFocused){myGLSurfaceView.postDelayed(this,1000);return;}
            if(!myGLSurfaceView.renderReady()){
                android.widget.Toast.makeText(GameActivity.this,R.string.garden_unavailable,android.widget.Toast.LENGTH_LONG).show();finish();
            }
        }},35000);
    }

    @Override
    public void onPause() {
        super.onPause();
        com.xenris.liquidwarsos.ItemOverlay controls=findViewById(R.id.item_overlay);if(controls!=null){controls.cancelHole();controls.releasePointerGesture();}
        resumed = false;
        if(models!=null)models.pause(true);
        updatePauseState();
        if (myGLSurfaceView != null)
            myGLSurfaceView.onPause();
        if (isFinishing()) {
            stopMatch();
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        if (myGLSurfaceView != null)
            myGLSurfaceView.onResume();
        resumed = true;
        if(models!=null)models.pause(false);
        updatePauseState();
    }

    @Override
    public void onDestroy() {
        if (!isFinishing())
            finish();
        stopMatch();
        if (dialog != null)
            dialog.dismiss();
        super.onDestroy();
    }

    private void stopMatch() {
        running = false;
        if(models!=null)models.dispose();
        if (gameThread == null) {
            if(gardenSession!=null)gardenSession.close();
            return;
        }
        // Finish native teardown before the setup screen can launch the next match.
        boolean interrupted = false;
        while (gameThread.isAlive()) {
            try {
                gameThread.join();
            } catch (InterruptedException exception) {
                interrupted = true;
            }
        }
        gameThread = null;
        if(gardenSession!=null)gardenSession.close();
        if (interrupted) {
            Thread.currentThread().interrupt();
        }
    }

    @Override
    public void run() {
        aiStartDelay = 6;
        aiController = new com.xenris.liquidwarsos.AiController(StaticBits.aiDifficulty);
        while (running) {
            if (!paused && !gameFinished) {
                if(!introDone){
                    if(models!=null)synchronized(xs){models.beforeInputs(aiController,xs,ys);}
                    if(introStartedActive<0)introStartedActive=elapsedActiveMillis();
                    long warmup=com.xenris.liquidwarsos.MatchIntro.DURATION_MS-(elapsedActiveMillis()-introStartedActive);
                    if(warmup>0){intro.showMillis(warmup);SystemClock.sleep(20);continue;}
                    introDone=true;intro.showMillis(0);if(models!=null)models.beginPlay();
                    if(!spectator&&!genePromptShown&&(modeFlags&com.xenris.liquidwarsos.TacticalModes.FLAG_GENE)!=0&&(modeFlags&com.xenris.liquidwarsos.TacticalModes.FLAG_SANDBOX)==0){
                        genePromptShown=true;
                        final int[] snap=NativeInterface.modesSnapshot();
                        final int[] offer=(snap!=null&&snap.length>=6&&snap[0]==com.xenris.liquidwarsos.TacticalModes.MAGIC)
                                ?new int[]{snap[3],snap[4],snap[5]}:new int[]{1,2,3};
                        runOnUiThread(()->{
                            if(!running||isFinishing()||isDestroyed())return;
                            if(dialog!=null)dialog.dismiss();
                            dialog=com.xenris.liquidwarsos.TacticalModes.showGenePicker(GameActivity.this,offer,geneId->{
                                dialog=null;
                                NativeInterface.selectGene(StaticBits.team,geneId);
                            });
                        });
                    }
                }
                stepGame();
                if(expedition()){
                    int[] facts=NativeInterface.expeditionSnapshot();
                    if(facts.length>10&&facts[3]>=0&&!gameFinished){gameFinished=true;showResult(new com.xenris.liquidwarsos.ExpeditionSnapshot(facts).ranking(),false);}
                    continue;
                }
                syncRewind();
                final int timeDiff = elapsedPlaySeconds();
                NativeInterface.setTimeSidebar((float) timeDiff / StaticBits.timeLimit);
                checkTimeout(timeDiff);
                checkForWinner();
                checkIfLost();
                if(gameFinished && models!=null)models.close();
                if (NativeInterface.playTimeMillis()>0 && aiStartDelay-- < 0)
                    updateAI();
            } else {
                // Only UI lifecycle/focus callbacks own API pause state. A late worker
                // pause here could overwrite onResume and leave requests paused forever.
                try {
                    Thread.sleep(100);
                } catch (InterruptedException ie) {
                }
            }
        }
        NativeInterface.destroyGame();
        NativeInterface.uninit();
    }

    private void checkTimeout(int timeDiff) {
        if (timeDiff >= StaticBits.timeLimit && !gameFinished) {
            gameFinished = true;
            int winningTeam = 0;
            for (int i = 0; i < 6; i++) {
                if (com.xenris.liquidwarsos.OperationMode.compare(i,winningTeam)>0)
                    winningTeam = i;
            }
            showResult(!spectator && com.xenris.liquidwarsos.AllianceRules.allied(winningTeam,StaticBits.team) ? getString(R.string.timeout_win)
                    : getString(R.string.timeout_other_win, com.xenris.liquidwarsos.AllianceSettings.name(this, winningTeam)), false);
        }
    }

    private void checkIfLost() {
        if (spectator || gameFinished || lostGame) return;
        if (com.xenris.liquidwarsos.AllianceRules.score(StaticBits.team) == 0) {
            lostGame = true;
            showResult(getString(R.string.result_loss), true);
        }
    }

    private void checkForWinner() {
        if (gameFinished) return;
        if (NativeInterface.totalParticles() == 0) {
            gameFinished = true;
            showResult(com.xenris.liquidwarsos.BattleText.t("全场粒子已消失 · 平局", "All particles lost · Draw"), false);
            return;
        }
        if (NativeInterface.blackHoleActive()) return;
        for (int i = 0; i < 6; i++) {
            if (com.xenris.liquidwarsos.OperationMode.wins(i)) {
                gameFinished = true;
                showResult(!spectator && com.xenris.liquidwarsos.AllianceRules.allied(i,StaticBits.team) ? getString(R.string.result_win)
                        : getString(R.string.result_team_win, com.xenris.liquidwarsos.AllianceSettings.name(this, i)), false);
                break;
            }
        }
    }

    private void showResult(final CharSequence message, final boolean spectating) {
        if (ClassicPair.active(this)) android.util.Log.i("Classic2D","end map="+StaticBits.map+" "+message);
        runOnUiThread(() -> {
            if (!running || isFinishing() || isDestroyed() || leavingMatch
                    || (spectating && gameFinished)) return;
            if (dialog != null) dialog.dismiss();
            dialog = MatchResultDialog.show(this, message, R.string.play_again, this::replayMatch,
                    R.string.exit_match, () -> {
                        if (leavingMatch) return;
                        leavingMatch = true;
                        finish();
                    }, spectating ? () -> {} : null);
        });
    }

    private void replayMatch() {
        if(gardenSession!=null){restartGardenMatch();return;}
        if (leavingMatch || !running || isFinishing()) return;
        leavingMatch = true;
        // Stop drawing and finish native teardown before another Activity creates state.
        if (myGLSurfaceView != null) myGLSurfaceView.onPause();
        stopMatch();
        StaticBits.newSeed();
        Intent next = new Intent(this, getClass());
        ClassicPair.attach(this,next);
        if(this instanceof ClassicSandboxActivity)next.putExtra(ClassicSandboxActivity.ARENA,StaticBits.map)
            .putExtra(ClassicPair.FLIP,ClassicPair.orientation(this,StaticBits.map));
        next.putExtra("spectator",spectator);
        next.putExtra(com.xenris.liquidwarsos.GardenSession.EXTRA,gardenSession!=null);
        next.putExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_MODE_FLAGS,modeFlags);
        if(sandboxItem>=0)next.putExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_SANDBOX_ITEM,sandboxItem);
        // Keep explicit debug QA guards across the real replay button. Normal
        // launches have no such extras; stored player/API settings never change.
        if((getApplicationInfo().flags&android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)!=0){
            if(getIntent().hasExtra("qa_model_teams"))next.putExtra("qa_model_teams",getIntent().getIntExtra("qa_model_teams",0));
            if(getIntent().getBooleanExtra("qa_paid_budget",false))next.putExtra("qa_paid_budget",true).putExtra("qa_budget_ceiling_micros",getIntent().getLongExtra("qa_budget_ceiling_micros",9000000L));
        }
        finish();
        startActivity(next);
    }

    private void restartGardenMatch(){
        if(leavingMatch||!running)return;
        if(dialog!=null){dialog.dismiss();dialog=null;}
        stopMatch();
        gardenSession=new com.xenris.liquidwarsos.GardenSession(getIntent().getIntExtra("expedition_seats",6));
        NativeInterface.init(getAssets());
        if(!createGarden()){finish();return;}
        NativeInterface.configureAlliances(StaticBits.alliances);
        NativeInterface.configureOperations(StaticBits.operationsMode);
        if(getIntent().hasExtra("ai_difficulty")){
            StaticBits.aiDifficulty=com.xenris.liquidwarsos.AiDifficulty.valid(getIntent().getIntExtra("ai_difficulty",StaticBits.aiDifficulty));
        }
        NativeInterface.setAiDifficulty(StaticBits.aiDifficulty);
        if(modeFlags!=0)NativeInterface.configureModes(modeFlags,sandboxItem);
        genePromptShown=false;
        synchronized(xs){orders.clear();Util.loadPlayerInitialPositions(xs,ys);}
        gameFinished=false;lostGame=false;tacticalPaused=false;itemEpoch=0;introDone=false;introStartedActive=-1;
        elapsedPlayMillis=0;resumedAt=SystemClock.elapsedRealtime();
        models=expedition()?null:new com.xenris.liquidwarsos.cloud.ModelGameSupport(this,spectator,spectator?0x3f:(0x3f & ~(1<<StaticBits.team)));
        intro.bind(StaticBits.team,spectator,NativeInterface.initialPositions());
        ((com.xenris.liquidwarsos.ItemOverlay)findViewById(R.id.item_overlay)).resetControl();
        ((com.xenris.liquidwarsos.ExpeditionOverlay)findViewById(R.id.expedition_overlay)).reset();
        myGLSurfaceView.camera.id=-1;myGLSurfaceView.syncWorld();
        running=true;gameThread=new Thread(this,"Solo match");gameThread.start();updatePauseState();
    }

    private void updateAI() {
        if(gameFinished){if(models!=null)models.close();return;}
        int mask=spectator?0x3f:(0x3f & ~(1<<StaticBits.team));
        aiController.update(xs, ys, mask);
    }

    private com.xenris.liquidwarsos.AiController aiController;
    private final com.xenris.liquidwarsos.OrderQueue orders=new com.xenris.liquidwarsos.OrderQueue(10);

    private void syncRewind(){int[] d=NativeInterface.itemSnapshot();if(d==null||d.length<209||d[146]==itemEpoch)return;itemEpoch=d[146];lostGame=false;aiStartDelay=6;aiController=new com.xenris.liquidwarsos.AiController(StaticBits.aiDifficulty);synchronized(xs){orders.clear();Util.loadPlayerInitialPositions(xs,ys);}runOnUiThread(()->{com.xenris.liquidwarsos.ItemOverlay v=findViewById(R.id.item_overlay);if(v!=null)v.resetControl();if(dialog!=null){dialog.dismiss();dialog=null;}});}

    private void stepGame() {
        setPlayerPositions();
        int stepDelay = Math.max(1200, (int) Math.round(StaticBits.GAME_SPEED / (double) speedMult));
        for (int i = 0; i < 10; i++) {
            if (paused || !running) break;
            long previousTime = System.nanoTime();
            NativeInterface.stepDots();
            Util.regulateSpeed(previousTime, stepDelay);
        }
    }

    private void setPlayerPositions() {
        synchronized (xs) {
            if(models!=null)models.beforeInputs(aiController,xs,ys);
            orders.apply(xs,ys);
            for (int i = 0; i < (expedition()?10:6); i++) {
                if(expedition()&&i!=StaticBits.team)continue;
                NativeInterface.setPlayerPosition(i, xs[i], ys[i]);
            }
            if(models!=null)models.didApplyInputs();
        }
    }

    @Override public void onControls(short[] x,short[] y){if(spectator||!running||gameFinished)return;synchronized(xs){orders.offer(StaticBits.team,x,y,xs,ys);}}

    @Override
    public void onTouch(MotionEvent event) {
        if (spectator || !running || gameFinished) return;
        synchronized (xs) {
            int team = StaticBits.team;
            orders.clearMovement(team);TouchTargets.update(event, myGLSurfaceView.getWidth(), myGLSurfaceView.getHeight(), xs[team], ys[team],myGLSurfaceView.camera);((com.xenris.liquidwarsos.ItemOverlay)findViewById(R.id.item_overlay)).noteTargets(xs[team],ys[team]);
        }
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if ((keyCode == KeyEvent.KEYCODE_BACK) && !gameFinished && !lostGame) {
            requestLeaveMatch();
            return true;
        } else {
            return super.onKeyDown(keyCode, event);
        }
    }

    /** Shared pause/leave action, including embedded renderers that consume keys. */
    public void requestLeaveMatch() {
        com.xenris.liquidwarsos.ItemOverlay picker=findViewById(R.id.item_overlay);
        if(picker!=null&&picker.cancelHole())return;
        com.xenris.liquidwarsos.JoystickOverlay stick=findViewById(R.id.joystick_overlay);if(stick!=null&&stick.back())return;
            com.xenris.liquidwarsos.ExpeditionOverlay expeditionUi=findViewById(R.id.expedition_overlay);
            if(expeditionUi!=null&&expeditionUi.back())return;
            if(tacticalPaused&&!gameFinished&&!lostGame){toggleTacticalPause();com.xenris.liquidwarsos.ItemOverlay v=findViewById(R.id.item_overlay);if(v!=null)v.invalidate();return;}
            if(gameFinished||lostGame){finish();return;}
            DialogInterface.OnClickListener clicker = new DialogInterface.OnClickListener() {
                public void onClick(DialogInterface dialog, int which) {
                    finish();
                }
            };
            if (dialog != null)
                dialog.dismiss();
            AlertDialog.Builder builder = new AlertDialog.Builder(context);
            builder.setMessage(R.string.leave_match);
            builder.setPositiveButton(R.string.leave, clicker);
            builder.setNegativeButton(R.string.keep_playing, null);
            dialog = builder.show();
            TextView messageText = (TextView) dialog.findViewById(android.R.id.message);
            messageText.setGravity(Gravity.CENTER);
            android.graphics.Typeface uiFont=android.graphics.Typeface.createFromAsset(getAssets(),"fonts/NotoSansSC-Intro.ttf");
            messageText.setTypeface(uiFont);
            messageText.setTextColor(0xffdce9e3);
            if(dialog instanceof AlertDialog){AlertDialog alert=(AlertDialog)dialog;
                alert.getButton(DialogInterface.BUTTON_NEGATIVE).setTextColor(0xffa9d8c5);
                alert.getButton(DialogInterface.BUTTON_POSITIVE).setTextColor(0xffefa897);
                alert.getButton(DialogInterface.BUTTON_NEGATIVE).setTypeface(uiFont);
                alert.getButton(DialogInterface.BUTTON_POSITIVE).setTypeface(uiFont);
            }
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        windowFocused = hasFocus;
        updatePauseState();
    }

    public void updatePauseState() {
        boolean shouldPause = tacticalPaused || !resumed || !windowFocused || (gardenSession!=null && !myGLSurfaceView.renderReady());
        if(models!=null)models.pause(shouldPause);
        synchronized (clockLock) {
            if (paused == shouldPause) {
                return;
            }
            long now = SystemClock.elapsedRealtime();
            if (shouldPause) {
                elapsedPlayMillis += now - resumedAt;
            } else {
                resumedAt = now;
            }
            paused = shouldPause;
        }
    }

    private int elapsedPlaySeconds() { return NativeInterface.playTimeMillis()/1000; }

    private long elapsedActiveMillis() {
        synchronized (clockLock) {
            long activeMillis = paused ? 0 : SystemClock.elapsedRealtime() - resumedAt;
            return elapsedPlayMillis + activeMillis;
        }
    }
}
