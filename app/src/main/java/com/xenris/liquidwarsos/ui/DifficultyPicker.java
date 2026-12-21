// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.ui;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.view.View;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.Spinner;
import android.widget.TextView;
import com.xenris.liquidwarsos.AiDifficulty;
import com.xenris.liquidwarsos.R;
import com.xenris.liquidwarsos.StaticBits;

public final class DifficultyPicker {
    private DifficultyPicker() {}
    public static void bind(Activity activity,boolean room,Runnable changed) {
        SharedPreferences prefs=activity.getSharedPreferences("ai_difficulty",Context.MODE_PRIVATE);
        String key=room?"room":com.xenris.liquidwarsos.ClassicPair.active(activity)?"featured":"solo";
        int selected=AiDifficulty.valid(prefs.getInt(key,AiDifficulty.CLASSIC));
        StaticBits.aiDifficulty=selected;
        Spinner spinner=activity.findViewById(R.id.difficulty_spinner);
        TextView description=activity.findViewById(R.id.difficulty_description);
        int itemLayout="inline".equals(spinner.getTag())?R.layout.ui_spinner_item_right:R.layout.ui_spinner_item;
        ArrayAdapter<CharSequence> adapter=ArrayAdapter.createFromResource(activity,R.array.ai_difficulty_options,itemLayout);
        adapter.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
        spinner.setAdapter(adapter);spinner.setSelection(selected);
        description.setText(description(selected));
        spinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            @Override public void onNothingSelected(AdapterView<?> parent) {}
            @Override public void onItemSelected(AdapterView<?> parent,View view,int position,long id) {
                int value=AiDifficulty.valid(position);description.setText(description(value));
                if(StaticBits.aiDifficulty==value)return;
                StaticBits.aiDifficulty=value;prefs.edit().putInt(key,value).apply();
                if(changed!=null)changed.run();
            }
        });
    }
    private static int description(int level) {
        if (level == AiDifficulty.RELAXED) return R.string.ai_relaxed_description;
        if (level == AiDifficulty.HARD) return R.string.ai_hard_description;
        if (level == AiDifficulty.MASTER) return R.string.ai_master_description;
        return R.string.ai_classic_description;
    }
}
