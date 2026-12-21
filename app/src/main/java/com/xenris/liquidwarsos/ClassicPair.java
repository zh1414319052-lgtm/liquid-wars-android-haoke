// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.Spinner;

import com.xenris.liquidwarsos.activities.SinglePlayerGameSetupActivity;
import com.xenris.liquidwarsos.ui.MenuSkin;

/** Two explicit 2.16.2 map IDs on the old six-player engine. The normal
 * catalogue has a random-map row and uses a different preference scope. */
public final class ClassicPair {
    private ClassicPair() {}
    public static final int CAVERN = 48, REEF = 40;
    private static final String EXTRA = "classic_pair";
    private static final String STATE = "classic_pair_selection";
    public static final String FLIP = "classic_orientation";

    public static Intent setup(Context context) {
        return new Intent(context, SinglePlayerGameSetupActivity.class).putExtra(EXTRA,true);
    }
    public static boolean active(Activity a) {
        return a.getIntent()!=null && a.getIntent().getBooleanExtra(EXTRA,false);
    }
    public static int map(int slot) { return slot==1 ? REEF : CAVERN; }
    public static int slot(int id) { return id==REEF ? 1 : 0; }
    public static boolean includes(int id) { return id==CAVERN || id==REEF; }
    // Bit 0 = horizontal reflection. Bit 1 = vertical reflection.
    // The branch starts at screen right in both coral sequences.
    public static int original(int id){return id==REEF?2:3;}
    public static int orientation(Activity a,int id){
        int selected=SetupPreferences.store(a).getInt("featured.flip."+id,original(id));
        return a.getIntent().getIntExtra(FLIP,selected)&3;
    }
    public static CharSequence[] labels(Context context) {
        String[] all=context.getResources().getStringArray(R.array.maps_array);
        return new CharSequence[]{all[MapCatalog.selectionForMapId(CAVERN)],
                                  all[MapCatalog.selectionForMapId(REEF)]};
    }
    /** The two matches never import alliances or remote player choices.
     * Carry the settings inside the internal intent across a process restart. */
    public static void attach(Activity a,Intent game) {
        if(!active(a))return;
        game.putExtra(EXTRA,true);
        game.putExtra(FLIP,orientation(a,StaticBits.map));
        game.putExtra(STATE,new int[]{StaticBits.map,StaticBits.team,StaticBits.dotsPerTeam,
            StaticBits.timeLimit,StaticBits.operationsMode,StaticBits.aiDifficulty});
    }
    public static void prepare(Activity a) {
        if(!active(a))return;
        int[] v=a.getIntent().getIntArrayExtra(STATE);
        if(v==null||v.length!=6||!includes(v[0]))v=new int[]{CAVERN,0,1000,120,0,AiDifficulty.CLASSIC};
        StaticBits.init();
        StaticBits.map=v[0];
        StaticBits.team=v[1];
        java.util.Arrays.fill(StaticBits.teams,StaticBits.AI_PLAYER);
        StaticBits.teams[StaticBits.team]=0;
        StaticBits.dotsPerTeam=v[2];
        StaticBits.timeLimit=v[3];
        StaticBits.operationsMode=v[4];
        StaticBits.aiDifficulty=AiDifficulty.valid(v[5]);
        StaticBits.alliances=AllianceRules.solo();
        // Only the map orientation is fixed. Spawns, items and AI remain variable.
        StaticBits.seed=NativeInterface.classicSeed(StaticBits.seed,StaticBits.map,orientation(a,StaticBits.map));
    }

    public static final class Tabs {
        private final MenuSkin skin;
        private final Button[] buttons=new Button[2];
        private final ClassicPreview preview;
        public Tabs(Activity a,Spinner maps) {
            skin=new MenuSkin(a);
            LinearLayout form=a.findViewById(R.id.setup_form_list);
            a.findViewById(R.id.setup_models).setVisibility(View.GONE);
            LinearLayout tabs=skin.row();
            CharSequence[] names=labels(a);
            for(int i=0;i<2;i++) {
                int pos=i;
                Button b=skin.button(names[i].toString(),()->maps.setSelection(pos));
                b.setMinHeight(0);
                b.setMinimumHeight(0);
                b.setPadding(skin.dp(4),0,skin.dp(4),0);
                b.setGravity(Gravity.CENTER);
                b.setSingleLine();
                b.setTextSize(12);
                b.setAutoSizeTextTypeUniformWithConfiguration(8,13,1,android.util.TypedValue.COMPLEX_UNIT_SP);
                LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);
                if(i>0)lp.leftMargin=skin.dp(6);
                tabs.addView(b,lp);
                buttons[i]=b;
            }
            LinearLayout.LayoutParams row=new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,skin.dp(36));
            row.bottomMargin=skin.dp(5);
            form.addView(tabs,0,row);
            preview=new ClassicPreview(a,form);
            select(maps.getSelectedItemPosition());
        }
        public void select(int slot) {
            preview.showMap(map(slot));
            for(int i=0;i<2;i++) {
                boolean chosen=i==slot;
                int accent=i==0?0xffdcbbff:0xff70f1df;
                buttons[i].setSelected(chosen);
                buttons[i].setTextColor(chosen?accent:0xffb2ced0);
                buttons[i].setBackground(skin.surface(chosen?(i==0?0xff35294b:0xff103c3d):0xff122832,9,
                    chosen?accent:0xff2e505a));
            }
        }
    }
}
