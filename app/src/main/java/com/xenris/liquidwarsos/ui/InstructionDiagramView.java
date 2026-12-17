// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.ui;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.DashPathEffect;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.util.AttributeSet;
import android.view.View;

/** Lightweight vector schematic for InstructionsActivity (replaces removed ArenaArtView). */
public final class InstructionDiagramView extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();
    private final RectF rect = new RectF();
    private int kind;

    public InstructionDiagramView(Context context) {
        this(context, null);
    }

    public InstructionDiagramView(Context context, AttributeSet attrs) {
        super(context, attrs);
        Object tag = getTag();
        if (tag != null) {
            try {
                kind = Integer.parseInt(String.valueOf(tag));
            } catch (NumberFormatException ignored) {
                kind = 0;
            }
        }
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        float w = getWidth(), h = getHeight();
        if (w <= 8f || h <= 8f) return;
        float u = Math.min(w / 140f, h / 68f);

        // Soft deep-sea glass arena backdrop (Style A)
        paint.setStyle(Paint.Style.FILL);
        paint.setPathEffect(null);
        paint.setColor(0xdc0a171d);
        rect.set(1.5f, 1.5f, w - 1.5f, h - 1.5f);
        c.drawRoundRect(rect, 8f * u, 8f * u, paint);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(1.1f * u);
        paint.setColor(0x882e5a68);
        c.drawRoundRect(rect, 8f * u, 8f * u, paint);

        if (kind == 0) {
            drawSplitAndFlags(c, w, h, u);
        } else if (kind == 1) {
            drawFlankAndHeal(c, w, h, u);
        } else {
            drawConquestAndStorm(c, w, h, u);
        }
    }

    private void drawSplitAndFlags(Canvas c, float w, float h, float u) {
        // Central obstacle pillar
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(0xff2a3e46);
        rect.set(w * 0.44f, h * 0.28f, w * 0.56f, h * 0.72f);
        c.drawRoundRect(rect, 5f * u, 5f * u, paint);

        // Two split dashed flow routes
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(2.0f * u);
        paint.setColor(0xbb8be0be);
        paint.setPathEffect(new DashPathEffect(new float[]{4f * u, 3f * u}, 0f));
        path.reset();
        path.moveTo(w * 0.18f, h * 0.50f);
        path.quadTo(w * 0.42f, h * 0.12f, w * 0.78f, h * 0.28f);
        c.drawPath(path, paint);
        path.reset();
        path.moveTo(w * 0.18f, h * 0.50f);
        path.quadTo(w * 0.42f, h * 0.88f, w * 0.78f, h * 0.72f);
        c.drawPath(path, paint);
        paint.setPathEffect(null);

        // Jade cluster origin with soft glow
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(0x304ce0a8);
        c.drawCircle(w * 0.16f, h * 0.50f, 14f * u, paint);
        paint.setColor(0xff4ce0a8);
        for (int i = -2; i <= 2; i++) {
            c.drawCircle(w * 0.16f + (Math.abs(i) % 2) * 3.5f * u, h * 0.50f + i * 4.2f * u, 3.0f * u, paint);
        }

        // Two persistent amber flag markers
        drawFlag(c, w * 0.80f, h * 0.28f, u, 0xfff5c45e);
        drawFlag(c, w * 0.80f, h * 0.72f, u, 0xfff5c45e);
    }

    private void drawFlag(Canvas c, float x, float y, float u, int color) {
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(1.8f * u);
        paint.setColor(0xfff4f7f2);
        c.drawLine(x, y + 6f * u, x, y - 9f * u, paint);
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(color);
        path.reset();
        path.moveTo(x, y - 9f * u);
        path.lineTo(x + 11f * u, y - 5f * u);
        path.lineTo(x, y - 1f * u);
        path.close();
        c.drawPath(path, paint);
        c.drawCircle(x, y + 6f * u, 2.2f * u, paint);
    }

    private void drawFlankAndHeal(Canvas c, float w, float h, float u) {
        float cx = w * 0.62f, cy = h * 0.50f;
        // Surrounded coral cluster
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(0xffe86e66);
        for (int i = 0; i < 6; i++) {
            double a = i * Math.PI / 3.0;
            c.drawCircle(cx + (float) Math.cos(a) * 6.5f * u, cy + (float) Math.sin(a) * 6.5f * u, 3.0f * u, paint);
        }
        c.drawCircle(cx, cy, 3.2f * u, paint);

        // Concave jade arc enveloping from 3 directions
        paint.setColor(0x284ce0a8);
        c.drawCircle(cx - 12f * u, cy, 20f * u, paint);
        paint.setColor(0xff4ce0a8);
        for (int i = -4; i <= 4; i++) {
            double a = Math.PI + i * 0.30;
            float px = cx + (float) Math.cos(a) * 20f * u;
            float py = cy + (float) Math.sin(a) * 18f * u;
            c.drawCircle(px, py, 3.3f * u, paint);
        }

        // Inward pressure lines (3-side flank)
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(1.6f * u);
        paint.setColor(0xffffe27a);
        for (int i = -1; i <= 1; i++) {
            double a = Math.PI + i * 0.85;
            c.drawLine(
                    cx + (float) Math.cos(a) * 25f * u, cy + (float) Math.sin(a) * 22f * u,
                    cx + (float) Math.cos(a) * 13f * u, cy + (float) Math.sin(a) * 11f * u, paint);
        }

        // Rear healing plus sign (allies heal front-line teammates)
        float hx = w * 0.22f, hy = h * 0.50f;
        paint.setColor(0xff8df0b8);
        paint.setStrokeWidth(2.2f * u);
        c.drawLine(hx - 4.5f * u, hy, hx + 4.5f * u, hy, paint);
        c.drawLine(hx, hy - 4.5f * u, hx, hy + 4.5f * u, paint);
    }

    private void drawConquestAndStorm(Canvas c, float w, float h, float u) {
        // Storm outer shrinking ring
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(1.8f * u);
        paint.setColor(0xdce86f68);
        paint.setPathEffect(new DashPathEffect(new float[]{5f * u, 3f * u}, 0f));
        c.drawCircle(w * 0.50f, h * 0.50f, Math.min(w, h) * 0.42f, paint);
        paint.setPathEffect(null);

        // Conquest capture node
        float cx = w * 0.38f, cy = h * 0.52f;
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(0x285ed89a);
        c.drawCircle(cx, cy, 13f * u, paint);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(2.2f * u);
        paint.setColor(0xff5ed89a);
        c.drawCircle(cx, cy, 13f * u, paint);
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(0xffffe27a);
        c.drawCircle(cx, cy, 3.6f * u, paint);

        // Fog haze & glowing item medallion on right
        float ix = w * 0.68f, iy = h * 0.46f;
        paint.setColor(0x3866cfff);
        c.drawCircle(ix, iy, 11f * u, paint);
        paint.setColor(0xff132a36);
        c.drawCircle(ix, iy, 7.5f * u, paint);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(1.8f * u);
        paint.setColor(0xff66d8ff);
        c.drawCircle(ix, iy, 7.5f * u, paint);
    }
}
