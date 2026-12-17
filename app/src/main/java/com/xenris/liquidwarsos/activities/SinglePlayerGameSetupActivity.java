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
import android.view.View.OnLongClickListener;
import android.view.Window;
import android.widget.TextView;
import android.widget.ImageView;
import android.widget.Button;
import android.widget.Spinner;
import android.widget.ArrayAdapter;
import android.widget.AdapterView;
import android.widget.AdapterView.OnItemSelectedListener;
import android.graphics.drawable.Drawable;
import android.content.Intent;

import androidx.appcompat.widget.AppCompatImageButton;

import com.xenris.liquidwarsos.R;
import com.xenris.liquidwarsos.StaticBits;
import com.xenris.liquidwarsos.MapCatalog;
import com.xenris.liquidwarsos.activities.GameActivity;

import java.io.InputStream;
import java.io.IOException;

public class SinglePlayerGameSetupActivity extends LocalizedActivity implements OnItemSelectedListener, OnLongClickListener {
    private boolean startingMatch;
    private boolean settingsRestored;
    private boolean largeMode(){return getIntent().getBooleanExtra("largeMode",false);}

    private Spinner teamSpinner;
    private Spinner mapSpinner;
    private Spinner timeoutSpinner;
    private Spinner teamSizeSpinner;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        try { requestWindowFeature(Window.FEATURE_NO_TITLE); } catch (Throwable ignored) {}
        setContentView(R.layout.single_game_setup);
        StaticBits.init();
        if(largeMode()){StaticBits.map=50;((TextView)findViewById(R.id.setup_title)).setText(R.string.large_map_mode);((TextView)findViewById(R.id.setup_hint)).setText(R.string.large_map_hint);((TextView)findViewById(R.id.map_count_hint)).setText(R.string.large_map_hint);}
        else if(getIntent().getIntExtra("presetOperationsMode",-1)==1){((TextView)findViewById(R.id.setup_title)).setText(R.string.menu_conquest_title);((TextView)findViewById(R.id.setup_hint)).setText(com.xenris.liquidwarsos.BattleText.t("占领据点持续产兵，控点达 180 分或歼灭获胜","Hold sites to grow troops; 180 control points or elimination wins"));}
        refreshMapImage();
        initSpinners();
        com.xenris.liquidwarsos.SetupPreferences.restore(this,largeMode());
        settingsRestored=true;
        initButtons();
        com.xenris.liquidwarsos.OperationMode.bind(this,true,null);
        com.xenris.liquidwarsos.ui.DifficultyPicker.bind(this, false, null);
        initTacticalChecks();
        if(getIntent().getBooleanExtra("spectatorSetup",false))((android.widget.TextView)findViewById(R.id.start_button)).setText(R.string.model_spectate);
    }

    private int classicModeFlags;

    private void initTacticalChecks() {
        classicModeFlags = com.xenris.liquidwarsos.TacticalModes.loadClassicFlags(this);
        View hint = findViewById(R.id.map_count_hint);
        View row = hint == null ? null : (View) hint.getParent();
        if (row == null || !(row.getParent() instanceof android.widget.LinearLayout)) return;
        android.widget.LinearLayout container = (android.widget.LinearLayout) row.getParent();
        android.graphics.Typeface font = android.graphics.Typeface.createFromAsset(getAssets(), "fonts/NotoSansSC-Lobby600.ttf");
        float dp = getResources().getDisplayMetrics().density;

        android.widget.LinearLayout box = new android.widget.LinearLayout(this);
        box.setOrientation(android.widget.LinearLayout.VERTICAL);
        box.setPadding(Math.round(4 * dp), Math.round(8 * dp), Math.round(4 * dp), Math.round(4 * dp));

        android.widget.CheckBox cbKing = new android.widget.CheckBox(this);
        cbKing.setTypeface(font);
        cbKing.setTextSize(12.5f);
        cbKing.setTextColor(0xffe1ece7);
        cbKing.setText(com.xenris.liquidwarsos.BattleText.t("擒王模式（王核）· 吞噬敌王核令其全军归降", "King Core Mode · Capture rival King to win their army"));
        cbKing.setChecked((classicModeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_KING) != 0);
        cbKing.setOnCheckedChangeListener((b, c) -> {
            if (c) classicModeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_KING;
            else classicModeFlags &= ~com.xenris.liquidwarsos.TacticalModes.FLAG_KING;
            com.xenris.liquidwarsos.TacticalModes.saveClassicFlags(this, classicModeFlags);
        });
        box.addView(cbKing);

        android.widget.CheckBox cbGene = new android.widget.CheckBox(this);
        cbGene.setTypeface(font);
        cbGene.setTextSize(12.5f);
        cbGene.setTextColor(0xffe1ece7);
        cbGene.setText(com.xenris.liquidwarsos.BattleText.t("开局液态基因（3选1）· 每局随机 3 选 1 被动特性", "Liquid Gene (Pick 1 of 3) · Pick a passive trait at start"));
        cbGene.setChecked((classicModeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_GENE) != 0);
        cbGene.setOnCheckedChangeListener((b, c) -> {
            if (c) classicModeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_GENE;
            else classicModeFlags &= ~com.xenris.liquidwarsos.TacticalModes.FLAG_GENE;
            com.xenris.liquidwarsos.TacticalModes.saveClassicFlags(this, classicModeFlags);
        });
        box.addView(cbGene);

        android.widget.CheckBox cbFog = new android.widget.CheckBox(this);
        cbFog.setTypeface(font);
        cbFog.setTextSize(12.5f);
        cbFog.setTextColor(0xffe1ece7);
        cbFog.setText(com.xenris.liquidwarsos.BattleText.t("2D 战争迷雾 · 视野外笼罩暗雾，强化侦察与伏击", "2D Fog of War · Shrouds unseen enemies & items"));
        cbFog.setChecked((classicModeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_FOG) != 0);
        cbFog.setOnCheckedChangeListener((b, c) -> {
            if (c) classicModeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_FOG;
            else classicModeFlags &= ~com.xenris.liquidwarsos.TacticalModes.FLAG_FOG;
            com.xenris.liquidwarsos.TacticalModes.saveClassicFlags(this, classicModeFlags);
        });
        box.addView(cbFog);

        android.widget.CheckBox cbStorm = new android.widget.CheckBox(this);
        cbStorm.setTypeface(font);
        cbStorm.setTextSize(12.5f);
        cbStorm.setTextColor(0xffe1ece7);
        cbStorm.setText(com.xenris.liquidwarsos.BattleText.t("风暴收缩圈 · 开局 30 秒后向随机安全区收缩", "Shrinking Storm Ring · Closes after 30s into safe zone"));
        cbStorm.setChecked((classicModeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_TERRAIN_STORM) != 0);
        cbStorm.setOnCheckedChangeListener((b, c) -> {
            if (c) classicModeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_TERRAIN_STORM;
            else classicModeFlags &= ~com.xenris.liquidwarsos.TacticalModes.FLAG_TERRAIN_STORM;
            com.xenris.liquidwarsos.TacticalModes.saveClassicFlags(this, classicModeFlags);
        });
        box.addView(cbStorm);

        android.widget.TextView itemLbl = new android.widget.TextView(this);
        itemLbl.setTypeface(font);
        itemLbl.setTextSize(11.5f);
        itemLbl.setTextColor(0xffb5d2c8);
        itemLbl.setPadding(Math.round(4 * dp), Math.round(6 * dp), 0, Math.round(2 * dp));
        itemLbl.setText(com.xenris.liquidwarsos.BattleText.t("道具模式", "Item Mode"));
        box.addView(itemLbl);

        Spinner itemSpinner = new Spinner(this, Spinner.MODE_DIALOG);
        itemSpinner.setBackgroundResource(R.drawable.ui_panel);
        String[] itemOpts = new String[]{
                com.xenris.liquidwarsos.BattleText.t("标准全道具（默认）", "Standard (All items)"),
                com.xenris.liquidwarsos.BattleText.t("平衡竞技（禁蒸发与回溯）", "Balanced (No Evap/Rewind)"),
                com.xenris.liquidwarsos.BattleText.t("无道具纯净对抗", "No Items (Pure)")
        };
        ArrayAdapter<String> itemAd = new ArrayAdapter<>(this, R.layout.ui_spinner_item, itemOpts);
        itemAd.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
        itemSpinner.setAdapter(itemAd);
        int initItemSel = (classicModeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_NO_ITEMS) != 0 ? 2
                : ((classicModeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_BALANCED_ITEMS) != 0 ? 1 : 0);
        itemSpinner.setSelection(initItemSel);
        itemSpinner.setOnItemSelectedListener(new OnItemSelectedListener() {
            @Override public void onItemSelected(AdapterView<?> p, View v, int pos, long id) {
                classicModeFlags &= ~(com.xenris.liquidwarsos.TacticalModes.FLAG_NO_ITEMS | com.xenris.liquidwarsos.TacticalModes.FLAG_BALANCED_ITEMS);
                if (pos == 1) classicModeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_BALANCED_ITEMS;
                else if (pos == 2) classicModeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_NO_ITEMS;
                com.xenris.liquidwarsos.TacticalModes.saveClassicFlags(SinglePlayerGameSetupActivity.this, classicModeFlags);
            }
            @Override public void onNothingSelected(AdapterView<?> p) {}
        });
        box.addView(itemSpinner, new android.widget.LinearLayout.LayoutParams(-1, Math.round(42 * dp)));

        container.addView(box);
    }

    @Override
    public void onResume() {
        super.onResume();
        startingMatch = false;
        StaticBits.newSeed();
    }

    private String[] largeNames(){String[] all=getResources().getStringArray(R.array.maps_array),names=new String[MapCatalog.LARGE_COUNT];for(int i=0;i<names.length;i++)names[i]=all[MapCatalog.selectionForMapId(MapCatalog.largeIdAt(i))];return names;}

    private void initSpinners() {
        ArrayAdapter<CharSequence> adapter;
        final int simpleSpinnerItem = R.layout.ui_spinner_item;

        teamSpinner = (Spinner)findViewById(R.id.team_spinner);
        adapter = ArrayAdapter.createFromResource(this, R.array.teams_array, simpleSpinnerItem);
        adapter.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
        teamSpinner.setAdapter(adapter);
        teamSpinner.setOnItemSelectedListener(this);

        mapSpinner = (Spinner)findViewById(R.id.map_spinner);
        adapter = largeMode()?new ArrayAdapter<CharSequence>(this,simpleSpinnerItem,largeNames()):ArrayAdapter.createFromResource(this, R.array.maps_array, simpleSpinnerItem);
        adapter.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
        mapSpinner.setAdapter(adapter);
        mapSpinner.setOnItemSelectedListener(this);
        mapSpinner.setSelection(largeMode()?0:MapCatalog.selectionForMapId(1));

        timeoutSpinner = (Spinner)findViewById(R.id.timeout_spinner);
        adapter = ArrayAdapter.createFromResource(this, R.array.timeout_array, simpleSpinnerItem);
        adapter.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
        timeoutSpinner.setAdapter(adapter);
        timeoutSpinner.setOnItemSelectedListener(this);
        timeoutSpinner.setSelection(largeMode()?4:2);

        teamSizeSpinner = (Spinner)findViewById(R.id.teamsize_spinner);
        adapter = ArrayAdapter.createFromResource(this, R.array.teamsize_array, simpleSpinnerItem);
        adapter.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
        teamSizeSpinner.setAdapter(adapter);
        teamSizeSpinner.setOnItemSelectedListener(this);
        teamSizeSpinner.setSelection(2);
    }

    private void initButtons() {
        AppCompatImageButton previousButton = (AppCompatImageButton)findViewById(R.id.previous_button);
        previousButton.setOnLongClickListener(this);
        AppCompatImageButton nextButton = (AppCompatImageButton)findViewById(R.id.next_button);
        nextButton.setOnLongClickListener(this);
    }

    public void start(View view) {
        if(getIntent().getBooleanExtra("spectatorSetup",false)){spectate(view);return;}
        if (startingMatch) {
            return;
        }
        startingMatch = true;
        StaticBits.alliances=com.xenris.liquidwarsos.AllianceSettings.load(this);
        Intent intent = new Intent(this, GameActivity.class);
        intent.putExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_MODE_FLAGS, classicModeFlags);
        startActivity(intent);
    }

    public void spectate(View view) {
        if(startingMatch)return;startingMatch=true;
        StaticBits.alliances=com.xenris.liquidwarsos.AllianceSettings.load(this);
        Intent intent=new Intent(this,GameActivity.class).putExtra("spectator",true);
        startActivity(intent);
    }

    @Override
    public boolean onLongClick(View view) {
        final int id = view.getId();
        if(id == R.id.next_button) {
            int pos = mapSpinner.getSelectedItemPosition();
            pos += 20;
            if(pos > mapSpinner.getCount()-1)
                pos = mapSpinner.getCount()-1;
            mapSpinner.setSelection(pos);
        } else if(id == R.id.previous_button) {
            int pos = mapSpinner.getSelectedItemPosition();
            pos -= 20;
            if(pos < 0)
                pos = 0;
            mapSpinner.setSelection(pos);
        }
        return true;
    }

    public void nextMap(View view) {
        int pos = mapSpinner.getSelectedItemPosition();
        pos++;
        if(pos > mapSpinner.getCount()-1)
            pos = mapSpinner.getCount()-1;
        mapSpinner.setSelection(pos);
    }

    public void previousMap(View view) {
        int pos = mapSpinner.getSelectedItemPosition();
        pos--;
        if(pos < 0)
            pos = 0;
        mapSpinner.setSelection(pos);
    }

    @Override
    public void onItemSelected(AdapterView<?> parent, View view, int pos, long id) {
        final int spinnerId = parent.getId();
        if(spinnerId == R.id.map_spinner) {
            StaticBits.map = largeMode()?MapCatalog.largeIdAt(pos):MapCatalog.mapIdForSelection(pos);
            refreshMapImage();
        } else if(spinnerId == R.id.team_spinner) {
            StaticBits.team = pos;
        } else if(spinnerId == R.id.timeout_spinner) {
            if(pos == 0)
                StaticBits.timeLimit = 30;
            else if(pos == 1)
                StaticBits.timeLimit = 60;
            else if(pos == 2)
                StaticBits.timeLimit = 60*2;
            else if(pos == 3)
                StaticBits.timeLimit = 60*3;
            else if(pos == 4)
                StaticBits.timeLimit = 60*5;
            else if(pos == 5)
                StaticBits.timeLimit = 60*10;
            else if(pos == 6)
                StaticBits.timeLimit = 60*60*24*23;
        } else if(spinnerId == R.id.teamsize_spinner) {
            StaticBits.dotsPerTeam = Integer.parseInt(String.valueOf(parent.getItemAtPosition(pos)));
        }
        if(settingsRestored)com.xenris.liquidwarsos.SetupPreferences.remember(this,spinnerId);
    }

    @Override
    public void onNothingSelected(AdapterView<?> parent) { }

    private void refreshMapImage() {
        InputStream is = null;
        try {
            if(StaticBits.map == -1)
                is = getAssets().open("maps/random-map.png");
            else
                is = getAssets().open("maps/" + StaticBits.map +"-image.png");
        } catch(IOException e) {
            try {
                is = getAssets().open("maps/" + StaticBits.map +"-map.png");
            } catch(IOException ex) { }
        }
        Drawable d = Drawable.createFromStream(is, null);
        ImageView iv = (ImageView)findViewById(R.id.map_imageview);
        iv.setImageDrawable(d);
    }
}
