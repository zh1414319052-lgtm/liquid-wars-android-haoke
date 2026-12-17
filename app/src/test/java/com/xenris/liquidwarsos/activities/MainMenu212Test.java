package com.xenris.liquidwarsos.activities;

import android.content.Intent;
import android.view.View;
import com.xenris.liquidwarsos.R;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.android.controller.ActivityController;
import org.robolectric.annotation.Config;

import static org.junit.Assert.*;
import static org.robolectric.Shadows.shadowOf;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 34, qualifiers = "en-rUS-w960dp-h432dp-land")
public class MainMenu212Test {
    @Test
    public void styleAHeroMatrixAndNavigationStillUseExistingModes() {
        ActivityController<MainMenuActivity> c = Robolectric.buildActivity(MainMenuActivity.class).create().start();
        MainMenuActivity a = c.get();
        View root = a.findViewById(R.id.ui_root);
        int width = 1920, height = 864;
        root.measure(View.MeasureSpec.makeMeasureSpec(width, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(height, View.MeasureSpec.EXACTLY));
        root.layout(0, 0, width, height);

        View single = a.findViewById(R.id.menu_single);
        View conquest = a.findViewById(R.id.menu_conquest);
        View large = a.findViewById(R.id.menu_large);
        View garden = a.findViewById(R.id.garden_trial);
        View spectate = a.findViewById(R.id.menu_spectate);
        View sandbox = a.findViewById(R.id.menu_sandbox);

        // Hero CTA visible and inside left column; Row 1 = conquest + large; Row 2 = garden + spectate + sandbox
        assertTrue(single.getWidth() > 0 && single.getHeight() > 0);
        assertEquals(conquest.getHeight(), large.getHeight());
        assertEquals(conquest.getTop(), large.getTop());
        assertEquals(garden.getHeight(), spectate.getHeight());
        assertEquals(spectate.getHeight(), sandbox.getHeight());
        assertEquals(garden.getTop(), spectate.getTop());
        assertEquals(spectate.getTop(), sandbox.getTop());
        assertEquals(a.findViewById(R.id.menu_notes).getTop(), a.findViewById(R.id.support_game).getTop());
        assertEquals(a.findViewById(R.id.menu_help).getTop(), a.findViewById(R.id.support_game).getTop());

        conquest.performClick();
        assertEquals(1, shadowOf(a).getNextStartedActivity().getIntExtra("presetOperationsMode", -1));
        large.performClick();
        Intent i = shadowOf(a).getNextStartedActivity();
        assertTrue(i.getBooleanExtra("largeMode", false));
        spectate.performClick();
        assertTrue(shadowOf(a).getNextStartedActivity().getBooleanExtra("spectatorSetup", false));
        a.findViewById(R.id.support_game).performClick();
        assertEquals(GameSupportActivity.class.getName(),
                shadowOf(a).getNextStartedActivity().getComponent().getClassName());
        c.stop().destroy();
    }

    @Test
    public void instructionsAndSetupActivitiesOpenWithoutCrash() {
        ActivityController<InstructionsActivity> ic = Robolectric.buildActivity(InstructionsActivity.class).create().start().resume();
        InstructionsActivity ia = ic.get();
        assertNotNull(ia.findViewById(R.id.release_attribution_text));
        assertNotNull(ia.findViewById(R.id.instructions_check_update));
        assertNotNull(ia.findViewById(R.id.instructions_website));
        ic.pause().stop().destroy();

        ActivityController<SinglePlayerGameSetupActivity> sc = Robolectric.buildActivity(SinglePlayerGameSetupActivity.class).create().start();
        SinglePlayerGameSetupActivity sa = sc.get();
        assertNotNull(sa.findViewById(R.id.map_name_badge));
        assertNotNull(sa.findViewById(R.id.tactical_box));
        assertNotNull(sa.findViewById(R.id.start_button));
        assertNotNull(sa.findViewById(R.id.spectate_button));
        sc.stop().destroy();
    }

    @Test
    @Config(sdk = 34, qualifiers = "zh-rCN-w792dp-h360dp-land-xxhdpi")
    public void compactLandscapeShowsWifiAndBluetoothWithoutClipping() {
        ActivityController<MainMenuActivity> c = Robolectric.buildActivity(MainMenuActivity.class).create().start();
        MainMenuActivity a = c.get();
        View root = a.findViewById(R.id.ui_root);
        int width = 2376, height = 1080;
        root.measure(View.MeasureSpec.makeMeasureSpec(width, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(height, View.MeasureSpec.EXACTLY));
        root.layout(0, 0, width, height);
        View wifi = a.findViewById(R.id.menu_wifi);
        View bt = a.findViewById(R.id.menu_bluetooth);
        View right = (View) wifi.getParent().getParent();
        View scroll = (View) right.getParent();
        assertTrue("Wi-Fi chip height must be >= 96px, got " + wifi.getHeight(), wifi.getHeight() >= 96);
        assertTrue("BT chip height must be >= 96px, got " + bt.getHeight(), bt.getHeight() >= 96);
        assertTrue("Right matrix height " + right.getHeight() + " must fit scroll viewport " + scroll.getHeight(),
                right.getHeight() <= scroll.getHeight());
        c.stop().destroy();
    }
}
