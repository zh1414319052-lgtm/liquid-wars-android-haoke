// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Rect;
import android.os.SystemClock;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.xenris.liquidwarsos.activities.GameActivity;
import org.junit.After;
import org.junit.Assert;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;

import java.io.File;
import java.io.FileOutputStream;
import java.lang.reflect.Field;
import java.util.Arrays;

/** Real multi-finger touch verification on MuMu across TAP, DRAW, FOLLOW, STICK and large map. */
@RunWith(AndroidJUnit4.class)
public class MultiTouchSplitDeviceTest {
    private final Instrumentation inst = InstrumentationRegistry.getInstrumentation();
    private final Context c = inst.getTargetContext();
    private JoystickOverlay joy;
    private TacticalOverlay orders;
    private ItemOverlay items;
    private MyGLSurfaceView surface;
    private final Rect area = new Rect();
    private float dp;
    private int[] injectedIds = new int[0];
    private float[] injectedXY = new float[0];

    private void ui(Runnable r) { inst.runOnMainSync(r); }

    private void event(long down, int action, int[] ids, float... xy) {
        MotionEvent.PointerProperties[] pp = new MotionEvent.PointerProperties[ids.length];
        MotionEvent.PointerCoords[] pc = new MotionEvent.PointerCoords[ids.length];
        for (int i = 0; i < ids.length; i++) {
            pp[i] = new MotionEvent.PointerProperties();
            pp[i].id = ids[i];
            pp[i].toolType = MotionEvent.TOOL_TYPE_FINGER;
            pc[i] = new MotionEvent.PointerCoords();
            pc[i].x = area.left + xy[i * 2];
            pc[i].y = area.top + xy[i * 2 + 1];
            pc[i].pressure = 1f;
            pc[i].size = 1f;
        }
        MotionEvent e = MotionEvent.obtain(down, SystemClock.uptimeMillis(), action, ids.length, pp, pc,
                0, 0, 1f, 1f, -1, 0, InputDevice.SOURCE_TOUCHSCREEN, 0);
        boolean ok = inst.getUiAutomation().injectInputEvent(e, true);
        e.recycle();
        Assert.assertTrue("inject failed action=" + action, ok);
        int masked = action & MotionEvent.ACTION_MASK;
        if (masked == MotionEvent.ACTION_UP || masked == MotionEvent.ACTION_CANCEL) {
            injectedIds = new int[0];
            injectedXY = new float[0];
        } else if (masked == MotionEvent.ACTION_POINTER_UP) {
            int removed = (action & MotionEvent.ACTION_POINTER_INDEX_MASK) >> MotionEvent.ACTION_POINTER_INDEX_SHIFT;
            injectedIds = new int[ids.length - 1];
            injectedXY = new float[injectedIds.length * 2];
            for (int i = 0, k = 0; i < ids.length; i++) {
                if (i != removed) {
                    injectedIds[k] = ids[i];
                    injectedXY[k * 2] = xy[i * 2];
                    injectedXY[k * 2 + 1] = xy[i * 2 + 1];
                    k++;
                }
            }
        } else {
            injectedIds = ids.clone();
            injectedXY = xy.clone();
        }
    }

    private void tap(float x, float y) {
        long t = SystemClock.uptimeMillis();
        event(t, MotionEvent.ACTION_DOWN, new int[]{0}, x, y);
        event(t, MotionEvent.ACTION_UP, new int[]{0}, x, y);
        SystemClock.sleep(160);
    }

    private short[] visibleX() {
        short[] out = new short[5];
        ui(() -> {
            try {
                Field f = ItemOverlay.class.getDeclaredField("visibleX");
                f.setAccessible(true);
                System.arraycopy((short[]) f.get(items), 0, out, 0, 5);
            } catch (Exception e) {
                throw new AssertionError(e);
            }
        });
        return out;
    }

    private int activeTargets() {
        short[] vx = visibleX();
        int n = 0;
        for (short v : vx) if (v >= 0) n++;
        return n;
    }

    private float[] point() {
        float[] r = new float[2];
        ui(() -> { r[0] = joy.cursor().x(); r[1] = joy.cursor().y(); });
        return r;
    }

    private float[] pad(int side) {
        float[] r = new float[2];
        ui(() -> { r[0] = joy.padX(side); r[1] = joy.padY(side); });
        return r;
    }

    private float[] armyScreenXY() {
        float[] r = new float[2];
        ui(() -> {
            OperationsSnapshot s = orders.facts();
            int b = s.group(StaticBits.team, 0);
            int wx = s.raw[b + 1], wy = s.raw[b + 2];
            r[0] = surface.getLeft() + surface.camera.screenX(wx, surface.getWidth());
            r[1] = surface.getTop() + surface.camera.screenY(wy, surface.getHeight());
        });
        return r;
    }

    private void shot(String name) throws Exception {
        Bitmap b = inst.getUiAutomation().takeScreenshot();
        Assert.assertNotNull("screenshot null for " + name, b);
        File f = new File(c.getExternalFilesDir(null), name + ".png");
        try (FileOutputStream out = new FileOutputStream(f)) {
            b.compress(Bitmap.CompressFormat.PNG, 100, out);
        }
        b.recycle();
    }

    private void bind(ActivityScenario<GameActivity> scene) {
        scene.onActivity(a -> {
            joy = a.findViewById(R.id.joystick_overlay);
            orders = a.findViewById(R.id.tactical_overlay);
            items = a.findViewById(R.id.item_overlay);
            surface = a.findViewById(R.id.mySurfaceView);
            joy.getGlobalVisibleRect(area);
            dp = c.getResources().getDisplayMetrics().density;
        });
        long end = SystemClock.uptimeMillis() + 20000;
        boolean[] ready = {false};
        while (!ready[0] && SystemClock.uptimeMillis() < end) {
            ui(() -> ready[0] = joy.hasWindowFocus()
                    && orders.facts() != null
                    && ((View) joy.getParent()).findViewById(R.id.match_intro).getVisibility() != View.VISIBLE);
            SystemClock.sleep(100);
        }
        Assert.assertTrue("battle ready", ready[0]);
        clearInjectedStream();
    }

    @Before
    public void clearInjectedStream() {
        if (injectedIds.length == 0) return;
        MotionEvent.PointerProperties[] pp = new MotionEvent.PointerProperties[injectedIds.length];
        MotionEvent.PointerCoords[] pc = new MotionEvent.PointerCoords[injectedIds.length];
        for (int i = 0; i < injectedIds.length; i++) {
            pp[i] = new MotionEvent.PointerProperties();
            pp[i].id = injectedIds[i];
            pp[i].toolType = MotionEvent.TOOL_TYPE_FINGER;
            pc[i] = new MotionEvent.PointerCoords();
            pc[i].x = area.left + injectedXY[i * 2];
            pc[i].y = area.top + injectedXY[i * 2 + 1];
        }
        long t = SystemClock.uptimeMillis();
        MotionEvent e = MotionEvent.obtain(t, t, MotionEvent.ACTION_CANCEL, injectedIds.length, pp, pc,
                0, 0, 1f, 1f, -1, 0, InputDevice.SOURCE_TOUCHSCREEN, 0);
        inst.getUiAutomation().injectInputEvent(e, true);
        e.recycle();
        injectedIds = new int[0];
        injectedXY = new float[0];
    }

    @After
    public void endInjectedStream() { clearInjectedStream(); }

    private void init(int map, int dots) {
        GardenSession.active = false;
        GardenSession.expeditionSeats = 0;
        StaticBits.init();
        StaticBits.map = map;
        StaticBits.seed = 214;
        StaticBits.dotsPerTeam = dots;
        StaticBits.timeLimit = 240;
        StaticBits.operationsMode = 0;
        StaticBits.alliances = AllianceRules.solo();
    }

    private void setMode(int mode) {
        c.getSharedPreferences("battle-controls", 0).edit().putInt("command-mode", mode).apply();
    }

    @Test
    public void stickModeTwoPadsAndThreeFingersAndSingleTapGuard() throws Exception {
        SharedPreferences pref = c.getSharedPreferences("battle-controls", 0);
        JoystickPlacement layout = new JoystickPlacement();
        layout.defaults();
        layout.save(pref);

        setMode(3); // STICK
        init(0, 1200);
        try (ActivityScenario<GameActivity> scene = ActivityScenario.launch(new Intent(c, GameActivity.class))) {
            bind(scene);
            float[] l = pad(0), r = pad(1);
            float dx = joy.radius() * .5f;

            // Single left stick push sets cursor.
            long t = SystemClock.uptimeMillis();
            event(t, MotionEvent.ACTION_DOWN, new int[]{1}, l[0], l[1]);
            event(t, MotionEvent.ACTION_MOVE, new int[]{1}, l[0] + dx, l[1]);
            SystemClock.sleep(200);
            event(t, MotionEvent.ACTION_UP, new int[]{1}, l[0] + dx, l[1]);
            SystemClock.sleep(80);
            float[] afterStick = point();
            Assert.assertTrue("stick set target", items.followCursor.ready());

            // Single map tap in STICK mode must NOT move target.
            tap(area.width() * .55f, area.height() * .35f);
            Assert.assertArrayEquals("single map tap stays guarded in STICK mode", afterStick, point(), 0.01f);

            // Hold left stick, then press right stick -> immediate 2-finger split!
            t = SystemClock.uptimeMillis();
            event(t, MotionEvent.ACTION_DOWN, new int[]{3}, l[0], l[1]);
            SystemClock.sleep(100);
            Assert.assertTrue("left stick active before 2nd finger", joy.isStickHolding());
            event(t, MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{3, 7}, l[0], l[1], r[0], r[1]);
            SystemClock.sleep(300);
            Assert.assertFalse("stick yielded to multi-finger split", joy.isStickHolding());
            short[] splitX = visibleX();
            Assert.assertEquals("2 targets visible in STICK mode: " + Arrays.toString(splitX), 2, activeTargets());
            Assert.assertTrue("left/right split separated", Math.abs(splitX[1] - splitX[0]) > 200);

            // Add 3rd finger -> 3-finger split, then shrink 3 -> 2 -> 1 -> release keeps last target.
            float mx = area.width() * .5f, my = area.height() * .30f;
            event(t, MotionEvent.ACTION_POINTER_DOWN | (2 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{3, 7, 9}, l[0], l[1], r[0], r[1], mx, my);
            SystemClock.sleep(150);
            Assert.assertEquals("3 targets visible", 3, activeTargets());

            event(t, MotionEvent.ACTION_POINTER_UP | (2 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{3, 7, 9}, l[0], l[1], r[0], r[1], mx, my);
            SystemClock.sleep(80);
            Assert.assertEquals("shrink to 2 targets", 2, activeTargets());

            event(t, MotionEvent.ACTION_POINTER_UP, new int[]{3, 7}, l[0], l[1], r[0], r[1]);
            SystemClock.sleep(80);
            Assert.assertEquals("shrink to 1 target", 1, activeTargets());

            event(t, MotionEvent.ACTION_UP, new int[]{7}, r[0], r[1]);
            SystemClock.sleep(100);
            Assert.assertEquals("final lift keeps last target", 1, activeTargets());

            // Visually split the player army cleanly in half right around its own centroid in STICK mode!
            float[] cxy = armyScreenXY();
            float ax1 = Math.max(80 * dp, cxy[0] - 130 * dp);
            float ax2 = Math.min(area.width() - 80 * dp, cxy[0] + 130 * dp);
            float ay = Math.max(80 * dp, Math.min(area.height() - 120 * dp, cxy[1]));
            t = SystemClock.uptimeMillis();
            event(t, MotionEvent.ACTION_DOWN, new int[]{4}, ax1, ay);
            event(t, MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{4, 5}, ax1, ay, ax2, ay);
            SystemClock.sleep(900);
            Assert.assertEquals(2, activeTargets());
            shot("verify-stick-live-split");
            event(t, MotionEvent.ACTION_POINTER_UP, new int[]{4, 5}, ax1, ay, ax2, ay);
            event(t, MotionEvent.ACTION_UP, new int[]{5}, ax2, ay);
        }
    }

    @Test
    public void tapDrawAndSquadSplitResetMultiFinger() throws Exception {
        setMode(0); // TAP
        init(0, 1200);
        try (ActivityScenario<GameActivity> scene = ActivityScenario.launch(new Intent(c, GameActivity.class))) {
            bind(scene);
            float w = Math.min(42 * dp, (area.width() - 220 * dp) / 10f);

            // 1) In TAP mode, press SPLIT button (index 5) so squad A (0) is selected & stopped.
            tap(10 * dp + 5.5f * w, orders.controlsTop() + 15 * dp);
            SystemClock.sleep(200);
            Assert.assertEquals("SPLIT button selected squad A", 0, orders.selectedGroup());

            // Now press 2 fingers on left/right of army -> must split immediately & reset squad to ALL (3)!
            float[] cxy = armyScreenXY();
            float x1 = Math.max(80 * dp, cxy[0] - 120 * dp);
            float x2 = Math.min(area.width() - 80 * dp, cxy[0] + 120 * dp);
            float y = Math.max(80 * dp, Math.min(area.height() - 120 * dp, cxy[1]));
            long t = SystemClock.uptimeMillis();
            event(t, MotionEvent.ACTION_DOWN, new int[]{2}, x1, y);
            SystemClock.sleep(60);
            event(t, MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{2, 5}, x1, y, x2, y);
            SystemClock.sleep(700);
            Assert.assertEquals("TAP mode 2-finger split works after A/B/C split", 2, activeTargets());
            Assert.assertEquals("squad resets to ALL (3)", 3, orders.selectedGroup());
            shot("verify-tap-live-split");
            event(t, MotionEvent.ACTION_POINTER_UP, new int[]{2, 5}, x1, y, x2, y);
            event(t, MotionEvent.ACTION_UP, new int[]{5}, x2, y);
            SystemClock.sleep(150);

            // 2) Switch TAP -> DRAW, start drawing a line, then add 2nd finger mid-draw -> immediate split!
            tap(30 * dp, orders.controlsTop() + 15 * dp);
            SystemClock.sleep(150);
            t = SystemClock.uptimeMillis();
            event(t, MotionEvent.ACTION_DOWN, new int[]{6}, x1, y);
            event(t, MotionEvent.ACTION_MOVE, new int[]{6}, x1 + 30 * dp, y - 20 * dp);
            event(t, MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{6, 8}, x1 + 30 * dp, y - 20 * dp, x2, y + 20 * dp);
            SystemClock.sleep(500);
            Assert.assertEquals("DRAW mode mid-draw 2-finger split", 2, activeTargets());
            shot("verify-draw-live-split");
            event(t, MotionEvent.ACTION_POINTER_UP, new int[]{6, 8}, x1 + 30 * dp, y - 20 * dp, x2, y + 20 * dp);
            event(t, MotionEvent.ACTION_UP, new int[]{8}, x2, y + 20 * dp);
            SystemClock.sleep(150);

            // 3) Open HELP dialog to verify updated Chinese copy renders cleanly with zero missing glyphs.
            tap(10 * dp + 8.5f * w, orders.controlsTop() + 15 * dp);
            SystemClock.sleep(350);
            shot("verify-help-dialog");
        }
    }

    @Test
    public void largeMapStickModeMultiFingerSplit() throws Exception {
        setMode(3);
        init(50, 1000);
        try (ActivityScenario<GameActivity> scene = ActivityScenario.launch(new Intent(c, GameActivity.class))) {
            bind(scene);
            Assert.assertTrue("large map active", surface.camera.large());
            long t = SystemClock.uptimeMillis();
            float x1 = area.width() * .30f, y1 = area.height() * .42f;
            float x2 = area.width() * .68f, y2 = area.height() * .42f;
            event(t, MotionEvent.ACTION_DOWN, new int[]{1}, x1, y1);
            event(t, MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                    new int[]{1, 2}, x1, y1, x2, y2);
            SystemClock.sleep(500);
            Assert.assertEquals("large map STICK mode 2-finger split", 2, activeTargets());
            Assert.assertTrue("camera tracks multi-touch on large map", surface.camera.touching());
            shot("verify-largemap-stick-split");
            event(t, MotionEvent.ACTION_POINTER_UP, new int[]{1, 2}, x1, y1, x2, y2);
            SystemClock.sleep(100);
            Assert.assertTrue("remaining finger stays tracked on large map", surface.camera.touching());
            event(t, MotionEvent.ACTION_UP, new int[]{2}, x2, y2);
            SystemClock.sleep(100);
            Assert.assertFalse("camera touch cleared after final lift", surface.camera.touching());
        }
    }
}
