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

import android.os.Bundle;
import android.view.View;
import android.view.Window;
import android.content.Intent;


import com.xenris.liquidwarsos.R;

public class MainMenuActivity extends LocalizedActivity {
    private com.xenris.liquidwarsos.updates.MenuUpdateHost updates;
    private com.xenris.liquidwarsos.updates.ReleaseNotesHost notes;
    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        try { requestWindowFeature(Window.FEATURE_NO_TITLE); } catch (Throwable ignored) {}

        setContentView(new com.xenris.liquidwarsos.ui.MainMenuView(this));
        updates=new com.xenris.liquidwarsos.updates.MenuUpdateHost(this,true);
        notes=new com.xenris.liquidwarsos.updates.ReleaseNotesHost(this,updates::setBlocked);
        maybeShowLocalCrashDialog();
    }
    private void maybeShowLocalCrashDialog(){
        java.io.File f=new java.io.File(getFilesDir(),CRASH_FILE);
        if(!f.isFile()||f.length()<=0)return;
        String text="";
        try{
            byte[] raw=new byte[(int)Math.min(8192,f.length())];
            try(java.io.FileInputStream in=new java.io.FileInputStream(f)){int n=in.read(raw);if(n>0)text=new String(raw,0,n,java.nio.charset.StandardCharsets.UTF_8);}
        }catch(Throwable ignored){}
        //noinspection ResultOfMethodCallIgnored
        f.delete();
        if(text.trim().isEmpty())return;
        final String logBody=text;
        getWindow().getDecorView().post(()->{
            if(isFinishing()||isDestroyed())return;
            try{
                android.graphics.Typeface font=android.graphics.Typeface.createFromAsset(getAssets(),"fonts/NotoSansSC-Intro.ttf");
                int pad=Math.round(16*getResources().getDisplayMetrics().density);
                android.widget.TextView tv=new android.widget.TextView(this);
                tv.setTypeface(font);tv.setTextSize(11.5f);tv.setTextColor(0xffdce9e3);tv.setPadding(pad,pad/2,pad,pad/2);
                tv.setText(com.xenris.liquidwarsos.BattleText.t("上次运行意外退出（日志仅保存在本机，不会自动上传）：\n\n","The previous session closed unexpectedly (kept locally only, never uploaded):\n\n")+logBody);
                android.widget.ScrollView sv=new android.widget.ScrollView(this);sv.addView(tv);
                android.app.AlertDialog d=new android.app.AlertDialog.Builder(this)
                        .setTitle(com.xenris.liquidwarsos.BattleText.t("上次崩溃记录","Previous crash log"))
                        .setView(sv)
                        .setPositiveButton(com.xenris.liquidwarsos.BattleText.t("复制日志","Copy log"),(dlg,w)->{
                            android.content.ClipboardManager cm=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);
                            if(cm!=null)cm.setPrimaryClip(android.content.ClipData.newPlainText("crash",logBody));
                            android.widget.Toast.makeText(this,com.xenris.liquidwarsos.BattleText.t("已复制崩溃日志","Crash log copied"),android.widget.Toast.LENGTH_SHORT).show();
                        })
                        .setNegativeButton(com.xenris.liquidwarsos.BattleText.t("关闭","Close"),null)
                        .create();
                d.show();
                for(int i:new int[]{-1,-2}){if(d.getButton(i)!=null){d.getButton(i).setTypeface(font);d.getButton(i).setTextColor(0xffb4ddc9);}}
            }catch(Throwable ignored){}
        });
    }
    @Override public void onResume(){super.onResume();if(notes!=null)notes.resume();if(updates!=null)updates.resume();}
    @Override public void onPause(){if(updates!=null)updates.pause();if(notes!=null)notes.pause();super.onPause();}
    @Override public void onDestroy(){if(notes!=null)notes.close();if(updates!=null)updates.close();super.onDestroy();}
    @Override public void onWindowFocusChanged(boolean focused){super.onWindowFocusChanged(focused);if(notes!=null)notes.focus(focused);if(updates!=null)updates.focus(focused);}
    public void showReleaseNotes(View view){if(notes!=null)notes.manual();}

    public void singlePlayerMenu(View view) {
        Intent intent = new Intent(this, SinglePlayerGameSetupActivity.class);
        startActivity(intent);
    }
    public void conquestMenu(View view) {
        startActivity(new Intent(this, SinglePlayerGameSetupActivity.class).putExtra("presetOperationsMode", 1));
    }
    public void largeMapMenu(View view){startActivity(new Intent(this,SinglePlayerGameSetupActivity.class).putExtra("largeMode",true));}
    public void garden3DMenu(View view){
        int pad=Math.round(16*getResources().getDisplayMetrics().density);
        android.widget.LinearLayout box=new android.widget.LinearLayout(this);box.setOrientation(1);box.setPadding(pad,pad/2,pad,pad/2);
        android.graphics.Typeface font=android.graphics.Typeface.createFromAsset(getAssets(),"fonts/NotoSansSC-Lobby600.ttf");
        android.widget.TextView title=new android.widget.TextView(this);title.setTypeface(font);title.setText(com.xenris.liquidwarsos.BattleText.t("3D远征","3D Expedition"));title.setTextSize(18);box.addView(title);
        android.widget.LinearLayout row=new android.widget.LinearLayout(this);row.setGravity(android.view.Gravity.CENTER_VERTICAL);
        android.widget.TextView label=new android.widget.TextView(this);label.setTypeface(font);label.setTextSize(14);label.setText(com.xenris.liquidwarsos.BattleText.t("本地对战席位","Local battle seats"));row.addView(label,new android.widget.LinearLayout.LayoutParams(0,-2,1));
        android.widget.Spinner seats=new android.widget.Spinner(this);
        android.widget.ArrayAdapter<String> choices=new android.widget.ArrayAdapter<String>(this,android.R.layout.simple_spinner_item,new String[]{"2","3","4","5","6","7","8","9","10"}){
            @Override public View getView(int p,View recycled,android.view.ViewGroup parent){View v=super.getView(p,recycled,parent);((android.widget.TextView)v).setTypeface(font);return v;}
            @Override public View getDropDownView(int p,View recycled,android.view.ViewGroup parent){View v=super.getDropDownView(p,recycled,parent);((android.widget.TextView)v).setTypeface(font);return v;}
        };
        choices.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);seats.setAdapter(choices);
        seats.setSelection(Math.max(2,Math.min(10,getSharedPreferences("battle-controls",0).getInt("expedition-seats",6)))-2);
        seats.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){
            @Override public void onItemSelected(android.widget.AdapterView<?> p,View v,int position,long id){getSharedPreferences("battle-controls",0).edit().putInt("expedition-seats",position+2).apply();}
            @Override public void onNothingSelected(android.widget.AdapterView<?> p){}
        });
        row.addView(seats,new android.widget.LinearLayout.LayoutParams(pad*5,pad*3));box.addView(row);
        android.widget.LinearLayout diffRow=new android.widget.LinearLayout(this);diffRow.setGravity(android.view.Gravity.CENTER_VERTICAL);
        android.widget.TextView diffLabel=new android.widget.TextView(this);diffLabel.setTypeface(font);diffLabel.setTextSize(14);diffLabel.setText(R.string.ai_difficulty);diffRow.addView(diffLabel,new android.widget.LinearLayout.LayoutParams(0,-2,1));
        android.widget.Spinner diffSpinner=new android.widget.Spinner(this);
        String[] diffNames=getResources().getStringArray(R.array.ai_difficulty_options);
        android.widget.ArrayAdapter<String> diffChoices=new android.widget.ArrayAdapter<String>(this,android.R.layout.simple_spinner_item,diffNames){
            @Override public View getView(int p,View recycled,android.view.ViewGroup parent){View v=super.getView(p,recycled,parent);((android.widget.TextView)v).setTypeface(font);return v;}
            @Override public View getDropDownView(int p,View recycled,android.view.ViewGroup parent){View v=super.getDropDownView(p,recycled,parent);((android.widget.TextView)v).setTypeface(font);return v;}
        };
        diffChoices.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);diffSpinner.setAdapter(diffChoices);
        android.content.SharedPreferences diffPrefs=getSharedPreferences("ai_difficulty",MODE_PRIVATE);
        final int[] diffLevel={com.xenris.liquidwarsos.AiDifficulty.valid(diffPrefs.getInt("solo",com.xenris.liquidwarsos.AiDifficulty.CLASSIC))};
        diffSpinner.setSelection(diffLevel[0]);
        diffSpinner.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){
            @Override public void onItemSelected(android.widget.AdapterView<?> p,View v,int position,long id){
                diffLevel[0]=com.xenris.liquidwarsos.AiDifficulty.valid(position);
                com.xenris.liquidwarsos.StaticBits.aiDifficulty=diffLevel[0];
                diffPrefs.edit().putInt("solo",diffLevel[0]).apply();
            }
            @Override public void onNothingSelected(android.widget.AdapterView<?> p){}
        });
        diffRow.addView(diffSpinner,new android.widget.LinearLayout.LayoutParams(pad*7,pad*3));box.addView(diffRow);
        android.widget.TextView localHint=new android.widget.TextView(this);localHint.setTypeface(font);localHint.setTextSize(12);localHint.setText(com.xenris.liquidwarsos.BattleText.t("本地由你和电脑参战；每队1000颗，按兵力排名","Local play with AI; 1,000 units per army, ranked by army size"));box.addView(localHint);
        final int[] modeFlags={com.xenris.liquidwarsos.TacticalModes.loadExpeditionFlags(this)};
        int[][] optSpecs={
            {com.xenris.liquidwarsos.TacticalModes.FLAG_KING,0},
            {com.xenris.liquidwarsos.TacticalModes.FLAG_TERRAIN_STORM,1},
            {com.xenris.liquidwarsos.TacticalModes.FLAG_FOG,2},
            {com.xenris.liquidwarsos.TacticalModes.FLAG_GENE,3}
        };
        String[] optTitles={
            com.xenris.liquidwarsos.BattleText.t("擒王模式（王核）· 吞噬敌方王核令其全军归降","King Core Mode · Capturing a rival King converts their whole army"),
            com.xenris.liquidwarsos.BattleText.t("战略地形与边界收缩 · 古道+15%速/林地+20%防+残局风暴圈","Strategic Terrain & Storm · Road speed, grove cover & shrinking safe zone"),
            com.xenris.liquidwarsos.BattleText.t("战争迷雾云层 · 视野外笼罩流动云雾，强化侦察伏击","Fog of War Clouds · Animated mist hides unseen island terrain"),
            com.xenris.liquidwarsos.BattleText.t("开局液态基因（3选1）· 每局自选1项被动特性","Liquid Gene (Pick 1 of 3) · Choose a passive trait at match start")
        };
        for(int idx=0;idx<optSpecs.length;idx++){
            final int bit=optSpecs[idx][0];
            android.widget.CheckBox cb=new android.widget.CheckBox(this);
            cb.setTypeface(font);cb.setTextSize(12.5f);cb.setText(optTitles[idx]);
            cb.setChecked((modeFlags[0]&bit)!=0);
            cb.setOnCheckedChangeListener((b,checked)->{
                if(checked)modeFlags[0]|=bit;else modeFlags[0]&=~bit;
                com.xenris.liquidwarsos.TacticalModes.saveExpeditionFlags(this,modeFlags[0]);
            });
            box.addView(cb);
        }
        android.widget.ScrollView scroll=new android.widget.ScrollView(this);scroll.setScrollbarFadingEnabled(false);scroll.addView(box);
        android.app.AlertDialog dialog=new android.app.AlertDialog.Builder(this).setView(scroll).setPositiveButton(com.xenris.liquidwarsos.BattleText.t("开始本地对战","Start local battle"),(d,k)->startActivity(new Intent(this,GodotGardenActivity.class).putExtra(com.xenris.liquidwarsos.GardenSession.EXTRA,true).putExtra("expedition_seats",seats.getSelectedItemPosition()+2).putExtra("ai_difficulty",diffLevel[0]).putExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_MODE_FLAGS,modeFlags[0]))).setNegativeButton(com.xenris.liquidwarsos.BattleText.t("返回","Back"),null).create();dialog.show();dialog.getButton(-1).setTypeface(font);dialog.getButton(-1).setTextColor(0xff4ce0a8);dialog.getButton(-2).setTypeface(font);dialog.getButton(-2).setTextColor(0xff9bb5ae);
    }
    public void spectatorMenu(View view){startActivity(new Intent(this,SinglePlayerGameSetupActivity.class).putExtra("spectatorSetup",true));}

    public void multiplayerMenu(View view) {
        // Discovery does not require reading SSID/location or a legacy Wi-Fi IPv4 value.
        startActivity(new Intent(this, MultiplayerMenuActivity.class));
    }

    public void instructions(View view) {
        Intent intent = new Intent(this, InstructionsActivity.class);
        startActivity(intent);
    }

    public void supportGame(View view) {
        startActivity(new Intent(this, GameSupportActivity.class));
    }

    public void bluetoothMenu(View view) {
        startActivity(new Intent(this, BluetoothMenuActivity.class));
    }
}
