// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.content.Context;
import android.content.SharedPreferences;

/**
 * Shared persisted visual & small-screen ergonomics preferences for 2D/3D battles.
 * Defaults preserve existing behavior on upgrade; stored under "battle-controls".
 */
public final class BattleVisualPrefs {
    public static final String PREFS = "battle-controls";
    private static final String KEY_ZOOM = "classic-zoom-idx";
    private static final String KEY_PARTICLE = "particle-scale-idx";
    private static final String KEY_TOUCH_OFFSET = "touch-offset-idx";
    private static final String KEY_HUD_FADE = "hud-auto-fade";

    public static final float[] ZOOM_LEVELS = {1.0f, 1.35f, 1.75f};
    public static final float[] PARTICLE_SCALES = {1.0f, 1.28f, 1.55f};
    public static final float[] TOUCH_OFFSET_DP = {0f, 18f, 32f};

    public int zoomIndex = 0;
    public int particleIndex = 0;
    public int touchOffsetIndex = 1; // Mild 18dp upward offset by default for mobile visibility
    public boolean hudAutoFade = true;

    public void load(SharedPreferences prefs) {
        zoomIndex = clampIndex(prefs.getInt(KEY_ZOOM, 0), ZOOM_LEVELS.length);
        particleIndex = clampIndex(prefs.getInt(KEY_PARTICLE, 0), PARTICLE_SCALES.length);
        touchOffsetIndex = clampIndex(prefs.getInt(KEY_TOUCH_OFFSET, 1), TOUCH_OFFSET_DP.length);
        hudAutoFade = prefs.getBoolean(KEY_HUD_FADE, true);
    }

    public void save(SharedPreferences prefs) {
        prefs.edit()
                .putInt(KEY_ZOOM, zoomIndex)
                .putInt(KEY_PARTICLE, particleIndex)
                .putInt(KEY_TOUCH_OFFSET, touchOffsetIndex)
                .putBoolean(KEY_HUD_FADE, hudAutoFade)
                .apply();
    }

    public void defaults() {
        zoomIndex = 0;
        particleIndex = 0;
        touchOffsetIndex = 1;
        hudAutoFade = true;
    }

    public float zoom() { return ZOOM_LEVELS[zoomIndex]; }
    public float particleScale() { return PARTICLE_SCALES[particleIndex]; }
    public float touchOffsetDp() { return TOUCH_OFFSET_DP[touchOffsetIndex]; }

    public void cycleZoom() { zoomIndex = (zoomIndex + 1) % ZOOM_LEVELS.length; }
    public void cycleParticle() { particleIndex = (particleIndex + 1) % PARTICLE_SCALES.length; }
    public void cycleTouchOffset() { touchOffsetIndex = (touchOffsetIndex + 1) % TOUCH_OFFSET_DP.length; }
    public void toggleHudFade() { hudAutoFade = !hudAutoFade; }

    public String zoomLabel() {
        if (zoomIndex == 1) return "1.35x";
        if (zoomIndex == 2) return "1.75x";
        return "1.0x";
    }

    public String particleLabel() {
        if (particleIndex == 1) return BattleText.t("大颗", "Large");
        if (particleIndex == 2) return BattleText.t("超大", "XL");
        return BattleText.t("标准", "Normal");
    }

    public String touchOffsetLabel() {
        if (touchOffsetIndex == 1) return BattleText.t("轻偏", "Mild");
        if (touchOffsetIndex == 2) return BattleText.t("强偏", "High");
        return BattleText.t("关闭", "Off");
    }

    public void applyLive(Context context, WorldCamera camera) {
        float dp = context.getResources().getDisplayMetrics().density;
        TouchTargets.verticalOffsetPx = touchOffsetDp() * dp;
        if (camera != null) {
            camera.setClassicZoom(zoom());
        }
        try {
            NativeInterface.setParticleScale(particleScale());
        } catch (UnsatisfiedLinkError ignored) {
            // Robolectric / pure-JVM unit tests without JNI library.
        }
    }

    public static void applySaved(Context context, WorldCamera camera) {
        BattleVisualPrefs p = new BattleVisualPrefs();
        p.load(context.getSharedPreferences(PREFS, 0));
        p.applyLive(context, camera);
    }

    public static boolean isHudAutoFade(Context context) {
        return context.getSharedPreferences(PREFS, 0).getBoolean(KEY_HUD_FADE, true);
    }

    private static int clampIndex(int idx, int len) {
        return idx < 0 ? 0 : Math.min(len - 1, idx);
    }
}
