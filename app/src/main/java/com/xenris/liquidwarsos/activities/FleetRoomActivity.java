// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import android.app.Activity;
import android.bluetooth.BluetoothAdapter;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.WindowManager;
import android.widget.*;
import com.xenris.liquidwarsos.R;
import com.xenris.liquidwarsos.net.*;
import com.xenris.liquidwarsos.server.*;
import java.io.*;
import java.net.*;
import java.util.Enumeration;
import java.util.concurrent.atomic.AtomicReference;
import static com.xenris.liquidwarsos.BattleText.t;

/** An in-process handoff keeps the authenticated RFCOMM or TCP connection alive
 * when returning from the waiting room to the existing Godot window. */
public final class FleetRoomActivity extends LocalizedActivity {
    static final String SETUP="map_setup_3d";
    private static final String ADDRESS="host_address";
    private static final AtomicReference<FleetSession> handoff=new AtomicReference<>();
    private final Handler ui=new Handler(Looper.getMainLooper());
    private FleetSession room;
    private boolean bluetooth,hosting,published,returning,foreground;
    private NsdRoomDiscovery.Publisher nsd;
    private LegacyLanDiscovery.Publisher udp;
    private AtlasLobby skin;
    private TextView connection,state;
    private Button play,visibility;
    private int shownMap=-1,lastStatus=-1;
    private String address;
    private final Runnable update=this::refresh;

    static FleetSession take(){return handoff.getAndSet(null);}
    static boolean enabled(Activity a){return a.getIntent().hasExtra(SETUP);}
    static Intent pass(Activity a,Intent next){
        if(enabled(a))next.putExtra(SETUP,a.getIntent().getIntArrayExtra(SETUP));
        return next;
    }
    static void open(Activity a,boolean bluetooth,String ip){
        Intent intent=pass(a,new Intent(a,FleetRoomActivity.class));
        intent.putExtra(BluetoothTransport.EXTRA_MODE,bluetooth);
        if(ip!=null)intent.putExtra(ADDRESS,ip);
        a.startActivity(intent);
    }
    private static String name(Activity context,int map){
        return context.getResources().getStringArray(R.array.atlas_maps)[map-1];
    }

    @Override public void onCreate(Bundle saved){
        super.onCreate(saved);
        if(saved!=null||!enabled(this)){finish();return;}
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        bluetooth=getIntent().getBooleanExtra(BluetoothTransport.EXTRA_MODE,false);
        address=getIntent().getStringExtra(ADDRESS);
        hosting=address==null;
        render();
        try{
            BluetoothAdapter adapter=bluetooth?BluetoothAccess.adapter(this):null;
            if(hosting){
                int[] opts=getIntent().getIntArrayExtra(SETUP);
                FleetSession.Setup setup=new FleetSession.Setup(opts[0],opts[1],opts[2],opts[3],opts[4]);
                room=FleetSession.host(setup,bluetooth?BluetoothTransport.listen(adapter,true):
                        TcpTransport.listen(FleetSession.PORT),bluetooth);
            }else{
                room=FleetSession.join(bluetooth?new BluetoothTransport.Connector(adapter,address,true):
                        new TcpTransport.Connector(address,FleetSession.PORT),bluetooth);
            }
        }catch(RuntimeException unavailable){
            state.setText(t("无法连接，请返回后重试","Connection unavailable. Go back and retry."));
        }
    }

    private void render(){
        skin=new AtlasLobby(this);
        skin.waiting(bluetooth,hosting,this::makeVisible,this::confirm);
        play=skin.play;visibility=skin.visibility;
        state=skin.state;connection=skin.connection;
    }
    private void confirm(){
        if(room==null)return;
        if(hosting)room.launchGame();
        else room.ready((room.ready()&(1<<room.player()))==0);
        play.setEnabled(false);
        lastStatus=-1;
    }

    private String localIp(){
        String wifi=NetInfo.getIPAddress(this);
        if(wifi!=null&&!wifi.equals("0.0.0.0"))return wifi;
        try{
            Enumeration<NetworkInterface> nets=NetworkInterface.getNetworkInterfaces();
            while(nets!=null&&nets.hasMoreElements()){
                NetworkInterface e=nets.nextElement();
                if(e.isLoopback()||!e.isUp()||e.isPointToPoint())continue;
                for(InterfaceAddress item:e.getInterfaceAddresses()){
                    InetAddress ip=item.getAddress();
                    if(ip instanceof Inet4Address&&!ip.isLinkLocalAddress())return ip.getHostAddress();
                }
            }
        }catch(Exception ignored){}
        return t("等待网络连接","Check network");
    }
    private void publish(){
        published=true;
        if(bluetooth)return;
        String roomName="3D · "+name(this,room.setup().map)+" · "+room.setup().teams+t(" 方"," teams");
        nsd=new NsdRoomDiscovery.Publisher(this,FleetSession.PORT,roomName,true);
        try{udp=new LegacyLanDiscovery.Publisher(FleetSession.PORT+1,roomName);}
        catch(IOException|RuntimeException ignored){} // Manual entry and DNS-SD remain independent.
    }
    private void unpublish(){
        if(udp!=null)udp.close();
        if(nsd!=null)nsd.close();
        nsd=null;udp=null;published=false;
    }
    private void makeVisible(){
        if(!bluetooth||room==null||room.phase()!=FleetSession.WAITING)return;
        try{
            Intent request=new Intent(BluetoothAdapter.ACTION_REQUEST_DISCOVERABLE);
            request.putExtra(BluetoothAdapter.EXTRA_DISCOVERABLE_DURATION,120);
            startActivity(request);
        }catch(RuntimeException unavailable){Toast.makeText(this,R.string.bt_permission_denied,Toast.LENGTH_LONG).show();}
    }
    private void showArena(FleetSession.Setup s){
        shownMap=s.map;
        skin.map(s);
        connection.setText(bluetooth?t("请在系统弹窗中确认配对","Confirm pairing on both devices"):
                (hosting?t("本机 IP   ","Host IP   ")+localIp():t("房主 IP   ","Host IP   ")+address));
    }

    private String problem(int reason){
        switch(reason){
            case FleetSession.FULL:return t("房间已满或已经开局，请换个房间","Room full or already playing. Try another room.");
            case FleetSession.VERSION:case FleetSession.DESYNC:return t("游戏版本不一致，请安装相同版本后重试","Game versions differ. Install the same version.");
            case FleetSession.TIMEOUT:return t("连接超时，请检查连接后重试","Connection timed out. Check the link and retry.");
            case FleetSession.LOST:return t("房主已离开或连接中断","The host left or the connection was lost.");
            default:return bluetooth?t("请确认蓝牙已开启、完成配对并进入同一模式","Check pairing and the room mode."):
                    t("请确认连接同一局域网，并选择相同模式","Use the same LAN and room mode.");
        }
    }
    private void refresh(){
        if(!foreground||returning||room==null||isFinishing())return;
        int phase=room.phase(),mask=room.players(),ready=room.ready();
        if(phase==FleetSession.CLOSED){
            unpublish();
            play.setEnabled(false);visibility.setEnabled(false);
            state.setText(problem(room.error()));state.setTextColor(AtlasArt.DANGER);
            if(shownMap<0)connection.setText(t("连接未建立","Not connected"));
            return;
        }
        if(phase==FleetSession.LOADING){
            returning=true;unpublish();
            FleetSession stale=handoff.getAndSet(room);
            if(stale!=null)stale.close();
            try{
                startActivity(new Intent(this,FjordActivity.class).addFlags(
                        Intent.FLAG_ACTIVITY_CLEAR_TOP|Intent.FLAG_ACTIVITY_SINGLE_TOP));
                finish();
            }catch(RuntimeException failure){
                handoff.compareAndSet(room,null);room.close();returning=false;finish();
            }
            return;
        }
        if(phase==FleetSession.WAITING&&hosting&&!published)publish();
        FleetSession.Setup s=room.setup();
        int status=(phase<<16)|(mask<<8)|ready;
        if(s!=null&&shownMap!=s.map)showArena(s);
        if(phase==FleetSession.WAITING&&status!=lastStatus&&s!=null){
            int own=room.player();
            lastStatus=status;
            skin.seats(s.teams,own,mask,ready);
            boolean mine=(ready&(1<<own))!=0;
            if(!hosting)play.setText(mine?t("取消准备","Unready"):t("准备","Ready"));
            play.setEnabled(hosting?mask!=1&&mask==ready:(mask&(1<<own))!=0);
            state.setText(hosting?(mask==1?t("等待好友加入，至少两名玩家可开局","Waiting for a second player."):
                    mask==ready?t("全员就绪，可以开始对战","All players ready."):t("等待其他玩家准备","Waiting for all players.")):
                    mine?t("已准备，等待房主开始","Ready. Waiting for host."):t("确认地图和规则后，点击准备","Review the map and tap Ready."));
        }
        ui.postDelayed(update,160);
    }
    @Override public void onResume(){super.onResume();foreground=true;refresh();}
    @Override public void onPause(){foreground=false;ui.removeCallbacks(update);super.onPause();}
    @Override public void onDestroy(){
        ui.removeCallbacksAndMessages(null);unpublish();
        if(!returning&&room!=null)room.close();
        super.onDestroy();
    }
}
