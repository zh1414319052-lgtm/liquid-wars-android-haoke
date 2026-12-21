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
import com.xenris.liquidwarsos.ClassicPair;
import com.xenris.liquidwarsos.BattleText;
import com.xenris.liquidwarsos.MapCatalog;
import com.xenris.liquidwarsos.activities.GameActivity;

import java.io.InputStream;
import java.io.IOException;

public class SinglePlayerGameSetupActivity extends LocalizedActivity implements OnItemSelectedListener, OnLongClickListener {
    private boolean startingMatch;
    private boolean featured(){return ClassicPair.active(this);}
    private ClassicPair.Tabs tabs;
    private int displayedMap=Integer.MIN_VALUE;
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
        if(featured())findViewById(R.id.setup_models).setVisibility(View.GONE);
        StaticBits.init();
        if(featured()){
            StaticBits.map=ClassicPair.CAVERN;
            ((TextView)findViewById(R.id.setup_title)).setText(BattleText.t("经典 2D","Classic 2D"));
            ((TextView)findViewById(R.id.setup_hint)).setText(BattleText.t("六方混战　拖动集结，分兵包抄","Drag to rally. Split to flank."));
        } else if(largeMode()){StaticBits.map=50;((TextView)findViewById(R.id.setup_title)).setText(R.string.large_map_mode);((TextView)findViewById(R.id.setup_hint)).setText(R.string.large_map_hint);}
        else if(getIntent().getIntExtra("presetOperationsMode",-1)==1){((TextView)findViewById(R.id.setup_title)).setText(R.string.menu_conquest_title);((TextView)findViewById(R.id.setup_hint)).setText(com.xenris.liquidwarsos.BattleText.t("占领据点持续产兵，控点达 180 分或歼灭获胜","Hold sites to grow troops; 180 control points or elimination wins"));}
        TextView countHint = findViewById(R.id.map_count_hint);
        if (featured() && countHint!=null) {
            countHint.setText(BattleText.t("2 张原图","2 originals"));
            countHint.setContentDescription(BattleText.t("紫晶洞盆与枝珊瑚海","Amethyst Basin and Branching Coral"));
        } else if (countHint != null) {
            countHint.setText(largeMode() ? com.xenris.liquidwarsos.BattleText.t("10 张大地图", "10 maps") : com.xenris.liquidwarsos.BattleText.t("59 张地图", "59 maps"));
            countHint.setContentDescription(getString(largeMode() ? R.string.large_map_hint : R.string.ui_maps_hint));
        }
        setupMapCardOutline();
        if(!featured())refreshMapImage();
        initSpinners();
        com.xenris.liquidwarsos.SetupPreferences.restore(this,largeMode());
        if(featured()){
            StaticBits.map=ClassicPair.map(mapSpinner.getSelectedItemPosition());
            refreshMapImage();
        }
        settingsRestored=true;
        updateMapBadge();
        updateTeamDot();
        initButtons();
        com.xenris.liquidwarsos.OperationMode.bind(this,true,null);
        if(featured())tabs=new ClassicPair.Tabs(this,mapSpinner);
        com.xenris.liquidwarsos.ui.DifficultyPicker.bind(this, false, null);
        initTacticalChecks();
        TextView specBtn = findViewById(R.id.spectate_button);
        if(getIntent().getBooleanExtra("spectatorSetup",false)){
            ((android.widget.TextView)findViewById(R.id.start_button)).setText(R.string.model_spectate);
            if(specBtn!=null) specBtn.setVisibility(View.GONE);
        } else if (specBtn != null) {
            specBtn.setText(com.xenris.liquidwarsos.BattleText.t("观战 AI", "Spectate"));
        }
    }

    private void setupMapCardOutline() {
        View card = findViewById(R.id.map_preview_card);
        if (card == null) return;
        final float r = 13f * getResources().getDisplayMetrics().density;
        card.setClipToOutline(true);
        card.setOutlineProvider(new android.view.ViewOutlineProvider() {
            @Override public void getOutline(View v, android.graphics.Outline o) {
                o.setRoundRect(0, 0, v.getWidth(), v.getHeight(), r);
            }
        });
        View border = findViewById(R.id.map_preview_border);
        if (border != null) {
            android.graphics.drawable.GradientDrawable bd = new android.graphics.drawable.GradientDrawable();
            bd.setColor(0x00000000);
            bd.setCornerRadius(r);
            bd.setStroke(Math.max(1, Math.round(getResources().getDisplayMetrics().density)), 0xff2e5a68);
            border.setBackground(bd);
        }
        View badge = findViewById(R.id.map_name_badge);
        if (badge != null) {
            badge.setOnClickListener(v -> { if (mapSpinner != null) mapSpinner.performClick(); });
            badge.setOnLongClickListener(v -> { nextMap(v); return true; });
        }
    }

    private void updateMapBadge() {
        TextView badge = findViewById(R.id.map_name_badge);
        if (badge == null || mapSpinner == null) return;
        Object sel = mapSpinner.getSelectedItem();
        if (sel != null) badge.setText(String.valueOf(sel));
    }

    private void updateTeamDot() {
        View dot = findViewById(R.id.team_color_dot);
        if (dot == null) return;
        android.graphics.drawable.GradientDrawable g = new android.graphics.drawable.GradientDrawable();
        g.setShape(android.graphics.drawable.GradientDrawable.OVAL);
        g.setColor(com.xenris.liquidwarsos.TeamPalette.color(StaticBits.team));
        dot.setBackground(g);
    }

    private int classicModeFlags;

    private void initTacticalChecks() {
        classicModeFlags = com.xenris.liquidwarsos.TacticalModes.loadClassicFlags(this);
        android.widget.LinearLayout container = findViewById(R.id.tactical_box);
        if (container == null) return;
        container.removeAllViews();
        com.xenris.liquidwarsos.ui.MenuSkin skin = new com.xenris.liquidwarsos.ui.MenuSkin(this);
        int gap = skin.dp(6);
        int vGap = skin.dp(5);
        int cardH = skin.dp(36);

        int[] flags = {
            com.xenris.liquidwarsos.TacticalModes.FLAG_KING,
            com.xenris.liquidwarsos.TacticalModes.FLAG_GENE,
            com.xenris.liquidwarsos.TacticalModes.FLAG_FOG,
            com.xenris.liquidwarsos.TacticalModes.FLAG_TERRAIN_STORM
        };
        String[] labels = {
            com.xenris.liquidwarsos.BattleText.t("擒王模式（王核）", "King Core"),
            com.xenris.liquidwarsos.BattleText.t("液态基因（3选1）", "Liquid Gene"),
            com.xenris.liquidwarsos.BattleText.t("2D 战争迷雾", "Fog of War"),
            com.xenris.liquidwarsos.BattleText.t("风暴收缩圈", "Storm Ring")
        };
        String[] descs = {
            com.xenris.liquidwarsos.BattleText.t("擒王模式：吞噬敌王核令其全军归降", "Capture rival King to win their army"),
            com.xenris.liquidwarsos.BattleText.t("液态基因：每局随机 3 选 1 被动特性", "Pick 1 of 3 passive traits at start"),
            com.xenris.liquidwarsos.BattleText.t("2D 战争迷雾：视野外笼罩暗雾，强化侦察与伏击", "Shrouds unseen enemies and items"),
            com.xenris.liquidwarsos.BattleText.t("风暴收缩圈：开局 30 秒后向随机安全区收缩", "Closes after 30s into a safe zone")
        };

        for (int r = 0; r < 2; r++) {
            android.widget.LinearLayout row = new android.widget.LinearLayout(this);
            row.setOrientation(android.widget.LinearLayout.HORIZONTAL);
            for (int c = 0; c < 2; c++) {
                final int idx = r * 2 + c;
                final int bit = flags[idx];
                android.widget.LinearLayout card = new android.widget.LinearLayout(this);
                card.setOrientation(android.widget.LinearLayout.HORIZONTAL);
                card.setGravity(android.view.Gravity.CENTER_VERTICAL);
                card.setPadding(skin.dp(10), 0, skin.dp(8), 0);
                card.setClickable(true);
                card.setFocusable(true);
                card.setContentDescription(descs[idx]);
                androidx.appcompat.widget.TooltipCompat.setTooltipText(card, descs[idx]);

                ImageView icon = new ImageView(this);
                card.addView(icon, new android.widget.LinearLayout.LayoutParams(skin.dp(16), skin.dp(16)));

                TextView tv = new TextView(this);
                tv.setTypeface(skin.semibold);
                tv.setTextSize(11.8f);
                tv.setMaxLines(1);
                tv.setEllipsize(android.text.TextUtils.TruncateAt.END);
                tv.setIncludeFontPadding(false);
                tv.setText(labels[idx]);
                android.widget.LinearLayout.LayoutParams tlp = new android.widget.LinearLayout.LayoutParams(0, -2, 1f);
                tlp.leftMargin = skin.dp(8);
                card.addView(tv, tlp);

                Runnable sync = () -> {
                    boolean on = (classicModeFlags & bit) != 0;
                    card.setBackgroundResource(on ? R.drawable.ui_toggle_on : R.drawable.ui_toggle_off);
                    icon.setImageResource(on ? R.drawable.ui_check_on : R.drawable.ui_check_off);
                    tv.setTextColor(on ? 0xfff4f7f5 : 0xffc0d4ce);
                    card.setSelected(on);
                };
                sync.run();
                card.setOnClickListener(v -> {
                    classicModeFlags ^= bit;
                    com.xenris.liquidwarsos.TacticalModes.saveClassicFlags(this, classicModeFlags);
                    sync.run();
                });
                skin.attachPressScale(card);

                android.widget.LinearLayout.LayoutParams clp = new android.widget.LinearLayout.LayoutParams(0, cardH, 1f);
                if (c == 1) clp.leftMargin = gap;
                row.addView(card, clp);
            }
            android.widget.LinearLayout.LayoutParams rlp = new android.widget.LinearLayout.LayoutParams(-1, -2);
            if (r == 1) rlp.topMargin = vGap;
            container.addView(row, rlp);
        }

        // 3-segment item mode pill
        android.widget.LinearLayout segBar = new android.widget.LinearLayout(this);
        segBar.setOrientation(android.widget.LinearLayout.HORIZONTAL);
        segBar.setBackgroundResource(R.drawable.ui_seg_bg);
        segBar.setPadding(skin.dp(3), skin.dp(3), skin.dp(3), skin.dp(3));
        String[] segLabels = {
            com.xenris.liquidwarsos.BattleText.t("标准全道具", "Standard"),
            com.xenris.liquidwarsos.BattleText.t("平衡竞技", "Balanced"),
            com.xenris.liquidwarsos.BattleText.t("无道具纯净", "No Items")
        };
        String[] segDescs = {
            com.xenris.liquidwarsos.BattleText.t("标准全道具（默认）", "Standard (All items)"),
            com.xenris.liquidwarsos.BattleText.t("平衡竞技（禁蒸发与回溯）", "Balanced (No Evap/Rewind)"),
            com.xenris.liquidwarsos.BattleText.t("无道具纯净对抗", "No Items (Pure)")
        };
        final TextView[] segViews = new TextView[3];
        Runnable syncSeg = () -> {
            int cur = (classicModeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_NO_ITEMS) != 0 ? 2
                    : ((classicModeFlags & com.xenris.liquidwarsos.TacticalModes.FLAG_BALANCED_ITEMS) != 0 ? 1 : 0);
            for (int i = 0; i < 3; i++) {
                boolean active = (i == cur);
                segViews[i].setBackgroundResource(active ? R.drawable.ui_seg_on : 0);
                segViews[i].setTextColor(active ? 0xfff4f7f5 : 0xff9bb5ae);
                segViews[i].setTypeface(active ? skin.semibold : skin.regular);
                segViews[i].setSelected(active);
            }
        };
        for (int i = 0; i < 3; i++) {
            final int pos = i;
            TextView seg = new TextView(this);
            seg.setGravity(android.view.Gravity.CENTER);
            seg.setTextSize(11.3f);
            seg.setMaxLines(1);
            seg.setEllipsize(android.text.TextUtils.TruncateAt.END);
            seg.setIncludeFontPadding(false);
            seg.setText(segLabels[i]);
            seg.setContentDescription(segDescs[i]);
            androidx.appcompat.widget.TooltipCompat.setTooltipText(seg, segDescs[i]);
            seg.setClickable(true);
            seg.setFocusable(true);
            seg.setOnClickListener(v -> {
                classicModeFlags &= ~(com.xenris.liquidwarsos.TacticalModes.FLAG_NO_ITEMS | com.xenris.liquidwarsos.TacticalModes.FLAG_BALANCED_ITEMS);
                if (pos == 1) classicModeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_BALANCED_ITEMS;
                else if (pos == 2) classicModeFlags |= com.xenris.liquidwarsos.TacticalModes.FLAG_NO_ITEMS;
                com.xenris.liquidwarsos.TacticalModes.saveClassicFlags(SinglePlayerGameSetupActivity.this, classicModeFlags);
                syncSeg.run();
            });
            segViews[i] = seg;
            segBar.addView(seg, new android.widget.LinearLayout.LayoutParams(0, -1, 1f));
        }
        syncSeg.run();
        android.widget.LinearLayout.LayoutParams slp = new android.widget.LinearLayout.LayoutParams(-1, skin.dp(34));
        slp.topMargin = skin.dp(6);
        container.addView(segBar, slp);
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
        final int simpleSpinnerItem = R.layout.ui_spinner_item_right;

        teamSpinner = (Spinner)findViewById(R.id.team_spinner);
        adapter = ArrayAdapter.createFromResource(this, R.array.teams_array, simpleSpinnerItem);
        adapter.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
        teamSpinner.setAdapter(adapter);
        teamSpinner.setOnItemSelectedListener(this);

        mapSpinner = (Spinner)findViewById(R.id.map_spinner);
        adapter = featured()?new ArrayAdapter<CharSequence>(this,simpleSpinnerItem,ClassicPair.labels(this)):
            largeMode()?new ArrayAdapter<CharSequence>(this,simpleSpinnerItem,largeNames()):ArrayAdapter.createFromResource(this, R.array.maps_array, simpleSpinnerItem);
        adapter.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
        mapSpinner.setAdapter(adapter);
        mapSpinner.setOnItemSelectedListener(this);
        mapSpinner.setSelection(largeMode()||featured()?0:MapCatalog.selectionForMapId(1));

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
        teamSizeSpinner.setSelection(featured()?4:2);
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
        StaticBits.alliances=featured()?com.xenris.liquidwarsos.AllianceRules.solo():com.xenris.liquidwarsos.AllianceSettings.load(this);
        Intent intent = new Intent(this, GameActivity.class);
        intent.putExtra(com.xenris.liquidwarsos.TacticalModes.EXTRA_MODE_FLAGS, classicModeFlags);
        ClassicPair.attach(this,intent);
        startActivity(intent);
    }

    public void spectate(View view) {
        if(startingMatch)return;startingMatch=true;
        StaticBits.alliances=featured()?com.xenris.liquidwarsos.AllianceRules.solo():com.xenris.liquidwarsos.AllianceSettings.load(this);
        Intent intent=new Intent(this,GameActivity.class).putExtra("spectator",true);
        ClassicPair.attach(this,intent);
        startActivity(intent);
    }

    @Override
    public boolean onLongClick(View view) {
        if(featured()){mapSpinner.setSelection(1-mapSpinner.getSelectedItemPosition());return true;}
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
        if(featured()){mapSpinner.setSelection(1-mapSpinner.getSelectedItemPosition());return;}
        int pos = mapSpinner.getSelectedItemPosition();
        pos++;
        if(pos > mapSpinner.getCount()-1)
            pos = mapSpinner.getCount()-1;
        mapSpinner.setSelection(pos);
    }

    public void previousMap(View view) {
        if(featured()){mapSpinner.setSelection(1-mapSpinner.getSelectedItemPosition());return;}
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
            if(tabs!=null)tabs.select(pos);
            StaticBits.map = featured()?ClassicPair.map(pos):largeMode()?MapCatalog.largeIdAt(pos):MapCatalog.mapIdForSelection(pos);
            refreshMapImage();
            updateMapBadge();
        } else if(spinnerId == R.id.team_spinner) {
            StaticBits.team = pos;
            updateTeamDot();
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

    private Drawable readMap(String file) {
        try(InputStream is=getAssets().open("maps/"+file)){
            return Drawable.createFromStream(is,null);
        } catch(IOException missing){return null;}
    }

    private void refreshMapImage() {
        int id=StaticBits.map;
        if(id==displayedMap)return;
        ImageView iv=findViewById(R.id.map_imageview);
        Drawable d=readMap(id==-1?"random-map.png":id+"-image.png");
        if(d==null && id!=-1)d=readMap(id+"-map.png");
        if(d!=null)displayedMap=id;
        iv.setImageDrawable(d);
        if(featured()){
            iv.setContentDescription(ClassicPair.labels(this)[ClassicPair.slot(id)]);
        }
    }
}
