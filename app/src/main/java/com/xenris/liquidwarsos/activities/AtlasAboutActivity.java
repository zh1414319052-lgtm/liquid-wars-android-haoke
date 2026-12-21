// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import android.os.Bundle;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import com.xenris.liquidwarsos.BuildConfig;
import com.xenris.liquidwarsos.R;
import com.xenris.liquidwarsos.online.LobbyUi;
import com.xenris.liquidwarsos.updates.MenuUpdateHost;
import static com.xenris.liquidwarsos.BattleText.t;

/** Manual release checks and attribution, kept outside the game view. */
public final class AtlasAboutActivity extends LocalizedActivity {
    private MenuUpdateHost updates;
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        updates = new MenuUpdateHost(this, false);
        LobbyUi ui = new LobbyUi(this);
        LinearLayout layout = ui.column();
        layout.setBackgroundColor(0xff061828);
        int pad = ui.dp(20);
        layout.setPadding(pad, ui.dp(12), pad, ui.dp(12));
        LinearLayout header = ui.row();
        header.addView(ui.button(getString(R.string.ui_back), false, this::finish));
        TextView title = ui.heading(getString(R.string.app_name) + "   " + BuildConfig.VERSION_NAME);
        title.setPadding(pad, 0, 0, 0);
        header.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
        layout.addView(header);
        ScrollView scroll = new ScrollView(this);
        LinearLayout box = ui.column();
        scroll.addView(box);
        layout.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        updates.addAboutControls(box);
        ui.add(box, ui.heading(t("开源许可与归属", "License and attribution")), 21);
        TextView credit = ui.label(getString(R.string.release_attribution, BuildConfig.VERSION_NAME), 14, LobbyUi.INK, false);
        credit.setLineSpacing(ui.dp(3), 1f);
        credit.setTextIsSelectable(true);
        ui.add(box, credit, 10);
        String note = t("本版修改源码随安装包配套提供，详见《开源说明与许可证》。",
                        "For this build and its matching source, see the open source notice supplied with the APK.");
        ui.add(box, ui.label(note + "  Godot 4.7.2 · MIT", 13, LobbyUi.MUTED, false), 10);
        ui.gap(box, 20);
        setContentView(layout);
    }
    @Override protected void onResume(){super.onResume();updates.resume();}
    @Override protected void onPause(){updates.pause();super.onPause();}
    @Override protected void onDestroy(){if(updates!=null)updates.close();super.onDestroy();}
}
