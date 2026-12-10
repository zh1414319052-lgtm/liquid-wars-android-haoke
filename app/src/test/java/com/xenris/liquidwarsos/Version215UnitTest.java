// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.content.Context;
import android.view.MotionEvent;

import com.xenris.liquidwarsos.cloud.ModelProviders;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

import java.util.Arrays;

import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
public class Version215UnitTest {

    @Test
    public void hudBrushFirstFingerStillAllowsTwoBattleFingersToSplit() {
        MultiTouchSplit s = new MultiTouchSplit();
        MultiTouchSplit.Action a0 = s.onEvent(MotionEvent.ACTION_DOWN, 0, MultiTouchSplit.Role.HUD, -1, false, false, false);
        assertTrue(a0.forwardToChildren);
        assertFalse(a0.dispatchSplit);

        MultiTouchSplit.Action a1 = s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 1, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertFalse("single battle finger after HUD still does not split", a1.dispatchSplit);

        MultiTouchSplit.Action a2 = s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 2, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue("second battle finger breaks out of edge HUD and activates split", a2.dispatchSplit);
        assertTrue(a2.cancelChildren);
        assertTrue(s.splitActive());
        assertEquals(2, s.battleCount());
    }

    @Test
    public void classic2DCameraSupportsZoomAndFollow() {
        WorldCamera cam = new WorldCamera();
        cam.world(800, 480, 1, 0, false, 400, 240);
        assertFalse(cam.classicZoomed());
        assertEquals(800f, cam.viewWidth, 0.01f);

        cam.setClassicZoom(1.75f);
        assertTrue(cam.classicZoomed());
        assertFalse(cam.overview);
        assertTrue(cam.following);
        assertEquals(800f / 1.75f, cam.viewWidth, 0.5f);
        assertEquals(480f / 1.75f, cam.viewHeight, 0.5f);
    }

    @Test
    public void visualPrefsPersistAcrossReload() {
        Context c = RuntimeEnvironment.getApplication();
        BattleVisualPrefs p = new BattleVisualPrefs();
        p.defaults();
        p.cycleZoom();
        p.cycleParticle();
        p.cycleTouchOffset();
        p.toggleHudFade();
        p.save(c.getSharedPreferences(BattleVisualPrefs.PREFS, 0));

        BattleVisualPrefs loaded = new BattleVisualPrefs();
        loaded.load(c.getSharedPreferences(BattleVisualPrefs.PREFS, 0));
        assertEquals(1, loaded.zoomIndex);
        assertEquals(1, loaded.particleIndex);
        assertEquals(2, loaded.touchOffsetIndex);
        assertFalse(loaded.hudAutoFade);
    }

    @Test
    public void modelFallbackDoesNotFreezeTeamWhileWaiting() {
        AiController ai = new AiController(AiDifficulty.CLASSIC);
        short[][] xs = new short[6][5];
        short[][] ys = new short[6][5];
        for (int t = 0; t < 6; t++) {
            Arrays.fill(xs[t], (short) -1);
            Arrays.fill(ys[t], (short) -1);
            xs[t][0] = 300;
            ys[t][0] = 200;
        }
        ai.setModelFallback(true);
        ai.setModelInputs(1 << 1, 0, new short[60]);
        ai.applyModelInputs(xs, ys, 1 << 1);
        assertEquals("fallback keeps existing local target instead of freezing", 300, xs[1][0]);

        ai.setModelFallback(false);
        ai.applyModelInputs(xs, ys, 1 << 1);
        assertEquals("strict mode freezes team when no model reply", AiController.MODEL_IDLE, xs[1][0]);
    }

    @Test
    public void deepSeekRecommendationAvoidsSlowReasonerModels() {
        String pick = ModelProviders.recommend(Arrays.asList("deepseek-reasoner", "deepseek-r1", "deepseek-chat"));
        assertEquals("deepseek-chat", pick);
    }

    @Test
    public void masterDifficultyIsValidAndMatchesStringArrays() {
        assertEquals(AiDifficulty.MASTER, AiDifficulty.valid(AiDifficulty.MASTER));
        assertEquals(AiDifficulty.CLASSIC, AiDifficulty.valid(99));
        assertEquals(AiDifficulty.CLASSIC, AiDifficulty.valid(-1));
        Context c = RuntimeEnvironment.getApplication();
        String[] opts = c.getResources().getStringArray(R.array.ai_difficulty_options);
        String[] roomLabels = c.getResources().getStringArray(R.array.ai_room_labels);
        assertEquals(4, opts.length);
        assertEquals(4, roomLabels.length);
        assertFalse(c.getString(R.string.ai_master_description).trim().isEmpty());
        assertTrue("active-item command -5 must pass AI controller gate", AiController.isValidPlannedSlot((short) -5, (short) 35));
        assertTrue("normal coordinate passes gate", AiController.isValidPlannedSlot((short) 120, (short) 80));
        assertFalse("unset slot is rejected", AiController.isValidPlannedSlot((short) -1, (short) -1));
    }
}
