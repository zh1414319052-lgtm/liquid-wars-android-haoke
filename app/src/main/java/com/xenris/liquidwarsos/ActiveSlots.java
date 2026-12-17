// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.content.Context;
import android.graphics.*;

/** Shared active-item presentation. Only authority snapshots change inventory. */
final class ActiveSlots {
    static final int COUNT = 4, BLACK_HOLE = 2, EVAPORATE = 3, WIDTH = 238;
    private static final int STRIDE = 10, MARKER = 0x4c574131, EVAP_MARKER = 0x4c574556, SLOT_W = 52, SLOT_STEP = 57;
    private final Paint paint = new Paint(3);
    private final RectF bounds = new RectF();
    private final Bitmap[] icons;
    final int[] count = new int[COUNT], cooldown = new int[COUNT];
    int frozen, immune, holeStart, holeUntil, holeAbsorbed, lastHoleAbsorb;
    boolean holeExempt;

    ActiveSlots(Context context) {
        paint.setTypeface(Typeface.createFromAsset(context.getAssets(), "fonts/NotoSansSC-Intro.ttf"));
        icons = new Bitmap[]{BlackHoleVisual.load(context, "freeze"), BlackHoleVisual.load(context, "cleanse"),
                BlackHoleVisual.load(context, "black-hole"), BlackHoleVisual.load(context, "death")};
    }

    Bitmap blackHoleIcon() { return icons[BLACK_HOLE]; }

    void holeMarker(Canvas canvas, float x, float y, float radius) {
        Bitmap icon = blackHoleIcon();
        if (icon == null) return;
        paint.setColor(Color.WHITE);
        paint.setFilterBitmap(false);
        bounds.set(x - radius, y - radius, x + radius, y + radius);
        canvas.drawBitmap(icon, null, bounds, paint);
    }

    void classic(int[] data, int team) {
        if (data == null) return;
        for (int b = data.length - 3; b >= 209; b--) {
            if (data[b] != MARKER) continue;
            int teams = data[b + 2], at = b + 3 + team * STRIDE, footer = b + 3 + teams * STRIDE;
            if (teams < 2 || teams > 10 || team < 0 || team >= teams || footer + 8 >= data.length
                    || data[footer] != BlackHoleVisual.FACTS) continue;
            int time = data[b + 1];
            set(data[at], data[at + 1], data[at + 2] - time, data[at + 3] - time,
                    data[at + 4] - time, data[at + 5] - time);
            setHole(data[at + 8], data[footer + 1], data[footer + 2], time, data[at + 9] != 0);
            int evapBlock = footer + 9;
            if (evapBlock + teams * 2 < data.length && data[evapBlock] == EVAP_MARKER) {
                setEvaporate(data[evapBlock + 1 + team * 2], data[evapBlock + 2 + team * 2], time);
            } else {
                setEvaporate(data[footer + 7], data[footer + 8], time);
            }
            holeAbsorbed = data[footer + 5]; lastHoleAbsorb = data[footer + 6];
            return;
        }
    }

    void expedition(ExpeditionSnapshot snap, int team) {
        int a = snap.seat(team);
        set(snap.bag(team, 0), snap.bag(team, 1), snap.cooldown(team, 0), snap.cooldown(team, 1),
                snap.raw[a + 27] - snap.time, snap.raw[a + 30] - snap.time);
        setHole(snap.holeStock, snap.holeStart, snap.holeUntil, snap.time, snap.holeExempt);
        setEvaporate(snap.evapStock, snap.evapReady, snap.time);
        holeAbsorbed = snap.holeAbsorbed; lastHoleAbsorb = snap.lastHoleAbsorb;
    }

    private void set(int first, int second, int firstWait, int secondWait, int freezeTime, int immunityTime) {
        count[0] = first; count[1] = second;
        cooldown[0] = Math.max(0, firstWait); cooldown[1] = Math.max(0, secondWait);
        frozen = Math.max(0, freezeTime); immune = Math.max(0, immunityTime);
    }

    private void setHole(int stock, int start, int until, int time, boolean exempt) {
        count[BLACK_HOLE] = stock;
        holeStart = start; holeUntil = until; holeExempt = exempt;
        cooldown[BLACK_HOLE] = Math.max(0, until - time);
    }

    private void setEvaporate(int stock, int readyAt, int time) {
        count[EVAPORATE] = stock;
        cooldown[EVAPORATE] = Math.max(0, readyAt - time);
    }

    static int hit(float x, float y, float width, float height) {
        if (y < height - 68 || y > height - 8) return -1;
        float start = width - WIDTH;
        for (int k = 0; k < COUNT; k++) if (x >= start + k * SLOT_STEP && x < start + k * SLOT_STEP + SLOT_W) return k;
        return -1;
    }

    private void label(Canvas c, String s, float x, float y, float size, int color) {
        paint.setColor(color);
        paint.setTextSize(size);
        paint.setTextAlign(Paint.Align.CENTER);
        c.drawText(s, x, y, paint);
    }

    void draw(Canvas canvas, float width, float height) {
        float x = width - WIDTH, y = height - 68;
        for (int k = 0; k < COUNT; k++) {
            boolean hole = k == BLACK_HOLE;
            boolean evap = k == EVAPORATE;
            boolean ready = count[k] > 0 && cooldown[k] == 0 && (k == 1 || frozen == 0);
            float xx = x + k * SLOT_STEP;
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(ready ? (hole ? 0xcc3e275c : evap ? 0xcc59222c : 0xc41a4a3f) : 0xb80e1f27);
            canvas.drawRoundRect(xx, y, xx + SLOT_W, y + 60, 10, 10, paint);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(1.1f);
            paint.setColor(ready ? (hole ? 0xffc68cff : evap ? 0xffe86f68 : 0xff4ce0a8) : 0x8c2e5a68);
            canvas.drawRoundRect(xx, y, xx + SLOT_W, y + 60, 10, 10, paint);
            paint.setStyle(Paint.Style.FILL);
            paint.setAlpha(ready ? 255 : 140);
            paint.setFilterBitmap(!hole);
            bounds.set(xx + 4, y + 5, xx + 38, y + 39);
            if (icons[k] != null) canvas.drawBitmap(icons[k], null, bounds, paint);
            paint.setAlpha(255);
            label(canvas, "×" + count[k], xx + 40, y + 16, 11, 0xfff1ecd5);
            String name = hole ? BattleText.t("黑洞", "Hole") : evap ? BattleText.t("蒸发", "Evap")
                    : k == 0 ? BattleText.t("冻结", "Freeze") : BattleText.t("净化", "Cleanse");
            label(canvas, name, xx + SLOT_W * 0.5f, y + 53, 11, 0xffedf3e6);
            if (cooldown[k] > 0) {
                paint.setColor(0x960e1c22);
                canvas.drawRoundRect(xx + 6, y + 18, xx + SLOT_W - 6, y + 38, 6, 6, paint);
                label(canvas, (cooldown[k] + 999) / 1000 + "s", xx + SLOT_W * 0.5f, y + 33, 12, 0xffffdd9e);
            }
        }
        String status = null;
        int statusColor = 0xffe4f7ff;
        if (cooldown[BLACK_HOLE] > 0) {
            status = holeExempt ? BattleText.t("黑洞吸引已净化", "Black-hole pull cleansed")
                    : BattleText.t("黑洞吸引中 · 可净化", "Black-hole pull · Cleanse");
            statusColor = 0xffedd9ff;
        } else if (frozen > 0) {
            status = BattleText.t("被冻结 ", "Frozen ") + (frozen + 999) / 1000
                    + BattleText.t("s · 可净化", "s · Cleanse");
            statusColor = 0xffccf2ff;
        } else if (immune > 0) {
            status = BattleText.t("免冻 ", "Immune ") + (immune + 999) / 1000 + "s";
            statusColor = 0xffb8f2dc;
        }
        if (status != null) {
            paint.setTextSize(10.5f);
            float sw = Math.max(94f, paint.measureText(status) + 18f);
            float sy = GardenSession.expeditionSeats > 0 ? height - 134 : height - 92;
            float sx = width - 16 - sw;
            paint.setColor(0xdc14262c);
            canvas.drawRoundRect(sx, sy, sx + sw, sy + 21, 7, 7, paint);
            label(canvas, status, sx + sw * 0.5f, sy + 14.5f, 10.5f, statusColor);
        }
    }
}
