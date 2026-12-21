// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.content.Context;
import android.graphics.*;

/** Shared active-item presentation. Only authority snapshots change inventory. */
final class ActiveSlots {
    static final int COUNT = 4, BLACK_HOLE = 2, EVAPORATE = 3;
    static final int SLOT_W = 34, SLOT_H = 38, SLOT_STEP = 37, MARGIN_BOTTOM = 5, MARGIN_RIGHT = 6;
    static final int WIDTH = COUNT * SLOT_STEP - (SLOT_STEP - SLOT_W) + MARGIN_RIGHT;
    private static final int STRIDE = 10, MARKER = 0x4c574131, EVAP_MARKER = 0x4c574556;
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
        float top = height - MARGIN_BOTTOM - SLOT_H;
        if (y < top || y > height - MARGIN_BOTTOM) return -1;
        float start = width - WIDTH;
        for (int k = 0; k < COUNT; k++) if (x >= start + k * SLOT_STEP && x < start + k * SLOT_STEP + SLOT_W) return k;
        return -1;
    }

    /** Empty (x0) slots pass touches straight through to the battlefield. */
    int hitUsable(float x, float y, float width, float height) {
        int k = hit(x, y, width, height);
        return (k >= 0 && count[k] > 0) ? k : -1;
    }

    boolean hasAnyStockOrStatus() {
        if (frozen > 0 || immune > 0) return true;
        for (int k = 0; k < COUNT; k++) if (count[k] > 0 || cooldown[k] > 0) return true;
        return false;
    }

    private void label(Canvas c, String s, float x, float y, float size, int color, Paint.Align align) {
        paint.setColor(color);
        paint.setTextSize(size);
        paint.setTextAlign(align);
        c.drawText(s, x, y, paint);
    }

    void draw(Canvas canvas, float width, float height) {
        draw(canvas, width, height, 1f);
    }

    void draw(Canvas canvas, float width, float height, float hudAlpha) {
        float x = width - WIDTH, y = height - MARGIN_BOTTOM - SLOT_H;
        for (int k = 0; k < COUNT; k++) {
            boolean hole = k == BLACK_HOLE;
            boolean evap = k == EVAPORATE;
            boolean has = count[k] > 0;
            boolean ready = has && cooldown[k] == 0 && (k == 1 || frozen == 0);
            float a = ready ? hudAlpha : hudAlpha * (has ? 0.90f : 0.78f);
            float xx = x + k * SLOT_STEP;
            paint.setStyle(Paint.Style.FILL);
            int fill = ready ? (hole ? 0x6c3e275c : evap ? 0x6c59222c : 0x681a4a3f) : has ? 0x460e1f27 : 0x1e0b171e;
            paint.setColor(BattleHudLayout.scaleAlpha(fill, a));
            canvas.drawRoundRect(xx, y, xx + SLOT_W, y + SLOT_H, 7f, 7f, paint);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(0.8f);
            int stroke = ready ? (hole ? 0xb4c68cff : evap ? 0xb4e86f68 : 0xb44ce0a8) : has ? 0x522e5a68 : 0x262e5a68;
            paint.setColor(BattleHudLayout.scaleAlpha(stroke, a));
            canvas.drawRoundRect(xx, y, xx + SLOT_W, y + SLOT_H, 7f, 7f, paint);
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(Color.WHITE);
            paint.setAlpha(Math.max(0, Math.min(255, Math.round((ready ? 225 : has ? 138 : 68) * a))));
            paint.setFilterBitmap(!hole);
            bounds.set(xx + 4f, y + 4f, xx + 22f, y + 22f);
            if (icons[k] != null) canvas.drawBitmap(icons[k], null, bounds, paint);
            paint.setAlpha(255);
            paint.setShadowLayer(0.9f, 0f, 0.5f, BattleHudLayout.scaleAlpha(ready ? 0x90000000 : 0x60000000, a));
            int countCol = ready ? 0xeef5f0da : has ? 0xbce6e1cc : 0x5ec4cfc8;
            label(canvas, "×" + count[k], xx + SLOT_W - 2.5f, y + 12f, 7.5f, BattleHudLayout.scaleAlpha(countCol, a), Paint.Align.RIGHT);
            String name = hole ? BattleText.t("黑洞", "Hole") : evap ? BattleText.t("蒸发", "Evap")
                    : k == 0 ? BattleText.t("冻结", "Freeze") : BattleText.t("净化", "Cleanse");
            int nameCol = ready ? 0xeeedf3e6 : has ? 0xb4dde5dc : 0x5ac4cfc8;
            label(canvas, name, xx + SLOT_W * 0.5f, y + 33f, 7.4f, BattleHudLayout.scaleAlpha(nameCol, a), Paint.Align.CENTER);
            paint.clearShadowLayer();
            if (cooldown[k] > 0) {
                paint.setColor(BattleHudLayout.scaleAlpha(0x820c1820, hudAlpha));
                canvas.drawRoundRect(xx + 3f, y + 11f, xx + SLOT_W - 3f, y + 25f, 4.5f, 4.5f, paint);
                label(canvas, (cooldown[k] + 999) / 1000 + "s", xx + SLOT_W * 0.5f, y + 21f, 8.2f, BattleHudLayout.scaleAlpha(0xffffdd9e, hudAlpha), Paint.Align.CENTER);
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
            paint.setTextSize(8.2f);
            float sw = Math.max(76f, paint.measureText(status) + 14f);
            float sy = GardenSession.expeditionSeats > 0 ? height - 90f : height - 62f;
            float sx = width - MARGIN_RIGHT - sw;
            paint.setColor(BattleHudLayout.scaleAlpha(0x520f2028, hudAlpha));
            canvas.drawRoundRect(sx, sy, sx + sw, sy + 16.5f, 5.5f, 5.5f, paint);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(0.75f);
            paint.setColor(BattleHudLayout.scaleAlpha(0x4c2e5a68, hudAlpha));
            canvas.drawRoundRect(sx, sy, sx + sw, sy + 16.5f, 5.5f, 5.5f, paint);
            paint.setStyle(Paint.Style.FILL);
            paint.setShadowLayer(0.9f, 0f, 0.5f, BattleHudLayout.scaleAlpha(0x80000000, hudAlpha));
            label(canvas, status, sx + sw * 0.5f, sy + 11.4f, 8.2f, BattleHudLayout.scaleAlpha(statusColor, hudAlpha * 0.9f), Paint.Align.CENTER);
            paint.clearShadowLayer();
        }
    }
}
