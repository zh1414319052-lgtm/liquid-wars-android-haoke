// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import android.app.Activity;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.Gravity;
import android.widget.TextView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.WindowManager;
import android.widget.FrameLayout;
import androidx.activity.OnBackPressedCallback;
import com.xenris.liquidwarsos.BuildConfig;
import com.xenris.liquidwarsos.GameWindow;
import com.xenris.liquidwarsos.NativeInterface;
import com.xenris.liquidwarsos.net.FleetSession;
import com.xenris.liquidwarsos.R;
import org.godotengine.godot.Godot;
import org.godotengine.godot.GodotFragment;
import org.godotengine.godot.GodotHost;
import org.godotengine.godot.plugin.GodotPlugin;
import org.godotengine.godot.plugin.UsedByGodot;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Set;
import java.util.concurrent.atomic.AtomicBoolean;

/** Per-match process, the same isolation boundary as the older expedition.
 * Android owns lifecycle only. Rendering and input are in the Godot project.
 */
public final class FjordActivity extends LocalizedActivity implements GodotHost {
    private GodotFragment fragment;
    private FrameLayout veil;
    private volatile boolean closed=false,ready=false,active=false;
    private boolean openingClassics;
    private volatile FleetSession room;
    private int rejected;
    private final FleetSession.Machine machine=(ticks,inputs,check)->{
        long answer=NativeInterface.fjordFrame(ticks,inputs,check);
        if(answer<0)throw new IllegalStateException("Unexpected 3D frame");
        int failed=(int)(answer>>>32);
        if(failed!=0)rejected=failed;
        return (int)answer;
    };
    private void disconnectRoom(){
        FleetSession current=room;room=null;
        if(current!=null)current.close();
        rejected=0;
    }
    private static final boolean OFFICIAL=BuildConfig.SHOALS && !BuildConfig.DEBUG;
    private com.xenris.liquidwarsos.updates.MenuUpdateHost updates;
    private final AtomicBoolean wantsBack=new AtomicBoolean(false);
    private final AtomicBoolean lostFocus=new AtomicBoolean(false);
    /** This process has already run the engine once and cannot do so again. */
    private static boolean spent;
    private boolean started;
    private static final int LAST_CALL_MS=350;
    /** The instrumented window shares the test runner process instead. */
    private boolean ownProcess(){
        try{
            return (getPackageName()+":fjord").equals(
                    getPackageManager().getActivityInfo(getComponentName(),0).processName);
        }catch(android.content.pm.PackageManager.NameNotFoundException ignored){
            // If we cannot establish isolation, never end an unknown process.
            return false;
        }
    }
    @Override public void onCreate(Bundle saved){
        super.onCreate(null);
        if(spent&&ownProcess()){
            // Reopened while the last window is still closing.
            startActivity(new android.content.Intent(this,ReopenActivity.class)
                    .putExtra(ReopenActivity.PROCESS,android.os.Process.myPid()));
            finish();
            overridePendingTransition(0,0);
            return;
        }
        spent=started=true;
        if(OFFICIAL){
            updates=new com.xenris.liquidwarsos.updates.MenuUpdateHost(this,true);
            updates.setBlocked(true);
        }
        GameWindow.apply(this);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        FrameLayout root=new FrameLayout(this);
        root.setId(R.id.mySurfaceView);root.setBackgroundColor(0xff071e30);setContentView(root);
        final boolean en=!com.xenris.liquidwarsos.BattleText.isChinese(
                android.content.res.Resources.getSystem().getConfiguration().getLocales());
        veil=arrival(en);
        addContentView(veil,new FrameLayout.LayoutParams(-1,-1));
        NativeInterface.init(getAssets());
        fragment=new GodotFragment();
        getSupportFragmentManager().beginTransaction().replace(R.id.mySurfaceView,fragment,"fjord").commitNow();
        getOnBackPressedDispatcher().addCallback(this,new OnBackPressedCallback(true){
            @Override public void handleOnBackPressed(){back();}
        });
        root.postDelayed(()->{
            if(!ready&&!closed&&!isFinishing()&&active){
                android.widget.Toast.makeText(this,R.string.fjord_unavailable,android.widget.Toast.LENGTH_LONG).show();
                finish();
            }
        },45000);
    }
    private FrameLayout arrival(boolean en){
        FrameLayout cover=new FrameLayout(this);
        cover.setBackgroundColor(0xff071e30);
        cover.setClickable(true);
        ImageView view=new ImageView(this);
        view.setScaleType(ImageView.ScaleType.CENTER_CROP);
        view.setImageResource(R.drawable.fjord_hero);
        view.setForeground(new GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT,
            new int[]{0xf8031523,0xc4082338,0x22082231}));
        cover.addView(view,new FrameLayout.LayoutParams(-1,-1));
        LinearLayout caption=new LinearLayout(this);
        caption.setOrientation(LinearLayout.VERTICAL);
        int width=getResources().getDisplayMetrics().widthPixels;
        int height=getResources().getDisplayMetrics().heightPixels;
        float em=Math.min(width/48f,height/21f);
        String[] lines={en?"2 – 6   TEAMS    /    50   MAPS":"2～6 方混战    /    50 张地图",
            en?"Liquid Wars 3D":"液态战争 3D",en?"Gathering the drops…":"正在汇聚液滴…"};
        for(int i=0;i<3;i++){
            TextView label=new TextView(this);
            label.setIncludeFontPadding(false);
            label.setText(lines[i]);
            label.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,em*(i==1?1.92f:i==0?.54f:.66f));
            label.setTypeface(Typeface.DEFAULT,i<2?Typeface.BOLD:Typeface.NORMAL);
            label.setTextColor(i==1?0xfff5faff:i==0?0xffffcd81:0xffbcdde8);
            label.setLetterSpacing(i==0?.08f:.015f);
            label.setPadding(0,i==0?0:(int)(em*.48f),0,0);
            caption.addView(label);
        }
        FrameLayout.LayoutParams placement=new FrameLayout.LayoutParams(-2,-2,Gravity.START|Gravity.CENTER_VERTICAL);
        placement.setMarginStart(Math.round(width*.076f));
        cover.addView(caption,placement);
        return cover;
    }
    private void back(){ if(!ready)finish();else wantsBack.set(true); }
    @Override public boolean dispatchKeyEvent(KeyEvent e){
        if(e.getKeyCode()==KeyEvent.KEYCODE_BACK){
            if(e.getAction()==KeyEvent.ACTION_DOWN&&e.getRepeatCount()==0)back();
            return true;
        }
        return super.dispatchKeyEvent(e);
    }
    @Override public void onWindowFocusChanged(boolean focused){
        super.onWindowFocusChanged(focused);
        if(focused)GameWindow.apply(this);
        else if(ready)lostFocus.set(true);
        if(updates!=null)updates.focus(focused);
    }
    @Override public void onPause(){if(updates!=null)updates.pause();active=false;if(ready)lostFocus.set(true);super.onPause();}
    @Override public void onResume(){super.onResume();active=true;openingClassics=false;GameWindow.apply(this);if(updates!=null)updates.resume();}
    @Override public Activity getActivity(){return this;}
    @Override public Godot getGodot(){return fragment==null?null:fragment.getGodot();}
    @Override public List<String> getCommandLine(){
        return Arrays.asList("--main-pack","res://fjord.pck","--rendering-method","gl_compatibility","--rendering-driver","opengl3","--xr-mode","off");
    }
    @Override public Set<GodotPlugin> getHostPlugins(Godot godot){return Collections.singleton(new Link(godot));}
    @Override public void onGodotForceQuit(Godot godot){runOnUiThread(this::finish);}
    @Override public void onDestroy(){
        closed=true;
        disconnectRoom();
        if(updates!=null)updates.close();
        super.onDestroy();
        if(!started)return;
        NativeInterface.fjordStop();
        NativeInterface.uninit();
        // A second Godot runtime needs a fresh process. Wait a moment first, so
        // a window that is already on its way here can move to a new one.
        if(ownProcess())new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(
                ()->android.os.Process.killProcess(android.os.Process.myPid()),LAST_CALL_MS);
    }
    public final class Link extends GodotPlugin {
        
        Link(Godot godot){super(godot);}
        @Override public String getPluginName(){return "FjordCore";}
        @UsedByGodot public int screenState(){
            if(lostFocus.getAndSet(false)||!active)return 2;
            return wantsBack.getAndSet(false)?1:0;
        }
        @UsedByGodot public boolean standalone(){return BuildConfig.SHOALS;}
        @UsedByGodot public boolean isOfficialBuild(){return OFFICIAL;}
        // Only the unoccluded home route is eligible. Any other route
        // invalidates the pending request and its presentation generation.
        @UsedByGodot public void setHomeVisible(boolean visible){
            if(!OFFICIAL)return;
            runOnUiThread(()->{if(!closed && updates!=null)updates.setBlocked(!visible);});
        }
        @UsedByGodot public void about(){
            if(!OFFICIAL)return;
            runOnUiThread(()->{
                if(closed||!active||openingClassics||isFinishing()||isDestroyed())return;
                openingClassics=true;
                startActivity(new android.content.Intent(FjordActivity.this,AtlasAboutActivity.class));
            });
        }
        @UsedByGodot public void legacyMode(int mode){
            if(mode!=1&&mode!=2)return;
            runOnUiThread(()->{
                if(closed||!active||openingClassics||isFinishing()||isDestroyed())return;
                openingClassics=true;
                if(mode==1){
                    if(updates!=null)updates.setBlocked(true);
                    ExpeditionSetup.show(FjordActivity.this,()->{
                        openingClassics=false;
                        if(!closed&&updates!=null)updates.setBlocked(false);
                    });
                }else{
                    startActivity(new android.content.Intent(FjordActivity.this,SinglePlayerGameSetupActivity.class)
                        .putExtra("presetOperationsMode",1));
                }
            });
        }
        @UsedByGodot public void classics(){
            runOnUiThread(()->{
                if(closed||!active||openingClassics||isFinishing()||isDestroyed())return;
                openingClassics=true;
                startActivity(com.xenris.liquidwarsos.ClassicPair.setup(FjordActivity.this));
            });
        }
        @UsedByGodot public void multiplayer(boolean bt,int map,int teams,int difficulty,int rules){
            runOnUiThread(()->{
                if(closed||!active||openingClassics||isFinishing()||isDestroyed()||room!=null)return;
                openingClassics=true;
                int seed=java.util.concurrent.ThreadLocalRandom.current().nextInt(1<<30);
                FleetSession.Setup config=new FleetSession.Setup(map,teams,difficulty,seed,rules);
                startActivity(new android.content.Intent(FjordActivity.this,bt?
                        BluetoothMenuActivity.class:MultiplayerMenuActivity.class)
                        .putExtra(FleetRoomActivity.SETUP,config.pack()));
            });
        }
        @UsedByGodot public int[] takeRoom(){
            if(closed||!active||room!=null)return new int[0];
            FleetSession next=FleetRoomActivity.take();
            if(next==null)return new int[0];
            int[] params=next.settings();
            if(params.length!=8){next.close();return new int[]{-1};}
            room=next;rejected=0;
            wantsBack.set(false);
            return params;
        }
        @UsedByGodot public boolean roomLoaded(int mask,int seat){
            FleetSession current=room;
            if(current==null||current.phase()!=FleetSession.LOADING)return false;
            long initial=NativeInterface.fjordSeats(mask,seat);
            if(initial<0)return false;
            current.loaded((int)initial);
            return true;
        }
        @UsedByGodot public int roomState(){
            FleetSession current=room;
            if(current==null)return -1;
            if(current.phase()==FleetSession.CLOSED)return -Math.max(1,current.error());
            if(current.phase()!=FleetSession.LIVE)return 0;
            int code=1|(current.takeDeparted()<<1)|(rejected<<8);
            rejected=0;return code;
        }
        @UsedByGodot public void finishRoom(){
            FleetSession current=room;
            if(current!=null)current.complete();
        }
        @UsedByGodot public void leaveRoom(){disconnectRoom();}
        @UsedByGodot public boolean english(){
            return !com.xenris.liquidwarsos.BattleText.isChinese(android.content.res.Resources.getSystem().getConfiguration().getLocales());
        }
        @UsedByGodot public boolean bay(int number,int teams,int level,int seed,int seat,boolean practice){
            if(closed)return false;
            return ready=NativeInterface.fjordBay(number,teams,level,seed,seat,practice);
        }
        @UsedByGodot public int helm(int kind,int a,int b,int c){
            if(closed)return -1;
            FleetSession current=room;
            // Probing terrain is a local read. Only accepted player commands
            // enter a shared frame. No client advances its own clock.
            if(current!=null&&kind!=12)return current.issue(kind,a,b,c)?1:-1;
            return NativeInterface.fjordHelm(kind,a,b,c);
        }
        @UsedByGodot public int[] tide(int ticks){
            FleetSession current=room;
            if(current!=null){
                if(active&&!closed&&ticks>0)current.advance(ticks,machine);
                return NativeInterface.fjordTide(0);
            }
            return NativeInterface.fjordTide(closed||!active?0:ticks);
        }
        @UsedByGodot public int[] lane(int group){return NativeInterface.fjordLane(group);}
        @UsedByGodot public byte[] ocean(){return NativeInterface.fjordOcean();}
        @UsedByGodot public void harbor(){NativeInterface.fjordStop();}
        @UsedByGodot public void extras(){
            runOnUiThread(()->{
                if(closed||!active||openingClassics||isFinishing()||isDestroyed())return;
                openingClassics=true;
                startActivity(new android.content.Intent(FjordActivity.this,MainMenuActivity.class)
                        .addFlags(android.content.Intent.FLAG_ACTIVITY_REORDER_TO_FRONT));
            });
        }
        @UsedByGodot public void leave(){runOnUiThread(FjordActivity.this::finish);}
        @UsedByGodot public void revealed(){
            ready=true;
            runOnUiThread(()->{
                if(closed||veil==null)return;
                FrameLayout label=veil;veil=null;
                label.setClickable(false);
                label.animate().alpha(0f).setDuration(140).withEndAction(()->{
                    if(label.getParent() instanceof android.view.ViewGroup)
                        ((android.view.ViewGroup)label.getParent()).removeView(label);
                }).start();
            });
        }
        @UsedByGodot public int compareView(){
            if(BuildConfig.DEBUG){
                if(new java.io.File(getCacheDir(),"fjord-detail").isFile())return 2;
                if(new java.io.File(getCacheDir(),"fjord-cover").isFile())return 3;
                if(new java.io.File(getCacheDir(),"fjord-full").isFile())return 1;
            }
            return 0;
        }
    }
}
