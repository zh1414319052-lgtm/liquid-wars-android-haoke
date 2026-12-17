// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.ui;

import android.animation.ValueAnimator;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.graphics.drawable.RippleDrawable;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.animation.DecelerateInterpolator;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Style A: Tactical Fluid Glass tokens (2.16.1). Fonts: Noto Sans SC, SIL OFL 1.1. */
public final class MenuSkin {
    public static final int BG = 0xff0b151a, BG_DEEP = 0xff071116, BG_MID = 0xff11252e,
        PANEL = 0xc814262e, PANEL_TOP = 0xd41a333e, PANEL_BOT = 0xe211222a,
        FIELD = 0xdc182e38, LINE = 0xff2e5a68, LINE_HI = 0x99538f9f, LINE_SUBTLE = 0xff21414b,
        INK = 0xfff4f7f5, MUTED = 0xff9bb5ae, ACCENT = 0xff4ce0a8, ACCENT_DARK = 0xff34b887,
        ON_ACCENT = 0xff071c15, AMBER = 0xfff5c45e, DANGER = 0xffe86f68;
    public final Context context;
    public final float scale;
    public final Typeface regular, semibold;

    public MenuSkin(Context c) {
        context = c;
        android.content.res.Configuration cfg = c.getResources().getConfiguration();
        float shortSide = Math.min(cfg.screenWidthDp, cfg.screenHeightDp);
        scale = Math.max(.82f, Math.min(1.28f, shortSide / 380f));
        regular = Typeface.createFromAsset(c.getAssets(), "fonts/NotoSansSC-Lobby400.ttf");
        semibold = Typeface.createFromAsset(c.getAssets(), "fonts/NotoSansSC-Lobby600.ttf");
    }

    public int dp(float n) { return Math.round(n * context.getResources().getDisplayMetrics().density); }
    public int u(float n) { return dp(n * scale); }
    public LinearLayout column() { LinearLayout l = new LinearLayout(context); l.setOrientation(LinearLayout.VERTICAL); return l; }
    public LinearLayout row() { LinearLayout l = new LinearLayout(context); l.setGravity(Gravity.CENTER_VERTICAL); return l; }

    public TextView text(String value, float sizeSp, int color, boolean bold) {
        TextView v = new TextView(context);
        v.setText(value);
        v.setTextSize(Math.max(11f, sizeSp * Math.min(1.12f, Math.max(0.92f, scale))));
        v.setTypeface(bold ? semibold : regular);
        v.setTextColor(color);
        v.setIncludeFontPadding(false);
        v.setGravity(Gravity.CENTER_VERTICAL);
        return v;
    }

    public GradientDrawable surface(int color, float radiusDp, int stroke) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(radiusDp));
        if (stroke != 0) d.setStroke(Math.max(1, dp(1)), stroke);
        return d;
    }

    public Drawable glassCard(float radiusDp, int strokeColor) {
        GradientDrawable base = new GradientDrawable(
            GradientDrawable.Orientation.TOP_BOTTOM, new int[]{PANEL_TOP, PANEL_BOT});
        base.setCornerRadius(dp(radiusDp));
        base.setStroke(Math.max(1, dp(1)), strokeColor == 0 ? LINE : strokeColor);
        GradientDrawable sheen = new GradientDrawable(
            GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0x1cffffff, 0x00ffffff});
        sheen.setCornerRadius(dp(radiusDp));
        return new LayerDrawable(new Drawable[]{base, sheen});
    }

    public Drawable primaryFill(float radiusDp) {
        GradientDrawable base = new GradientDrawable(
            GradientDrawable.Orientation.TL_BR, new int[]{0xff5cf0b8, ACCENT, ACCENT_DARK});
        base.setCornerRadius(dp(radiusDp));
        base.setStroke(Math.max(1, dp(1)), 0x88b8ffe3);
        return new RippleDrawable(ColorStateList.valueOf(0x3a071c15), base, surface(0xffffffff, radiusDp, 0));
    }

    public Drawable pillGlass() {
        GradientDrawable base = new GradientDrawable(
            GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0xd01b3440, 0xdc142832});
        base.setCornerRadius(dp(999));
        base.setStroke(Math.max(1, dp(1)), LINE);
        return new RippleDrawable(ColorStateList.valueOf(0x364ce0a8), base, surface(0xffffffff, 999, 0));
    }

    public RippleDrawable pressable(boolean primary) {
        Drawable content = primary ? primaryFill(12) : glassCard(14, LINE);
        return new RippleDrawable(
            ColorStateList.valueOf(primary ? 0x3a071c15 : 0x304ce0a8),
            content,
            surface(0xffffffff, primary ? 12 : 14, 0));
    }

    public Button button(String text, Runnable action) {
        Button v = new Button(context);
        v.setText(text);
        v.setTextSize(13f);
        v.setTypeface(semibold);
        v.setAllCaps(false);
        v.setTextColor(INK);
        v.setIncludeFontPadding(false);
        v.setMinWidth(0);
        v.setMinimumWidth(dp(40));
        v.setMinHeight(dp(36));
        v.setMinimumHeight(dp(36));
        v.setPadding(dp(14), dp(6), dp(14), dp(6));
        v.setStateListAnimator(null);
        v.setBackgroundTintList(null);
        v.setBackground(pillGlass());
        v.setOnClickListener(view -> action.run());
        attachPressScale(v);
        return v;
    }

    public void attachPressScale(View v) {
        v.setOnTouchListener((view, ev) -> {
            if (!ValueAnimator.areAnimatorsEnabled()) return false;
            int a = ev.getActionMasked();
            if (a == MotionEvent.ACTION_DOWN) {
                view.animate().cancel();
                view.animate().scaleX(0.972f).scaleY(0.972f).setDuration(85)
                    .setInterpolator(new DecelerateInterpolator()).start();
            } else if (a == MotionEvent.ACTION_UP || a == MotionEvent.ACTION_CANCEL) {
                view.animate().cancel();
                view.animate().scaleX(1f).scaleY(1f).setDuration(130)
                    .setInterpolator(new DecelerateInterpolator()).start();
            }
            return false;
        });
    }

    public void add(LinearLayout p, View v, int topDp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(topDp);
        p.addView(v, lp);
    }
}
