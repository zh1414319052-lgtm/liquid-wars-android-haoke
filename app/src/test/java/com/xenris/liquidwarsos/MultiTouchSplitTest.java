// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.app.Activity;
import android.content.Context;
import android.view.MotionEvent;
import android.view.View;
import android.widget.FrameLayout;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;

import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 28)
public class MultiTouchSplitTest {

    @Test
    public void singleFingerStaysWithCurrentModeUntilSecondBattleFingerArrives() {
        MultiTouchSplit s = new MultiTouchSplit();
        MultiTouchSplit.Action a = s.onEvent(MotionEvent.ACTION_DOWN, 0, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.forwardToChildren);
        assertFalse(a.dispatchSplit);
        assertFalse(s.splitActive());

        a = s.onEvent(MotionEvent.ACTION_MOVE, 0, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.forwardToChildren);
        assertFalse(a.dispatchSplit);

        a = s.onEvent(MotionEvent.ACTION_UP, 0, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.forwardToChildren);
        assertTrue(a.resetAfter);
    }

    @Test
    public void secondBattleFingerCancelsSingleModeAndActivatesSplit() {
        MultiTouchSplit s = new MultiTouchSplit();
        s.onEvent(MotionEvent.ACTION_DOWN, 3, MultiTouchSplit.Role.BATTLE, -1, false, true, false);
        MultiTouchSplit.Action a = s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 7, MultiTouchSplit.Role.BATTLE, -1, false, true, false);
        assertTrue(s.splitActive());
        assertTrue(a.cancelChildren);
        assertTrue(a.dispatchSplit);
        assertFalse(a.forwardToChildren);
        assertEquals(2, s.battleCount());

        // Move keeps dispatching split targets.
        a = s.onEvent(MotionEvent.ACTION_MOVE, 7, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.dispatchSplit);
        assertFalse(a.forwardToChildren);

        // Lifting first finger leaves second finger active in split stream.
        a = s.onEvent(MotionEvent.ACTION_POINTER_UP, 3, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.dispatchSplit);
        assertFalse(a.forceEndTouch);
        assertEquals(1, s.battleCount());
        assertEquals(7, s.battleIds()[0]);

        // Adding a third finger re-splits seamlessly.
        a = s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 11, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.dispatchSplit);
        assertFalse(a.cancelChildren);
        assertEquals(2, s.battleCount());

        // Lifting second then third preserves last finger destination on ACTION_UP.
        a = s.onEvent(MotionEvent.ACTION_POINTER_UP, 7, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.dispatchSplit);
        assertEquals(1, s.battleCount());

        a = s.onEvent(MotionEvent.ACTION_UP, 11, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.dispatchSplit);
        assertTrue(a.forceEndTouch);
        assertEquals(11, a.finalBattlePointerId);
        assertTrue(a.resetAfter);
    }

    @Test
    public void stickPlusActiveItemDoesNotTriggerSplitButThirdFingerDoes() {
        MultiTouchSplit s = new MultiTouchSplit();
        s.onEvent(MotionEvent.ACTION_DOWN, 3, MultiTouchSplit.Role.BATTLE, -1, false, true, false);

        // Second finger taps Cleanse (slot 1): stays in single-finger joystick + item mode.
        MultiTouchSplit.Action a = s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 7, MultiTouchSplit.Role.ACTIVE_ITEM, 1, false, true, false);
        assertFalse(s.splitActive());
        assertTrue(a.forwardToChildren);
        assertEquals(1, s.battleCount());
        assertEquals(7, s.itemPointerId());

        // Release Cleanse while still holding stick: forwarded to JoystickOverlay, not double-triggered.
        a = s.onEvent(MotionEvent.ACTION_POINTER_UP, 7, MultiTouchSplit.Role.ACTIVE_ITEM, 1, false, true, false);
        assertTrue(a.forwardToChildren);
        assertEquals(-1, a.triggerItemSlot);
        assertFalse(s.splitActive());

        // Now press Cleanse again and add a third finger on the battlefield: triggers split while keeping Cleanse tracked.
        s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 8, MultiTouchSplit.Role.ACTIVE_ITEM, 1, false, true, false);
        a = s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 9, MultiTouchSplit.Role.BATTLE, -1, false, true, false);
        assertTrue(s.splitActive());
        assertTrue(a.cancelChildren);
        assertTrue(a.dispatchSplit);
        assertEquals(2, s.battleCount());

        // Releasing Cleanse during split triggers slot 1 once without breaking split.
        a = s.onEvent(MotionEvent.ACTION_POINTER_UP, 8, MultiTouchSplit.Role.ACTIVE_ITEM, 1, false, false, false);
        assertEquals(1, a.triggerItemSlot);
        assertFalse(a.dispatchSplit);
        assertEquals(2, s.battleCount());
    }

    @Test
    public void lastBattleFingerLiftedBeforeItemFingerPreservesBattlePoint() {
        MultiTouchSplit s = new MultiTouchSplit();
        s.onEvent(MotionEvent.ACTION_DOWN, 1, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 2, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 3, MultiTouchSplit.Role.ACTIVE_ITEM, 0, false, false, false);

        // Lift pointer 1 -> pointer 2 remains.
        MultiTouchSplit.Action a = s.onEvent(MotionEvent.ACTION_POINTER_UP, 1, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.dispatchSplit);
        assertFalse(a.forceEndTouch);

        // Lift pointer 2 (last battle finger) while item pointer 3 is still held -> preserves pointer 2 and ends camera touch.
        a = s.onEvent(MotionEvent.ACTION_POINTER_UP, 2, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertTrue(a.dispatchSplit);
        assertTrue(a.forceEndTouch);
        assertEquals(2, a.finalBattlePointerId);
        assertEquals(0, s.battleCount());

        // Finally lift item pointer 3 -> triggers freeze (slot 0), does NOT overwrite battle target.
        a = s.onEvent(MotionEvent.ACTION_UP, 3, MultiTouchSplit.Role.ACTIVE_ITEM, 0, false, false, false);
        assertFalse(a.dispatchSplit);
        assertEquals(0, a.triggerItemSlot);
        assertTrue(a.resetAfter);
    }

    @Test
    public void hudStartOrModalContextNeverHijacksMultiTouch() {
        MultiTouchSplit s = new MultiTouchSplit();
        MultiTouchSplit.Action a = s.onEvent(MotionEvent.ACTION_DOWN, 0, MultiTouchSplit.Role.HUD, -1, false, false, false);
        assertTrue(s.startedOnUi());
        assertTrue(a.forwardToChildren);

        a = s.onEvent(MotionEvent.ACTION_POINTER_DOWN, 1, MultiTouchSplit.Role.BATTLE, -1, false, false, false);
        assertFalse(s.splitActive());
        assertTrue(a.forwardToChildren);

        // Modal open (e.g. expanded map pinch-to-zoom) must always pass straight through.
        MultiTouchSplit modal = new MultiTouchSplit();
        a = modal.onEvent(MotionEvent.ACTION_DOWN, 0, MultiTouchSplit.Role.BATTLE, -1, true, false, false);
        assertTrue(a.forwardToChildren);
        a = modal.onEvent(MotionEvent.ACTION_POINTER_DOWN, 1, MultiTouchSplit.Role.BATTLE, -1, true, false, false);
        assertTrue(a.forwardToChildren);
        assertFalse(modal.splitActive());
    }

    @Test
    public void touchTargetsFilteredOffsetAndMidGestureCameraBeginTouch() {
        WorldCamera cam = new WorldCamera();
        cam.viewport(2.0f);
        cam.world(1600, 960, 54, 0, false, 800, 480);
        short[] xs = new short[5], ys = new short[5];

        // Mid-gesture takeover (ACTION_POINTER_DOWN without prior ACTION_DOWN to TouchTargets):
        // pointer 5 at left margin (offsetX = 100 -> localX = -20 clamped to left), pointer 9 inside view, pointer 12 excluded (item).
        MotionEvent down2 = obtain(MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                new int[]{5, 9, 12}, new float[]{80, 500, 880}, new float[]{250, 150, 460});
        try {
            boolean ok = TouchTargets.update(down2, 800, 400, xs, ys, cam, 100f, 50f, new int[]{5, 9}, 2, false);
            assertTrue(ok);
            assertTrue(xs[0] >= 0 && xs[1] > xs[0]);
            assertEquals(-1, xs[2]);
            assertTrue("camera tracks first finger even on mid-gesture takeover", cam.touching());
        } finally {
            down2.recycle();
        }

        // Lift pointer 9: pointer 5 MUST remain tracked in WorldCamera!
        MotionEvent up9 = obtain(MotionEvent.ACTION_POINTER_UP | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                new int[]{5, 9}, new float[]{80, 500}, new float[]{250, 150});
        try {
            boolean ok = TouchTargets.update(up9, 800, 400, xs, ys, cam, 100f, 50f, new int[]{5}, 1, false);
            assertTrue(ok);
            assertTrue(xs[0] >= 0);
            assertEquals(-1, xs[1]);
            assertTrue("remaining first finger keeps camera touch projection active", cam.touching());
        } finally {
            up9.recycle();
        }

        // Lift pointer 5 as last battle finger while another pointer still exists (forceEndTouch=true).
        MotionEvent up5 = obtain(MotionEvent.ACTION_POINTER_UP,
                new int[]{5, 12}, new float[]{300, 880}, new float[]{250, 460});
        try {
            boolean ok = TouchTargets.update(up5, 800, 400, xs, ys, cam, 100f, 50f, new int[]{5}, 1, true);
            assertTrue(ok);
            assertTrue(xs[0] >= 0);
            assertEquals(-1, xs[1]);
            assertFalse("forceEndTouch ends camera touch projection", cam.touching());
        } finally {
            up5.recycle();
        }
    }

    @Test
    public void touchTargetsFilteredSupportsFiveAndSixthReplacement() {
        short[] xs = new short[5], ys = new short[5];
        int[] ids = new int[]{0, 1, 2, 3, 4, 5};
        float[] px = new float[]{100, 200, 300, 400, 500, 600};
        float[] py = new float[]{200, 200, 200, 200, 200, 200};
        MotionEvent up2 = obtain(MotionEvent.ACTION_POINTER_UP | (2 << MotionEvent.ACTION_POINTER_INDEX_SHIFT), ids, px, py);
        try {
            boolean ok = TouchTargets.update(up2, 800, 480, xs, ys, null, 0f, 0f, new int[]{0, 1, 3, 4, 5}, 5, false);
            assertTrue(ok);
            assertArrayEquals(new short[]{100, 200, 400, 500, 600}, xs);
        } finally {
            up2.recycle();
        }
    }

    @Test
    public void battleTouchLayoutSplitsInStickModeAndBlocksSingleMapTap() {
        Context c = RuntimeEnvironment.getApplication();
        c.getSharedPreferences("battle-controls", 0).edit().putInt("command-mode", 3).apply(); // STICK mode

        BattleTouchLayout root = new BattleTouchLayout(c);
        MyGLSurfaceView surface = new MyGLSurfaceView(c);
        surface.setId(R.id.mySurfaceView);
        ItemOverlay items = new ItemOverlay(c, null);
        items.setId(R.id.item_overlay);
        TacticalOverlay tactical = new TacticalOverlay(c, null);
        tactical.setId(R.id.tactical_overlay);
        ExpeditionOverlay expedition = new ExpeditionOverlay(c, null);
        expedition.setId(R.id.expedition_overlay);
        JoystickOverlay joystick = new JoystickOverlay(c, null);
        joystick.setId(R.id.joystick_overlay);

        root.addView(surface, new FrameLayout.LayoutParams(800, 480));
        root.addView(items, new FrameLayout.LayoutParams(1000, 480));
        root.addView(tactical, new FrameLayout.LayoutParams(1000, 480));
        root.addView(expedition, new FrameLayout.LayoutParams(1000, 480));
        root.addView(joystick, new FrameLayout.LayoutParams(1000, 480));

        // Simulate classic 2D centered surface with 100px letterbox margins on left/right.
        root.layout(0, 0, 1000, 480);
        surface.layout(100, 0, 900, 480);
        items.layout(0, 0, 1000, 480);
        tactical.layout(0, 0, 1000, 480);
        expedition.layout(0, 0, 1000, 480);
        joystick.layout(0, 0, 1000, 480);

        List<short[]> sentX = new ArrayList<>();
        surface.setSurfaceCallbacks(new MyGLSurfaceView.SurfaceCallbacks() {
            @Override public void onControls(short[] x, short[] y) { sentX.add(x.clone()); }
            @Override public void onTouch(MotionEvent event) { fail("STICK mode single tap must not invoke onTouch"); }
        });

        // 1) Single tap on map in STICK mode -> blocked, no commands sent.
        MotionEvent singleDown = obtain(MotionEvent.ACTION_DOWN, new int[]{0}, new float[]{500}, new float[]{200});
        MotionEvent singleUp = obtain(MotionEvent.ACTION_UP, new int[]{0}, new float[]{500}, new float[]{200});
        root.dispatchTouchEvent(singleDown);
        root.dispatchTouchEvent(singleUp);
        singleDown.recycle();
        singleUp.recycle();
        assertTrue("single map tap stays blocked in STICK mode", sentX.isEmpty());

        // 2) Two fingers pressed (one even inside left letterbox/stick zone, one inside right stick zone) -> immediate 2-target split!
        MotionEvent twoDown0 = obtain(MotionEvent.ACTION_DOWN, new int[]{0}, new float[]{60}, new float[]{240});
        MotionEvent twoDown1 = obtain(MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                new int[]{0, 1}, new float[]{60, 820}, new float[]{240, 240});
        MotionEvent twoUp0 = obtain(MotionEvent.ACTION_POINTER_UP,
                new int[]{0, 1}, new float[]{60, 820}, new float[]{240, 240});
        MotionEvent twoUp1 = obtain(MotionEvent.ACTION_UP,
                new int[]{1}, new float[]{820}, new float[]{240});
        root.dispatchTouchEvent(twoDown0);
        assertTrue("first finger alone in STICK margin does not command", sentX.isEmpty());
        root.dispatchTouchEvent(twoDown1);
        assertEquals(1, sentX.size());
        assertEquals(0, sentX.get(0)[0]);     // left margin clamped to 0
        assertEquals(720, sentX.get(0)[1]);   // 820 - 100 offset = 720
        assertEquals(-1, sentX.get(0)[2]);

        root.dispatchTouchEvent(twoUp0);
        assertEquals(2, sentX.size());
        assertEquals(720, sentX.get(1)[0]);
        assertEquals(-1, sentX.get(1)[1]);

        root.dispatchTouchEvent(twoUp1);
        assertEquals(3, sentX.size());
        assertEquals(720, sentX.get(2)[0]);
        assertEquals(-1, sentX.get(2)[1]);

        twoDown0.recycle();
        twoDown1.recycle();
        twoUp0.recycle();
        twoUp1.recycle();
    }

    @Test
    public void battleTouchLayoutSplitsInTapDrawAndFollowModes() {
        Context c = RuntimeEnvironment.getApplication();
        for (int mode : new int[]{0, 1, 2}) {
            c.getSharedPreferences("battle-controls", 0).edit().putInt("command-mode", mode).apply();
            BattleTouchLayout root = new BattleTouchLayout(c);
            MyGLSurfaceView surface = new MyGLSurfaceView(c);
            surface.setId(R.id.mySurfaceView);
            ItemOverlay items = new ItemOverlay(c, null);
            items.setId(R.id.item_overlay);
            TacticalOverlay tactical = new TacticalOverlay(c, null);
            tactical.setId(R.id.tactical_overlay);
            ExpeditionOverlay expedition = new ExpeditionOverlay(c, null);
            expedition.setId(R.id.expedition_overlay);
            JoystickOverlay joystick = new JoystickOverlay(c, null);
            joystick.setId(R.id.joystick_overlay);

            root.addView(surface, new FrameLayout.LayoutParams(800, 480));
            root.addView(items, new FrameLayout.LayoutParams(800, 480));
            root.addView(tactical, new FrameLayout.LayoutParams(800, 480));
            root.addView(expedition, new FrameLayout.LayoutParams(800, 480));
            root.addView(joystick, new FrameLayout.LayoutParams(800, 480));

            root.layout(0, 0, 800, 480);
            surface.layout(0, 0, 800, 480);
            items.layout(0, 0, 800, 480);
            tactical.layout(0, 0, 800, 480);
            expedition.layout(0, 0, 800, 480);
            joystick.layout(0, 0, 800, 480);

            List<short[]> controlsX = new ArrayList<>();
            surface.setSurfaceCallbacks(new MyGLSurfaceView.SurfaceCallbacks() {
                @Override public void onControls(short[] x, short[] y) { controlsX.add(x.clone()); }
                @Override public void onTouch(MotionEvent event) { /* single-finger FOLLOW path */ }
            });

            MotionEvent d0 = obtain(MotionEvent.ACTION_DOWN, new int[]{0}, new float[]{150}, new float[]{200});
            MotionEvent d1 = obtain(MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{0, 1}, new float[]{150, 650}, new float[]{200, 300});
            MotionEvent d2 = obtain(MotionEvent.ACTION_POINTER_DOWN | (2 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{0, 1, 2}, new float[]{150, 650, 400}, new float[]{200, 300, 100});
            MotionEvent u2 = obtain(MotionEvent.ACTION_POINTER_UP | (2 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{0, 1, 2}, new float[]{150, 650, 400}, new float[]{200, 300, 100});
            MotionEvent u0 = obtain(MotionEvent.ACTION_POINTER_UP,
                    new int[]{0, 1}, new float[]{150, 650}, new float[]{200, 300});
            MotionEvent u1 = obtain(MotionEvent.ACTION_UP, new int[]{1}, new float[]{650}, new float[]{300});

            root.dispatchTouchEvent(d0);
            root.dispatchTouchEvent(d1);
            assertEquals("mode " + mode + " emits 2-finger split", 1, controlsX.size());
            assertEquals(150, controlsX.get(0)[0]);
            assertEquals(650, controlsX.get(0)[1]);
            assertEquals(-1, controlsX.get(0)[2]);

            root.dispatchTouchEvent(d2);
            assertEquals("mode " + mode + " expands to 3-finger split", 2, controlsX.size());
            assertEquals(400, controlsX.get(1)[2]);
            assertEquals(-1, controlsX.get(1)[3]);

            root.dispatchTouchEvent(u2);
            assertEquals("mode " + mode + " shrinks to 2 fingers", 3, controlsX.size());
            assertEquals(-1, controlsX.get(2)[2]);

            root.dispatchTouchEvent(u0);
            assertEquals("mode " + mode + " shrinks to 1 finger", 4, controlsX.size());
            assertEquals(650, controlsX.get(3)[0]);
            assertEquals(-1, controlsX.get(3)[1]);

            root.dispatchTouchEvent(u1);
            assertEquals("mode " + mode + " keeps final target on release", 5, controlsX.size());
            assertEquals(650, controlsX.get(4)[0]);
            assertEquals(-1, controlsX.get(4)[1]);
            assertEquals(3, tactical.selectedGroup());

            d0.recycle(); d1.recycle(); d2.recycle(); u2.recycle(); u0.recycle(); u1.recycle();
        }
    }

    @Test
    public void stickHeldThenSecondFingerOnRightPadSplitsAndResetsSquadToAll() throws Exception {
        Activity activity = Robolectric.buildActivity(Activity.class).create().start().resume().get();
        activity.getSharedPreferences("battle-controls", 0).edit().putInt("command-mode", 3).apply();
        StaticBits.team = 0;
        GardenSession.expeditionSeats = 0;

        BattleTouchLayout root = new BattleTouchLayout(activity);
        MyGLSurfaceView surface = new MyGLSurfaceView(activity);
        surface.setId(R.id.mySurfaceView);
        ItemOverlay items = new ItemOverlay(activity, null);
        items.setId(R.id.item_overlay);
        TacticalOverlay tactical = new TacticalOverlay(activity, null);
        tactical.setId(R.id.tactical_overlay);
        ExpeditionOverlay expedition = new ExpeditionOverlay(activity, null);
        expedition.setId(R.id.expedition_overlay);
        JoystickOverlay joystick = new JoystickOverlay(activity, null);
        joystick.setId(R.id.joystick_overlay);

        root.addView(surface, new FrameLayout.LayoutParams(960, 440));
        root.addView(items, new FrameLayout.LayoutParams(960, 440));
        root.addView(tactical, new FrameLayout.LayoutParams(960, 440));
        root.addView(expedition, new FrameLayout.LayoutParams(960, 440));
        root.addView(joystick, new FrameLayout.LayoutParams(960, 440));

        root.layout(0, 0, 960, 440);
        surface.layout(0, 0, 960, 440);
        items.layout(0, 0, 960, 440);
        tactical.layout(0, 0, 960, 440);
        expedition.layout(0, 0, 960, 440);
        joystick.layout(0, 0, 960, 440);

        // Inject a valid minimal OperationsSnapshot so JoystickOverlay.visible() and TacticalOverlay are active,
        // and simulate player having previously selected squad A (selected = 0).
        int[] rawSnap = new int[13 + 6 * (4 + 3 * 8)];
        rawSnap[0] = 0x4c574f50; // classic magic
        rawSnap[4] = 180;
        rawSnap[5] = 0; // 0 sites
        // Team 0: split=1, squad A has 200 units at (300, 200)
        int t0 = 13;
        rawSnap[t0] = 1;
        rawSnap[t0 + 4] = 200;
        rawSnap[t0 + 5] = 300;
        rawSnap[t0 + 6] = 200;
        Field snapField = TacticalOverlay.class.getDeclaredField("snap");
        snapField.setAccessible(true);
        snapField.set(tactical, new OperationsSnapshot(rawSnap));
        Field selField = TacticalOverlay.class.getDeclaredField("selected");
        selField.setAccessible(true);
        selField.setInt(tactical, 0);

        List<short[]> sentX = new ArrayList<>();
        surface.setSurfaceCallbacks(new MyGLSurfaceView.SurfaceCallbacks() {
            @Override public void onControls(short[] x, short[] y) { sentX.add(x.clone()); }
            @Override public void onTouch(MotionEvent event) { fail("STICK mode should not call onTouch"); }
        });

        // 1) Press left joystick pad alone -> JoystickOverlay owns the stick.
        joystick.frame(1_000_000_000L);
        float lx = joystick.padX(0), ly = joystick.padY(0);
        float rx = joystick.padX(1), ry = joystick.padY(1);
        MotionEvent d0 = obtain(MotionEvent.ACTION_DOWN, new int[]{3}, new float[]{lx}, new float[]{ly});
        root.dispatchTouchEvent(d0);
        assertTrue("single finger on left stick engages joystick", joystick.isStickHolding());
        assertEquals("single finger stick keeps squad A", 0, tactical.selectedGroup());

        // 2) Press second finger on right joystick pad -> immediately releases stick, resets squad to ALL, and splits to 2 targets!
        int countBeforeSplit = sentX.size();
        MotionEvent d1 = obtain(MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                new int[]{3, 7}, new float[]{lx, rx}, new float[]{ly, ry});
        root.dispatchTouchEvent(d1);
        assertFalse("joystick released on multi-finger split takeover", joystick.isStickHolding());
        assertEquals("multi-finger split resets selected squad to ALL", 3, tactical.selectedGroup());
        // Subsequent display frame must NOT clear the split targets because of the squad 0 -> 3 reset.
        joystick.frame(1_016_000_000L);
        Field vxField = ItemOverlay.class.getDeclaredField("visibleX");
        vxField.setAccessible(true);
        short[] visX = (short[]) vxField.get(items);
        assertTrue("visible split targets survive joystick.frame() after squad reset", visX[0] >= 0 && visX[1] >= 0);
        assertTrue("split emitted new multi-target controls", sentX.size() > countBeforeSplit);
        short[] last = sentX.get(sentX.size() - 1);
        assertTrue("two distinct targets emitted: " + last[0] + ", " + last[1], last[0] >= 0 && last[1] >= 0 && last[1] > last[0]);
        assertEquals(-1, last[2]);

        // 3) Release both fingers cleanly.
        MotionEvent u0 = obtain(MotionEvent.ACTION_POINTER_UP, new int[]{3, 7}, new float[]{lx, rx}, new float[]{ly, ry});
        MotionEvent u1 = obtain(MotionEvent.ACTION_UP, new int[]{7}, new float[]{rx}, new float[]{ry});
        root.dispatchTouchEvent(u0);
        root.dispatchTouchEvent(u1);
        short[] afterUp = sentX.get(sentX.size() - 1);
        assertTrue(afterUp[0] >= 0);
        assertEquals(-1, afterUp[1]);

        d0.recycle(); d1.recycle(); u0.recycle(); u1.recycle();
    }

    private static MotionEvent obtain(int action, int[] ids, float[] xs, float[] ys) {
        MotionEvent.PointerProperties[] pp = new MotionEvent.PointerProperties[ids.length];
        MotionEvent.PointerCoords[] pc = new MotionEvent.PointerCoords[ids.length];
        for (int i = 0; i < ids.length; i++) {
            pp[i] = new MotionEvent.PointerProperties();
            pp[i].id = ids[i];
            pp[i].toolType = MotionEvent.TOOL_TYPE_FINGER;
            pc[i] = new MotionEvent.PointerCoords();
            pc[i].x = xs[i];
            pc[i].y = ys[i];
            pc[i].pressure = 1f;
            pc[i].size = 1f;
        }
        return MotionEvent.obtain(0, 10, action, ids.length, pp, pc, 0, 0, 1f, 1f, 0, 0, 0, 0);
    }
}
