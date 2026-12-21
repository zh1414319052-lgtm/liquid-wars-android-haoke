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
import android.view.Window;


import com.xenris.liquidwarsos.R;

public class InstructionsActivity extends LocalizedActivity {
    private com.xenris.liquidwarsos.updates.MenuUpdateHost updates;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        try { requestWindowFeature(Window.FEATURE_NO_TITLE); } catch (Throwable ignored) {}

        setContentView(R.layout.instructions);
        ((android.widget.TextView)findViewById(R.id.release_attribution_text)).setText(
                getString(R.string.release_attribution,getString(R.string.ui_version)));
        android.widget.TextView rulesH=findViewById(R.id.instructions_rules_heading);
        if(rulesH!=null)rulesH.setText(com.xenris.liquidwarsos.BattleText.t("真实吞噬规则与 v2.16 玩法","Core capture rules & gameplay"));
        android.widget.TextView licH=findViewById(R.id.instructions_license_heading);
        if(licH!=null)licH.setText(com.xenris.liquidwarsos.BattleText.t("开源许可与归属","License & attribution"));
        updates=new com.xenris.liquidwarsos.updates.MenuUpdateHost(this,false);
        android.view.View checkBtn=findViewById(R.id.instructions_check_update);
        if(checkBtn!=null)checkBtn.setOnClickListener(v->updates.checkNow());
        android.view.View siteBtn=findViewById(R.id.instructions_website);
        if(siteBtn!=null)siteBtn.setOnClickListener(v->updates.openWebsite());
    }
    @Override public void onResume(){super.onResume();if(updates!=null)updates.resume();}
    @Override public void onPause(){if(updates!=null)updates.pause();super.onPause();}
    @Override public void onDestroy(){if(updates!=null)updates.close();super.onDestroy();}
}
