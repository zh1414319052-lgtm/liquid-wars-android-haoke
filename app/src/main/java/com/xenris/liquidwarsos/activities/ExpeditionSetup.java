// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import android.app.Activity;
import android.content.Intent;
import android.view.View;
import com.xenris.liquidwarsos.R;

/** Both launchers share the original seat, difficulty and expedition rules. */
final class ExpeditionSetup {
    private ExpeditionSetup() {}
    static void show(Activity host, Runnable dismissed) {
        int pad=Math.round(16*host.getResources().getDisplayMetrics().density);
        android.widget.LinearLayout box=new android.widget.LinearLayout(host);box.setOrientation(1);box.setPadding(pad,pad/2,pad,pad/2);
        android.graphics.Typeface font=android.graphics.Typeface.createFromAsset(host.getAssets(),"fonts/NotoSansSC-Lobby600.ttf");
        android.widget.TextView title=new android.widget.TextView(host);title.setTypeface(font);title.setText(com.xenris.liquidwarsos.BattleText.t("3D远征","3D Expedition"));title.setTextSize(18);box.addView(title);
        android.widget.LinearLayout row=new android.widget.LinearLayout(host);row.setGravity(android.view.Gravity.CENTER_VERTICAL);
        android.widget.TextView label=new android.widget.TextView(host);label.setTypeface(font);label.setTextSize(14);label.setText(com.xenris.liquidwarsos.BattleText.t("本地对战席位","Local battle seats"));row.addView(label,new android.widget.LinearLayout.LayoutParams(0,-2,1));
        android.widget.Spinner seats=new android.widget.Spinner(host);
        android.widget.ArrayAdapter<String> choices=new android.widget.ArrayAdapter<String>(host,android.R.layout.simple_spinner_item,new String[]{"2","3","4","5","6","7","8","9","10"}){
            @Override public View getView(int p,View recycled,android.view.ViewGroup parent){View v=super.getView(p,recycled,parent);((android.widget.TextView)v).setTypeface(font);return v;}
            @Override public View getDropDownView(int p,View recycled,android.view.ViewGroup parent){View v=super.getDropDownView(p,recycled,parent);((android.widget.TextView)v).setTypeface(font);return v;}
        };
        choices.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);seats.setAdapter(choices);
        seats.setSelection(Math.max(2,Math.min(10,host.getSharedPreferences("battle-controls",0).getInt("expedition-seats",6)))-2);
        seats.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){
            @Override public void onItemSelected(android.widget.AdapterView<?> p,View v,int position,long id){host.getSharedPreferences("battle-controls",0).edit().putInt("expedition-seats",position+2).apply();}
            @Override public void onNothingSelected(android.widget.AdapterView<?> p){}
        });
        row.addView(seats,new android.widget.LinearLayout.LayoutParams(pad*5,pad*3));box.addView(row);
        android.widget.LinearLayout diffRow=new android.widget.LinearLayout(host);diffRow.setGravity(android.view.Gravity.CENTER_VERTICAL);
        android.widget.TextView diffLabel=new android.widget.TextView(host);diffLabel.setTypeface(font);diffLabel.setTextSize(14);diffLabel.setText(R.string.ai_difficulty);diffRow.addView(diffLabel,new android.widget.LinearLayout.LayoutParams(0,-2,1));
        android.widget.Spinner diffSpinner=new android.widget.Spinner(host);
        String[] diffNames=host.getResources().getStringArray(R.array.ai_difficulty_options);
        android.widget.ArrayAdapter<String> diffChoices=new android.widget.ArrayAdapter<String>(host,android.R.layout.simple_spinner_item,diffNames){
            @Override public View getView(int p,View recycled,android.view.ViewGroup parent){View v=super.getView(p,recycled,parent);((android.widget.TextView)v).setTypeface(font);return v;}
            @Override public View getDropDownView(int p,View recycled,android.view.ViewGroup parent){View v=super.getDropDownView(p,recycled,parent);((android.widget.TextView)v).setTypeface(font);return v;}
        };
        diffChoices.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);diffSpinner.setAdapter(diffChoices);
        android.content.SharedPreferences diffPrefs=host.getSharedPreferences("ai_difficulty",android.content.Context.MODE_PRIVATE);
        final int[] diffLevel={com.xenris.liquidwarsos.AiDifficulty.valid(diffPrefs.getInt("solo",com.xenris.liquidwarsos.AiDifficulty.CLASSIC))};
        diffSpinner.setSelection(diffLevel[0]);
        diffSpinner.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){
            @Override public void onItemSelected(android.widget.AdapterView<?> p,View v,int position,long id){
                diffLevel[0]=com.xenris.liquidwarsos.AiDifficulty.valid(position);
                if(host instanceof MainMenuActivity)com.xenris.liquidwarsos.StaticBits.aiDifficulty=diffLevel[0];
                diffPrefs.edit().putInt("solo",diffLevel[0]).apply();
            }
            @Override public void onNothingSelected(android.widget.AdapterView<?> p){}
        });
        diffRow.addView(diffSpinner,new android.widget.LinearLayout.LayoutParams(pad*7,pad*3));box.addView(diffRow);
        android.widget.TextView localHint=new android.widget.TextView(host);localHint.setTypeface(font);localHint.setTextSize(12);localHint.setText(com.xenris.liquidwarsos.BattleText.t("本地由你和电脑参战；每队1000颗，按兵力排名","Local play with AI; 1,000 units per army, ranked by army size"));box.addView(localHint);
        final int[] modeFlags={com.xenris.liquidwarsos.TacticalModes.loadExpeditionFlags(host)};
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
            android.widget.CheckBox cb=new android.widget.CheckBox(host);
            cb.setTypeface(font);cb.setTextSize(12.5f);cb.setText(optTitles[idx]);
            cb.setChecked((modeFlags[0]&bit)!=0);
            cb.setOnCheckedChangeListener((b,checked)->{
                if(checked)modeFlags[0]|=bit;else modeFlags[0]&=~bit;
                com.xenris.liquidwarsos.TacticalModes.saveExpeditionFlags(host,modeFlags[0]);
            });
            box.addView(cb);
        }
        android.widget.ScrollView scroll=new android.widget.ScrollView(host);scroll.setScrollbarFadingEnabled(false);scroll.addView(box);
        android.app.AlertDialog dialog=new android.app.AlertDialog.Builder(host).setView(scroll).setPositiveButton(com.xenris.liquidwarsos.BattleText.t("开始本地对战","Start local battle"),(d,k)->host.startActivity(new Intent(host,GodotGardenActivity.class).putExtra(com.xenris.liquidwarsos.GardenSession.EXTRA,true).putExtra("expedition_seats",seats.getSelectedItemPosition()+2).putExtra("ai_difficulty",diffLevel[0]).putExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_MODE_FLAGS,modeFlags[0]))).setNegativeButton(com.xenris.liquidwarsos.BattleText.t("返回","Back"),null).create();dialog.setOnDismissListener(ignored->dismissed.run());
        dialog.show();dialog.getButton(-1).setTypeface(font);dialog.getButton(-1).setTextColor(0xff4ce0a8);dialog.getButton(-2).setTypeface(font);dialog.getButton(-2).setTextColor(0xff9bb5ae);
    }
}
