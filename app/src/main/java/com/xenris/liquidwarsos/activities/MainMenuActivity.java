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
        // Some launchers dispatch a fresh MAIN intent on top of a restored task.
        // Return immediately so the paused game stays visible and owns its engine.
        Intent launch=getIntent();
        if(!isTaskRoot() && launch!=null && Intent.ACTION_MAIN.equals(launch.getAction())
                && launch.hasCategory(Intent.CATEGORY_LAUNCHER)){
            finish();
            return;
        }

        try { requestWindowFeature(Window.FEATURE_NO_TITLE); } catch (Throwable ignored) {}

        new AtlasLobby(this).hall(this);
        updates=new com.xenris.liquidwarsos.updates.MenuUpdateHost(this,false);
        notes=new com.xenris.liquidwarsos.updates.ReleaseNotesHost(this,updates::setBlocked,false);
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

    public void fjord(View view) {
        startActivity(new Intent(this,FjordActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT | Intent.FLAG_ACTIVITY_SINGLE_TOP));
    }
    public void singlePlayerMenu(View view) {
        Intent intent = new Intent(this, SinglePlayerGameSetupActivity.class);
        startActivity(intent);
    }
    public void conquestMenu(View view) {
        startActivity(new Intent(this, SinglePlayerGameSetupActivity.class).putExtra("presetOperationsMode", 1));
    }
    public void largeMapMenu(View view){startActivity(new Intent(this,SinglePlayerGameSetupActivity.class).putExtra("largeMode",true));}
    public void garden3DMenu(View view){
        ExpeditionSetup.show(this, ()->{});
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
