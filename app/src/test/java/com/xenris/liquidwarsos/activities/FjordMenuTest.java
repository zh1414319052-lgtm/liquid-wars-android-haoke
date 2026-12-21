// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import android.content.Intent;
import android.view.View;
import android.view.ViewGroup;
import android.graphics.Rect;
import com.xenris.liquidwarsos.R;
import com.xenris.liquidwarsos.BuildConfig;
import com.xenris.liquidwarsos.updates.UpdateAppIdentity;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.android.controller.ActivityController;
import org.robolectric.annotation.Config;

import static org.junit.Assert.*;
import static org.robolectric.Shadows.shadowOf;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 34, qualifiers = "zh-rCN-w792dp-h360dp-land-xxhdpi")
public class FjordMenuTest {
    @Test public void localPlaytestIsSeparateFromTheProductionUpdateChannel() {
        assertEquals("com.xenris.liquidwarsos.haoke.atlas",BuildConfig.APPLICATION_ID);
        assertNull(UpdateAppIdentity.channel(BuildConfig.APPLICATION_ID));
        assertNull(UpdateAppIdentity.channel(BuildConfig.APPLICATION_ID+".lite"));
    }
    private static Rect bounds(View root, View v){
        Rect rect=new Rect();
        v.getDrawingRect(rect);
        ((ViewGroup)root).offsetDescendantRectToMyCoords(v,rect);
        return rect;
    }

    @Test public void allThreePlayButtonsFitAndOpenTheirOwnModes() {
        ActivityController<MainMenuActivity> c=Robolectric.buildActivity(MainMenuActivity.class).create().start();
        MainMenuActivity a=c.get();
        View root=a.findViewById(R.id.ui_root);
        root.measure(View.MeasureSpec.makeMeasureSpec(2376,View.MeasureSpec.EXACTLY),
                     View.MeasureSpec.makeMeasureSpec(1080,View.MeasureSpec.EXACTLY));
        root.layout(0,0,2376,1080);
        View ice=a.findViewById(R.id.menu_fjord),classic=a.findViewById(R.id.menu_single);
        assertTrue(ice.isClickable() && classic.isClickable());
        assertTrue(ice.getHeight()>94 && classic.getHeight()>86);
        // The classic shortcuts now share a horizontal row. Compare all
        // three hit targets in root coordinates, including the row offset.
        View pair=a.findViewById(R.id.menu_classics);
        assertTrue(pair.isClickable() && pair.getHeight()>86);
        Rect top=bounds(root,ice),featured=bounds(root,pair),all=bounds(root,classic);
        assertTrue(top.bottom<=Math.min(featured.top,all.top));
        assertTrue(featured.right<=all.left);
        assertTrue(featured.width()>=170 && all.width()>=170);
        assertTrue(featured.bottom<=1080 && all.bottom<=1080);
        assertTrue(featured.left>=0 && all.right<=2376);
        assertTrue(classic.getBottom()<=((View)classic.getParent()).getHeight());
        assertTrue(ice.performClick());
        Intent i=shadowOf(a).getNextStartedActivity();
        assertEquals(FjordActivity.class.getName(),i.getComponent().getClassName());
        assertTrue(classic.performClick());
        Intent old=shadowOf(a).getNextStartedActivity();
        assertEquals(SinglePlayerGameSetupActivity.class.getName(),old.getComponent().getClassName());
        assertFalse(old.hasExtra("classic_pair"));
        assertTrue(pair.performClick());
        Intent two=shadowOf(a).getNextStartedActivity();
        assertEquals(SinglePlayerGameSetupActivity.class.getName(),two.getComponent().getClassName());
        assertTrue(two.getBooleanExtra("classic_pair",false));
        c.stop().destroy();
    }
}
