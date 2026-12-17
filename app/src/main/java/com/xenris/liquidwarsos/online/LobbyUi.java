// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.online;

import android.animation.ValueAnimator;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.*;
import android.text.TextUtils;
import android.view.*;
import android.view.animation.DecelerateInterpolator;
import android.widget.*;

/** Style A: Tactical Fluid Glass shared tokens (2.16.1). Fonts: Noto Sans SC, SIL OFL 1.1. */
public final class LobbyUi {
    public static final int BG = 0xff0b151a, PANEL = 0xd214262e, FIELD = 0xdc182e38, LINE = 0xff2e5a68,
        INK = 0xfff4f7f5, MUTED = 0xff9bb5ae, ACCENT = 0xff4ce0a8, ACCENT_DARK = 0xff34b887,
        ON_ACCENT = 0xff071c15, DANGER = 0xffe86f68;
    private final Context context;
    private final Typeface regular, semibold;

    public LobbyUi(Context c) {
        context = c;
        regular = Typeface.createFromAsset(c.getAssets(), "fonts/NotoSansSC-Lobby400.ttf");
        semibold = Typeface.createFromAsset(c.getAssets(), "fonts/NotoSansSC-Lobby600.ttf");
    }

    public int dp(float n) { return Math.round(n * context.getResources().getDisplayMetrics().density); }
    public LinearLayout column() { LinearLayout l = new LinearLayout(context); l.setOrientation(LinearLayout.VERTICAL); return l; }
    public LinearLayout row() { LinearLayout l = new LinearLayout(context); l.setGravity(Gravity.CENTER_VERTICAL); return l; }
    public TextView label(String value, int size, int color, boolean strong) {
        TextView t = new TextView(context); t.setText(value); t.setTextSize(size); t.setTextColor(color);
        t.setTypeface(strong ? semibold : regular); t.setIncludeFontPadding(false); t.setGravity(Gravity.CENTER_VERTICAL); return t;
    }
    public TextView heading(String value) { return label(value, 22, INK, true); }
    public GradientDrawable surface(int color, int radius, int border) {
        GradientDrawable d = new GradientDrawable(); d.setColor(color); d.setCornerRadius(dp(radius));
        if (border != 0) d.setStroke(Math.max(1, dp(1)), border); return d;
    }
    public LinearLayout panel() {
        LinearLayout p = column(); p.setPadding(dp(18), dp(14), dp(18), dp(14));
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0xd219303a, 0xe211222a});
        g.setCornerRadius(dp(16)); g.setStroke(Math.max(1, dp(1)), LINE);
        p.setBackground(g); return p;
    }
    public void gap(LinearLayout p, int h) { Space s = new Space(context); p.addView(s, new LinearLayout.LayoutParams(1, dp(h))); }
    public void add(LinearLayout p, View v, int top) { LinearLayout.LayoutParams a = new LinearLayout.LayoutParams(-1, -2); a.topMargin = dp(top); p.addView(v, a); }
    public Button button(String value, boolean primary, Runnable click) {
        Button b = new Button(context); b.setText(value); b.setTextSize(14); b.setTypeface(semibold); b.setAllCaps(false);
        b.setMinWidth(0); b.setMinimumWidth(0); b.setMinHeight(dp(42)); b.setMinimumHeight(dp(42));
        b.setPadding(dp(14), dp(8), dp(14), dp(8)); b.setStateListAnimator(null); b.setBackgroundTintList(null); b.setIncludeFontPadding(false);
        b.setTextColor(new ColorStateList(new int[][]{new int[]{-android.R.attr.state_enabled}, new int[]{}}, new int[]{MUTED, primary ? ON_ACCENT : INK}));
        Drawable enabledBg;
        if (primary) {
            GradientDrawable pg = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{0xff5cf0b8, ACCENT, ACCENT_DARK});
            pg.setCornerRadius(dp(12)); pg.setStroke(Math.max(1, dp(1)), 0x80b8ffe3);
            enabledBg = pg;
        } else {
            enabledBg = surface(FIELD, 12, LINE);
        }
        StateListDrawable state = new StateListDrawable();
        state.addState(new int[]{-android.R.attr.state_enabled}, surface(FIELD, 12, 0xff21414b));
        state.addState(new int[]{}, enabledBg);
        b.setBackground(new RippleDrawable(ColorStateList.valueOf(primary ? 0x38071c15 : 0x344ce0a8), state, surface(0xffffffff, 12, 0)));
        b.setOnClickListener(v -> click.run()); return b;
    }
    public EditText field(String hint, int inputType) {
        EditText e = new EditText(context); e.setTextSize(15); e.setTypeface(regular); e.setTextColor(INK);
        e.setHintTextColor(MUTED); e.setHint(hint); e.setSingleLine(true); e.setInputType(inputType);
        e.setPadding(dp(14), dp(9), dp(14), dp(9)); e.setMinHeight(dp(44)); e.setHeight(dp(44));
        e.setIncludeFontPadding(false); e.setSelectAllOnFocus(false); e.setBackgroundTintList(null);
        StateListDrawable state = new StateListDrawable();
        state.addState(new int[]{android.R.attr.state_focused}, surface(FIELD, 10, ACCENT));
        state.addState(new int[]{}, surface(FIELD, 10, LINE));
        e.setBackground(state);
        e.setImeOptions(android.view.inputmethod.EditorInfo.IME_FLAG_NO_EXTRACT_UI | android.view.inputmethod.EditorInfo.IME_ACTION_NEXT);
        return e;
    }
    public void ellipsis(TextView t) { t.setSingleLine(true); t.setEllipsize(TextUtils.TruncateAt.END); }
    public void enter(View v) {
        v.animate().cancel();
        if (ValueAnimator.areAnimatorsEnabled()) {
            v.setAlpha(.35f); v.animate().alpha(1).setDuration(180).setInterpolator(new DecelerateInterpolator()).start();
        } else v.setAlpha(1);
    }
    public Drawable backdrop() {
        return new Drawable() {
            private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.DITHER_FLAG);
            public void draw(Canvas c) {
                Rect b = getBounds();
                if (b.isEmpty()) return;
                p.setShader(new LinearGradient(0, 0, b.width(), b.height(), new int[]{0xff0a151a, 0xff0e2028, 0xff081217}, null, Shader.TileMode.CLAMP));
                c.drawRect(b, p);
                p.setShader(new RadialGradient(b.width() * .20f, b.height() * .62f, Math.max(b.width() * .55f, 1), new int[]{0x284ce0a8, 0x000b151a}, null, Shader.TileMode.CLAMP));
                c.drawRect(b, p);
                p.setShader(new RadialGradient(b.width() * .86f, b.height() * .22f, Math.max(b.width() * .48f, 1), new int[]{0x1c3b8fa6, 0x000b151a}, null, Shader.TileMode.CLAMP));
                c.drawRect(b, p);
                p.setShader(null);
            }
            public void setAlpha(int a) {}
            public void setColorFilter(ColorFilter f) {}
            public int getOpacity() { return PixelFormat.OPAQUE; }
        };
    }
}
