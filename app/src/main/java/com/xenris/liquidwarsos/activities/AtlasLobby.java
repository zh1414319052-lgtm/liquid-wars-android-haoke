// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import android.app.Activity;
import android.app.Dialog;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.ColorDrawable;
import android.os.Build;
import android.text.TextUtils;
import android.util.DisplayMetrics;
import android.util.TypedValue;
import android.view.*;
import android.widget.*;
import com.xenris.liquidwarsos.*;
import com.xenris.liquidwarsos.net.FleetSession;
import java.util.Locale;
import java.util.concurrent.ThreadLocalRandom;
import static com.xenris.liquidwarsos.activities.AtlasArt.*;
import static com.xenris.liquidwarsos.BattleText.t;

/** Native companion to the Godot HUD. Android still owns the hardware and connection views. */
final class AtlasLobby {
    final Activity a;
    final float u;
    final Typeface strong,normal;
    final LinearLayout root,top,left,right;
    private final boolean narrow;
    private static final int FILL=-1,WRAP=-2;
    private static final String PREVIOUS="previous_atlas";
    private TextView arenaTitle,meta,details,number;
    private LinearLayout colors;
    private Preview preview;
    private TextView[] players,labels;
    private LinearLayout[] roster;
    TextView state,connection,count;
    Button play,visibility;
    private final int[] tones={SKY,PINK,GOLD,0xff63edc1,0xffc59cff,0xffceff73};

    AtlasLobby(Activity ctx){
        a=ctx;
        DisplayMetrics dm=a.getResources().getDisplayMetrics();
        u=Math.max(.36f,Math.min(dm.heightPixels/720f,dm.widthPixels/1270f));
        narrow=dm.widthPixels/u<1430;
        strong=font("FjordSC740","NotoSansSC-Lobby600");
        normal=font("FjordSC450","NotoSansSC-Lobby400");
        root=layout(false);root.setId(R.id.ui_root);
        root.setBackground(new Backdrop(a));
        int x=px(narrow?35:62);
        root.setPadding(x,px(23),x,px(36));
        top=layout(true);root.addView(top,new LinearLayout.LayoutParams(FILL,px(72)));
        LinearLayout columns=layout(true);
        LinearLayout.LayoutParams body=new LinearLayout.LayoutParams(FILL,0,1);
        body.topMargin=px(27);root.addView(columns,body);
        left=layout(false);right=layout(false);
        columns.addView(left,new LinearLayout.LayoutParams(0,FILL,1));
        gap(columns,narrow?36:62);
        columns.addView(right,new LinearLayout.LayoutParams(0,FILL,1.03f));
    }
    private Typeface font(String preferred,String fallback){
        try{return Typeface.createFromAsset(a.getAssets(),"fonts/"+preferred+".ttf");}
        catch(RuntimeException absent){return Typeface.createFromAsset(a.getAssets(),"fonts/"+fallback+".ttf");}
    }
    int px(float size){return Math.max(1,Math.round(size*u));}
    private LinearLayout layout(boolean across){
        LinearLayout l=new LinearLayout(a);l.setOrientation(across?LinearLayout.HORIZONTAL:LinearLayout.VERTICAL);
        l.setGravity(across?Gravity.CENTER_VERTICAL:Gravity.START);return l;
    }
    private void gap(LinearLayout l,float amount){
        boolean row=l.getOrientation()==LinearLayout.HORIZONTAL;
        l.addView(new Space(a),new LinearLayout.LayoutParams(row?px(amount):1,row?1:px(amount)));
    }
    private void fixed(LinearLayout parent,View child,int height){
        parent.addView(child,new LinearLayout.LayoutParams(FILL,px(height)));
    }
    private void flex(LinearLayout parent,View child){
        boolean row=parent.getOrientation()==LinearLayout.HORIZONTAL;
        parent.addView(child,new LinearLayout.LayoutParams(row?0:FILL,row?FILL:0,1));
    }
    private void wide(LinearLayout parent,View child,int width){
        parent.addView(child,new LinearLayout.LayoutParams(px(width),FILL));
    }
    private void size(TextView v,float size,int lines){
        v.setSingleLine(lines==1);
        v.setMaxLines(lines);
        v.setEllipsize(TextUtils.TruncateAt.END);
        v.setIncludeFontPadding(false);
        v.setTextSize(TypedValue.COMPLEX_UNIT_PX,px(size));
        if(lines>1)v.setLineSpacing(0,1.12f);
        v.setAutoSizeTextTypeUniformWithConfiguration(px(Math.min(16,size*.77f)),px(size),Math.max(1,px(1)),TypedValue.COMPLEX_UNIT_PX);
    }
    private TextView label(String title,int pt,int color,boolean bold){
        TextView l=new TextView(a);l.setText(title);l.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        l.setTypeface(bold?strong:normal);l.setTextColor(color);size(l,pt,1);return l;
    }
    private void mark(TextView text,int icon,int color,int scale){
        text.setCompoundDrawables(new Glyph(icon,color,px(scale)),null,null,null);
        text.setCompoundDrawablePadding(px(12));
    }
    private Button button(String title,int icon,int style,int pt,Runnable action){
        int color=style==PRIMARY?NAVY:style==ACTIVE?SKY:style==AMBER?GOLD:INK;
        Button b=new Button(a);
        b.setAllCaps(false);b.setStateListAnimator(null);b.setElevation(0);
        b.setBackgroundTintList(null);b.setBackground(new Plate(u,style));b.setMinimumHeight(0);b.setMinimumWidth(0);
        b.setMinHeight(0);b.setMinWidth(0);b.setGravity(Gravity.CENTER);b.setTypeface(strong);
        b.setTextColor(new ColorStateList(new int[][]{new int[]{-android.R.attr.state_enabled},new int[]{}},
                new int[]{0xff98b7d3,color}));b.setText(title);
        size(b,pt,1);int pad=px(style==PLAIN?8:18);
        b.setPadding(pad,0,pad,style==PRIMARY?px(5):0);
        if(icon!=0){
            if(title.isEmpty()){
                b.setForeground(new Glyph(icon,color,px(30)));
                b.setForegroundGravity(Gravity.CENTER);
            }else{
                mark(b,icon,style==PRIMARY?NAVY:style==AMBER?GOLD:SKY,pt+6);
                b.setPadding(pad,0,pad+px(13),style==PRIMARY?px(5):0);
            }
        }
        b.setOnClickListener(v->action.run());return b;
    }
    private void header(String title,String badge){
        Button back=button("",BACK,ROUND,22,a::finish);
        back.setContentDescription(t("返回","Back"));wide(top,back,72);gap(top,17);
        TextView heading=label(title,36,INK,true);
        heading.setShadowLayer(px(1),0,px(3),0xff114080);
        top.addView(heading,new LinearLayout.LayoutParams(WRAP,FILL));
        gap(top,17);
        TextView tag=label(badge,22,GOLD,true);
        flex(top,tag);
    }
    private void title(LinearLayout p,String title,int icon,View action){
        LinearLayout row=layout(true);
        TextView h=label(title,29,INK,true);mark(h,icon,SKY,32);flex(row,h);
        if(action!=null)wide(row,action,narrow?182:219);
        fixed(p,row,60);
        View v=new View(a);v.setBackgroundColor(0x695677aa);fixed(p,v,1);
    }
    private void cover(LinearLayout parent){
        FrameLayout cell=new FrameLayout(a);flex(parent,cell);
        preview=new Preview(a,u);cell.addView(preview,new FrameLayout.LayoutParams(FILL,FILL));
        LinearLayout badges=layout(true);
        FrameLayout.LayoutParams b=new FrameLayout.LayoutParams(FILL,px(53),Gravity.TOP);
        b.setMargins(px(24),px(23),px(23),0);
        cell.addView(badges,b);
        number=label("",21,INK,true);number.setGravity(Gravity.CENTER);
        number.setBackground(new Plate(u,BASE));mark(number,FLAG,GOLD,23);
        number.setPadding(px(17),0,px(20),0);
        badges.addView(number,new LinearLayout.LayoutParams(WRAP,FILL));
        flex(badges,new Space(a));
        colors=layout(true);badges.addView(colors,new LinearLayout.LayoutParams(WRAP,FILL));
        LinearLayout caption=layout(false);
        FrameLayout.LayoutParams c=new FrameLayout.LayoutParams(FILL,px(113),Gravity.BOTTOM);
        c.setMargins(px(30),0,px(26),px(23));cell.addView(caption,c);
        arenaTitle=label(t("正在连接…","Connecting…"),43,INK,true);
        arenaTitle.setShadowLayer(px(4),0,px(3),0xff082045);
        fixed(caption,arenaTitle,67);
        meta=label("",23,0xffc5e6ff,true);fixed(caption,meta,45);
        details=label("",20,MUTED,false);fixed(parent,details,68);
    }
    void map(FleetSession.Setup s){
        int id=s.map,num=s.teams;
        int time=new int[]{120,30,60,180,300,600,0}[s.rules/100%10];
        int units=new int[]{1000,100,200,400,800,1500,2000,3000,4500}[s.rules/10%10];
        String duration=time==0?t("不限时","Unlimited"):String.format(Locale.ROOT,"%02d:%02d",time/60,time%60);
        number.setText(String.format(Locale.ROOT,t("地图  %02d","MAP  %02d"),id));
        preview.arena(id);
        arenaTitle.setText(a.getResources().getStringArray(R.array.atlas_maps)[id-1]);
        meta.setText(num+t(" 方"," teams")+"    ·    "+units+t(" 颗 / 方"," per team")+"    ·    "+duration);
        int opts=s.rules/1000;
        String power=(opts&2)!=0?t("道具关闭","Items off"):(opts&4)!=0?t("平衡竞技","Balanced"):t("标准道具","Standard");
        String trap=(opts&1)==0?t("机关开启","Traps on"):t("机关关闭","Traps off");
        String level=new String[]{t("新手","Novice"),t("标准","Normal"),t("困难","Hard"),t("宗师","Master")}[Math.max(0,Math.min(3,s.level))];
        StringBuilder extra=new StringBuilder();
        if((opts&8)!=0)extra.append(t(" · 擒王"," · King"));
        if((opts&16)!=0)extra.append(t(" · 基因"," · Gene"));
        if((opts&32)!=0)extra.append(t(" · 迷雾"," · Fog"));
        if((opts&64)!=0)extra.append(t(" · 缩圈"," · Storm"));
        if((opts&128)!=0)extra.append(t(" · 结盟"," · Ally"));
        if((opts&512)!=0)extra.append(t(" · 据点"," · Conquest"));
        details.setText(power+" / "+trap+" / "+level+" AI"+extra);
        mark(details,STAR,GOLD,24);colors.removeAllViews();
        colors.setPadding(px(11),0,px(11),0);colors.setBackground(new Plate(u,BASE));
        for(int i=0;i<num;i++)wide(colors,new TeamDot(a,i),29);
    }
    private void classicCover(boolean bt){
        preview.arena(0);number.setText(t("经典地图","CLASSIC"));
        arenaTitle.setText(t("经典对战","Classic battle"));
        meta.setText(t("经典吞噬    /    据点争夺","Classic    /    Conquest"));
        details.setText(bt?t("双人蓝牙联机，其他阵营由电脑补位","Two devices. AI fills the remaining teams."):
                t("最多 6 名玩家，房主可在建房后设置地图","Up to 6 players. Pick a map in the room."));
        mark(details,TEAM_ICON,GOLD,25);
    }
    private void route(boolean bt,boolean atlas){
        int[] saved=a.getIntent().getIntArrayExtra(FleetRoomActivity.SETUP);
        if(saved==null)saved=a.getIntent().getIntArrayExtra(PREVIOUS);
        if(saved==null)saved=new int[]{50,2,1,ThreadLocalRandom.current().nextInt(1<<30),0};
        Intent next=new Intent(a,bt?BluetoothMenuActivity.class:MultiplayerMenuActivity.class);
        next.putExtra(atlas?FleetRoomActivity.SETUP:PREVIOUS,saved);
        a.startActivity(next);
        // Only the current transport owns a scanner. Back returns to the originating game menu.
        a.finish();
    }
    void browser(boolean bt){
        boolean atlas=FleetRoomActivity.enabled(a);
        MultiplayerMenuActivity lan=bt?null:(MultiplayerMenuActivity)a;
        BluetoothMenuActivity radio=bt?(BluetoothMenuActivity)a:null;
        header(t("联机对战","Multiplayer"),atlas?"3D":t("经典","Classic"));
        Button wifi=button(t("局域网","LAN"),WIFI,bt?BASE:ACTIVE,23,
                ()->{if(bt)route(false,atlas);else lan.refreshRooms(null);});
        Button bluetooth=button(t("蓝牙","Bluetooth"),BT,bt?ACTIVE:BASE,23,
                ()->{if(!bt)route(true,atlas);else radio.refreshPaired(null);});
        wifi.setSelected(!bt);bluetooth.setSelected(bt);
        wide(top,wifi,narrow?160:184);gap(top,12);wide(top,bluetooth,narrow?171:195);gap(top,narrow?24:47);
        Button other=button(atlas?t("经典联机","Classic"):t("3D 联机","3D play"),HALL,AMBER,22,()->route(bt,!atlas));
        other.setId(R.id.wire_classic);wide(top,other,narrow?187:220);
        cover(left);
        if(atlas){
            int[] s=a.getIntent().getIntArrayExtra(FleetRoomActivity.SETUP);
            map(new FleetSession.Setup(s[0],s[1],s[2],s[3],s[4]));
        }else classicCover(bt);
        Button host=button(bt?t("创建蓝牙房间","Host Bluetooth room"):t("创建房间","Create room"),ADD,PRIMARY,30,
                ()->{if(bt)radio.createBluetoothRoom(null);else lan.startNewGame(null);});
        host.setId(R.id.wire_make);fixed(left,host,84);

        Button refresh=button(bt?t("刷新已配对","Paired devices"):t("刷新房间","Refresh"),REFRESH,PLAIN,21,
                ()->{if(bt)radio.refreshPaired(null);else lan.refreshRooms(null);});
        title(right,bt?t("附近设备","Nearby devices"):t("附近房间","Nearby rooms"),bt?BT:WIFI,refresh);
        FrameLayout results=new FrameLayout(a);flex(right,results);
        ListView list=new ListView(a);
        list.setId(bt?R.id.bt_devices:R.id.lan_rooms);
        list.setCacheColorHint(Color.TRANSPARENT);list.setDivider(new ColorDrawable(Color.TRANSPARENT));
        list.setDividerHeight(px(10));list.setSelector(new Plate(u,ACTIVE));list.setClipToPadding(false);
        list.setPadding(0,px(12),0,px(12));
        results.addView(list,new FrameLayout.LayoutParams(FILL,FILL));
        LinearLayout empty=layout(false);empty.setGravity(Gravity.CENTER);
        empty.setId(bt?R.id.bt_empty:R.id.lan_empty);results.addView(empty,new FrameLayout.LayoutParams(FILL,FILL));
        flex(empty,new Signal(a,bt?BT:WIFI));
        TextView status=label("",bt?20:23,bt?SKY:INK,!bt);
        status.setId(bt?R.id.bt_status:R.id.lan_status);status.setGravity(Gravity.CENTER);
        if(bt){
            TextView hint=label(t("选择已开房的手机","Select a hosting device"),23,INK,true);
            hint.setGravity(Gravity.CENTER);fixed(empty,hint,39);
            TextView sub=label(t("找不到时，先在系统蓝牙中配对。","If it is missing, pair it in Bluetooth settings."),19,MUTED,false);
            sub.setGravity(Gravity.CENTER);fixed(empty,sub,34);
            size(status,20,2);fixed(right,status,68);
            Button scan=button(t("查找附近手机","Find nearby devices"),SEARCH,ACTIVE,24,()->radio.scanDevices(null));
            fixed(right,scan,68);gap(right,12);
            LinearLayout extra=layout(true);fixed(right,extra,62);
            flex(extra,button(t("系统蓝牙设置","Bluetooth settings"),GEAR,BASE,20,()->radio.bluetoothSettings(null)));
            gap(extra,14);
            flex(extra,button(t("应用权限设置","App permissions"),SHIELD,BASE,20,()->radio.permissionSettings(null)));
        }else{
            status.setText(t("正在搜索房间…","Searching for rooms…"));
            size(status,23,2);fixed(empty,status,65);
            gap(empty,16);
            TextView hint=label(t("连接同一 Wi-Fi，点击房间加入对战。","Use the same Wi-Fi and tap a room to join."),20,MUTED,false);
            hint.setGravity(Gravity.CENTER);fixed(right,hint,63);
            fixed(right,button(t("手动输入 IP","Enter IP address"),JOIN,BASE,25,()->lan.manualConnect(null)),84);
        }
        a.setContentView(root);
    }
    View entry(boolean bt){
        LinearLayout cell=layout(true);
        cell.setLayoutParams(new AbsListView.LayoutParams(FILL,px(105)));
        cell.setGravity(Gravity.CENTER_VERTICAL);cell.setBackground(new Plate(u,BASE));
        cell.setPadding(px(22),0,px(22),0);
        ImageView icon=new ImageView(a);icon.setImageDrawable(new Glyph(bt?BT:WIFI,SKY,px(36)));
        icon.setScaleType(ImageView.ScaleType.CENTER);wide(cell,icon,45);gap(cell,18);
        LinearLayout copy=layout(false);copy.setGravity(Gravity.CENTER_VERTICAL);
        TextView one=label("",23,INK,true);one.setId(android.R.id.text1);fixed(copy,one,41);
        TextView two=label("",18,MUTED,false);two.setId(android.R.id.text2);fixed(copy,two,34);flex(cell,copy);
        ImageView next=new ImageView(a);next.setImageDrawable(new Glyph(ARROW,SKY,px(26)));
        next.setScaleType(ImageView.ScaleType.CENTER);wide(cell,next,46);return cell;
    }
    Dialog address(EditText input,Runnable accept){
        Dialog window=new Dialog(a);window.requestWindowFeature(Window.FEATURE_NO_TITLE);
        LinearLayout box=layout(false);box.setBackground(new Plate(u,BASE));
        box.setPadding(px(36),px(28),px(36),px(34));
        title(box,t("输入房主 IP","Host IP address"),WIFI,null);gap(box,26);
        input.setBackground(new Plate(u,ACTIVE));input.setTextColor(INK);input.setHintTextColor(0xff8aaad4);
        input.setTypeface(strong);input.setTextSize(TypedValue.COMPLEX_UNIT_PX,px(30));
        input.setGravity(Gravity.CENTER_VERTICAL);input.setPadding(px(22),0,px(22),0);
        input.setSelectAllOnFocus(true);input.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_DONE);
        input.setOnEditorActionListener((v,id,event)->{accept.run();return true;});
        fixed(box,input,81);gap(box,28);
        LinearLayout controls=layout(true);fixed(box,controls,75);
        flex(controls,button(t("取消","Cancel"),0,BASE,24,window::dismiss));gap(controls,18);
        flex(controls,button(t("连接","Connect"),JOIN,PRIMARY,25,accept));
        window.setContentView(box);
        Window w=window.getWindow();
        if(w!=null){
            w.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
            w.setDimAmount(.76f);w.setLayout(px(696),WRAP);
            w.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE|WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        }
        window.setCanceledOnTouchOutside(true);return window;
    }
    void waiting(boolean bt,boolean host,Runnable show,Runnable confirm){
        header(bt?t("蓝牙房间","Bluetooth room"):t("局域网房间","LAN room"),"3D");
        connection=label("",22,SKY,true);connection.setGravity(Gravity.END|Gravity.CENTER_VERTICAL);
        wide(top,connection,bt?(narrow?442:595):545);
        visibility=button(t("允许发现","Make visible"),BT,BASE,21,show);
        if(bt&&host){gap(top,26);wide(top,visibility,215);}
        cover(left);
        state=label(t("正在连接…","Connecting…"),23,SKY,true);
        size(state,23,2);state.setPadding(px(21),0,px(19),0);state.setBackground(new Plate(u,BASE));
        fixed(left,state,84);
        count=label("",23,SKY,true);count.setGravity(Gravity.END|Gravity.CENTER_VERTICAL);
        title(right,t("参战阵营","Players"),TEAM_ICON,count);
        LinearLayout slots=layout(false);slots.setGravity(Gravity.CENTER_VERTICAL);flex(right,slots);
        players=new TextView[6];labels=new TextView[6];roster=new LinearLayout[6];
        for(int i=0;i<6;i++){
            LinearLayout row=layout(true);roster[i]=row;
            row.setVisibility(View.GONE);
            row.setPadding(px(15),0,px(21),0);
            wide(row,new TeamDot(a,i),41);gap(row,14);
            TextView index=label("0"+(i+1),21,tones[i],true);wide(row,index,56);
            players[i]=label("",23,INK,true);flex(row,players[i]);
            labels[i]=label("",20,MUTED,true);labels[i].setGravity(Gravity.END|Gravity.CENTER_VERTICAL);
            wide(row,labels[i],narrow?185:224);
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(FILL,0,1);lp.bottomMargin=lp.topMargin=px(5);
            slots.addView(row,lp);
        }
        gap(right,12);
        play=button(host?t("开始对战","Start battle"):t("准备","Ready"),host?PLAY:CHECK,PRIMARY,29,confirm);
        play.setEnabled(false);fixed(right,play,84);
        a.setContentView(root);
    }
    void seats(int total,int own,int mask,int ready){
        int humans=Integer.bitCount(mask);
        count.setText(humans+"   /   "+total+t(" 人"," players"));
        for(int i=0;i<6;i++){
            LinearLayout row=roster[i];
            row.setVisibility(i<total?View.VISIBLE:View.GONE);
            if(i>=total)continue;
            boolean here=(mask&(1<<i))!=0,ok=(ready&(1<<i))!=0;
            String role=i==0?t("房主","Host"):here?t("玩家","Player"):t("空位","Open");
            players[i].setText(role+(own==i?t("   ·   你","   ·   You"):""));
            players[i].setTextColor(here?INK:MUTED);
            labels[i].setText(!here?t("电脑补位","AI if empty"):i==0?t("房主就绪","Host ready"):ok?t("已准备","Ready"):t("未准备","Not ready"));
            labels[i].setTextColor(!here?MUTED:ok?SKY:GOLD);
            row.setBackground(new Plate(u,own==i?ACTIVE:BASE));
        }
    }
    private Button action(String title,int id,int glyph,int style,Runnable click){
        Button b=button(title,glyph,style,style==PRIMARY?27:22,click);b.setId(id);return b;
    }
    private void pair(LinearLayout parent,View one,View two,int height){
        LinearLayout row=layout(true);
        if(height==0)flex(parent,row);else fixed(parent,row,height);
        flex(row,one);gap(row,16);flex(row,two);
    }
    void hall(MainMenuActivity host){
        header(t("经典大厅","Classic hall"),"v"+BuildConfig.VERSION_NAME);
        wide(top,action(a.getString(R.string.notes_entry),R.id.menu_notes,0,BASE,()->host.showReleaseNotes(null)),narrow?156:187);
        gap(top,12);
        wide(top,action(a.getString(R.string.how_to_play),R.id.menu_help,BOOK,BASE,()->host.instructions(null)),narrow?176:192);
        gap(top,12);
        wide(top,action(a.getString(R.string.support_game),R.id.support_game,STAR,AMBER,()->host.supportGame(null)),narrow?173:195);
        cover(left);preview.arena(0);
        number.setText("LIQUID  WARS");
        arenaTitle.setText(t("全境战役","Atlas"));
        meta.setText(t("50 张 3D 地图    /    2 到 6 方混战","50 3D maps    /    2 to 6 teams"));
        details.setVisibility(View.GONE);gap(left,17);
        fixed(left,action(t("进入全境战役","Enter Atlas"),R.id.menu_fjord,PLAY,PRIMARY,()->host.fjord(null)),81);
        gap(left,15);
        pair(left,action(t("经典 2D","Classic 2D"),R.id.menu_classics,HALL,AMBER,()->host.startActivity(ClassicPair.setup(host))),
                action(t("全部 59 张旧图","All 59 maps"),R.id.menu_single,MAP,BASE,()->host.singlePlayerMenu(null)),71);
        title(right,t("对战模式","Game modes"),FLAG,null);gap(right,17);
        pair(right,action(t("据点争夺","Conquest"),R.id.menu_conquest,FLAG,BASE,()->host.conquestMenu(null)),
                action(t("大地图模式","Large maps"),R.id.menu_large,MAP,BASE,()->host.largeMapMenu(null)),0);
        gap(right,14);
        fixed(right,action(t("经典 3D 远征","3D Expedition"),R.id.garden_trial,ANCHOR,AMBER,()->host.garden3DMenu(null)),83);
        gap(right,14);
        pair(right,action(t("观战 AI","Spectate AI"),R.id.menu_spectate,EYE,BASE,()->host.spectatorMenu(null)),
                action(t("道具沙盒","Try items"),R.id.menu_sandbox,LAB,BASE,()->TacticalModes.launchSandbox(host,0)),0);
        gap(right,23);title(right,t("经典联机","Classic multiplayer"),TEAM_ICON,null);gap(right,16);
        pair(right,action(t("Wi-Fi 联机","Wi-Fi"),R.id.menu_wifi,WIFI,ACTIVE,()->host.multiplayerMenu(null)),
                action(t("蓝牙联机","Bluetooth"),R.id.menu_bluetooth,BT,ACTIVE,()->host.bluetoothMenu(null)),71);
        host.setContentView(root);
    }
    private TextView value(int id){
        TextView text=label(a.getString(R.string.ui_pending),21,INK,true);
        text.setId(id);text.setPadding(px(19),0,px(19),0);text.setBackground(new Plate(u,BASE));return text;
    }
    private Spinner picker(int id,int prompt){
        Spinner s=new androidx.appcompat.widget.AppCompatSpinner(a,Spinner.MODE_DIALOG);
        s.setId(id);s.setPrompt(a.getString(prompt));s.setContentDescription(a.getString(prompt));
        s.setBackground(new Plate(u,BASE));s.setPadding(px(6),0,px(6),0);
        return s;
    }
    private void field(LinearLayout parent,int title,View widget){
        LinearLayout row=layout(true);
        TextView key=label(a.getString(title),20,MUTED,false);
        key.setLabelFor(widget.getId());wide(row,key,narrow?143:171);flex(row,widget);
        fixed(parent,row,64);gap(parent,10);
    }
    void original(boolean hosting){
        MultiplayerGameSetupActivity host=hosting?(MultiplayerGameSetupActivity)a:null;
        header(hosting?t("房间设置","Room settings"):t("等待开局","Waiting room"),t("经典联机","Classic"));
        if(hosting){
            TextView name=value(R.id.public_name_textview);
            name.setOnClickListener(host::changePublicName);mark(name,FLAG,GOLD,26);
            name.setContentDescription(t("点击修改房间名称","Tap to rename the room"));wide(top,name,narrow?367:467);
        }
        LinearLayout statusRow=layout(true);
        TextView status=label(a.getString(R.string.ui_pending),19,SKY,false);
        size(status,19,3);status.setId(hosting?R.id.multi_game_textview:R.id.client_game_textview);
        mark(status,TEAM_ICON,SKY,29);flex(statusRow,status);fixed(left,statusRow,94);gap(left,9);
        FrameLayout plate=new FrameLayout(a);plate.setBackground(new Plate(u,BASE));plate.setPadding(px(8),px(8),px(8),px(8));
        ImageView image=new ImageView(a);image.setId(R.id.map_imageview);image.setScaleType(ImageView.ScaleType.FIT_CENTER);
        image.setContentDescription(a.getString(R.string.ui_map_preview));
        plate.addView(image,new FrameLayout.LayoutParams(FILL,FILL));flex(left,plate);
        if(hosting){
            for(int i=0;i<2;i++){
                boolean prev=i==0;
                androidx.appcompat.widget.AppCompatImageButton b=new androidx.appcompat.widget.AppCompatImageButton(a);
                b.setId(prev?R.id.previous_button:R.id.next_button);b.setBackground(new Plate(u,ROUND));b.setPadding(0,0,0,0);
                b.setImageDrawable(new Glyph(prev?BACK:ARROW,INK,px(28)));b.setScaleType(ImageView.ScaleType.CENTER);
                b.setContentDescription(prev?t("上一张","Previous"):t("下一张","Next"));
                b.setOnClickListener(v->{if(prev)host.previousMap(v);else host.nextMap(v);});
                FrameLayout.LayoutParams pos=new FrameLayout.LayoutParams(px(70),px(70),(prev?Gravity.START:Gravity.END)|Gravity.CENTER_VERTICAL);
                plate.addView(b,pos);
            }
            Button visible=action(t("让附近设备发现我","Make visible to nearby devices"),R.id.bluetooth_visible_button,BT,ACTIVE,()->host.makeBluetoothVisible(null));
            visible.setVisibility(View.GONE);fixed(left,visible,66);
        }
        ScrollView scroll=new ScrollView(a);scroll.setFillViewport(true);
        LinearLayout fields=layout(false);scroll.addView(fields,new ScrollView.LayoutParams(FILL,WRAP));flex(right,scroll);
        field(fields,R.string.team,value(R.id.team_textview));
        if(hosting){
            field(fields,R.string.map,picker(R.id.map_spinner,R.string.map));
            field(fields,R.string.time_limit,picker(R.id.timeout_spinner,R.string.time_limit));
            LinearLayout population=layout(false);fields.addView(population,new LinearLayout.LayoutParams(FILL,WRAP));
            field(population,R.string.team_size,picker(R.id.teamsize_spinner,R.string.team_size));
            field(fields,R.string.ai_difficulty,picker(R.id.difficulty_spinner,R.string.ai_difficulty));
            TextView info=label(a.getString(R.string.ai_classic_description),18,MUTED,false);info.setId(R.id.difficulty_description);
            size(info,18,2);fixed(fields,info,53);
            fixed(fields,button(a.getString(R.string.model_settings),GEAR,BASE,21,()->host.modelSettings(null)),62);
            gap(right,15);
            fixed(right,action(a.getString(R.string.start),R.id.start_button,PLAY,PRIMARY,()->host.start(null)),80);
        }else{
            field(fields,R.string.map,value(R.id.map_textview));
            field(fields,R.string.time_limit,value(R.id.timeout_textview));
            field(fields,R.string.team_size,value(R.id.teamsize_textview));
            for(int id:new int[]{R.string.ai_client_hint,R.string.ui_wait_hint}){
                TextView info=label(a.getString(id),19,MUTED,false);size(info,19,2);fixed(fields,info,61);
            }
            gap(right,15);
            fixed(right,button(a.getString(R.string.ui_leave_room),BACK,BASE,23,a::finish),80);
        }
        a.setContentView(root);
    }
}
