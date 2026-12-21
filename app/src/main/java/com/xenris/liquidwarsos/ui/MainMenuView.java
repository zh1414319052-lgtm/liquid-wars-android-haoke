// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.ui;

import android.animation.ObjectAnimator;
import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.animation.AccelerateDecelerateInterpolator;
import android.view.animation.DecelerateInterpolator;
import android.widget.*;
import androidx.core.graphics.PathParser;
import com.xenris.liquidwarsos.BattleText;
import com.xenris.liquidwarsos.BuildConfig;
import com.xenris.liquidwarsos.R;
import com.xenris.liquidwarsos.TacticalModes;
import com.xenris.liquidwarsos.activities.MainMenuActivity;

/** Style A: Tactical Fluid Glass main menu (2.16.1). Mapped to home_style_a reference. */
public final class MainMenuView extends LinearLayout {
    private final MenuSkin s;
    private final MainMenuActivity host;
    private ObjectAnimator heroPulse;

    public MainMenuView(MainMenuActivity activity) {
        super(activity);
        host = activity;
        s = new MenuSkin(activity);
        setId(R.id.ui_root);
        setOrientation(VERTICAL);
        setBackgroundResource(R.drawable.ui_backdrop);
        setPadding(s.dp(20), s.dp(10), s.dp(20), s.dp(10));

        // 1. Compact top bar (droplet brand + version pill | 3 utility pills)
        LinearLayout topBar = s.row();
        DropletMark mark = new DropletMark(activity);
        topBar.addView(mark, new LayoutParams(s.dp(18), s.dp(22)));
        TextView word = s.text("LIQUID WARS", 14.5f, MenuSkin.INK, true);
        word.setLetterSpacing(0.08f);
        LayoutParams wlp = new LayoutParams(-2, -2);
        wlp.leftMargin = s.dp(8);
        topBar.addView(word, wlp);

        TextView ver = s.text(activity.getString(R.string.menu_local_version, BuildConfig.VERSION_NAME), 11f, MenuSkin.MUTED, false);
        ver.setBackground(s.surface(0xb0172b34, 999, MenuSkin.LINE_SUBTLE));
        ver.setPadding(s.dp(9), s.dp(3.5f), s.dp(9), s.dp(3.5f));
        LayoutParams vlp = new LayoutParams(-2, -2);
        vlp.leftMargin = s.dp(10);
        topBar.addView(ver, vlp);

        topBar.addView(new Space(activity), new LayoutParams(0, 1, 1));

        Button notes = s.button(activity.getString(R.string.notes_entry), () -> host.showReleaseNotes(null));
        notes.setId(R.id.menu_notes);
        Button help = s.button(activity.getString(R.string.how_to_play), () -> host.instructions(null));
        help.setId(R.id.menu_help);
        Button support = s.button(activity.getString(R.string.support_game), () -> host.supportGame(null));
        support.setId(R.id.support_game);
        for (Button b : new Button[]{notes, help, support}) {
            b.setTextSize(12.2f);
            b.setMinHeight(s.dp(32));
            b.setMinimumHeight(s.dp(32));
            b.setPadding(s.dp(13), s.dp(4), s.dp(13), s.dp(4));
            LayoutParams blp = new LayoutParams(-2, -2);
            blp.leftMargin = s.dp(8);
            topBar.addView(b, blp);
        }
        addView(topBar, new LayoutParams(-1, -2));

        // Hairline divider
        View divider = new View(activity);
        divider.setBackgroundColor(MenuSkin.LINE_SUBTLE);
        LayoutParams dlp = new LayoutParams(-1, Math.max(1, s.dp(1)));
        dlp.topMargin = s.dp(8);
        dlp.bottomMargin = s.dp(11);
        addView(divider, dlp);

        // 2. Main stage (37% Hero card : 63% Right mode matrix + Local Link bar)
        LinearLayout stage = s.row();
        stage.setGravity(Gravity.FILL);
        addView(stage, new LayoutParams(-1, 0, 1));

        FrameLayout hero = buildHeroCard(activity);
        LayoutParams hlp = new LayoutParams(0, -1, 37f);
        stage.addView(hero, hlp);

        Space colGap = new Space(activity);
        stage.addView(colGap, new LayoutParams(s.dp(14), 1));

        LinearLayout right = s.column();
        right.setClipChildren(false);
        right.setClipToPadding(false);

        // Row 1: 2 wide mode cards (Conquest with amber flag + Large Map)
        LinearLayout row1 = s.row();
        addModeCard(row1, R.id.menu_conquest, R.string.menu_conquest_title, R.string.menu_conquest_desc,
            4, MenuSkin.AMBER, null, true, v -> host.conquestMenu(v));
        addModeCard(row1, R.id.menu_large, R.string.large_map_mode,
            0, 2, MenuSkin.MUTED, null, true, v -> host.largeMapMenu(v),
            BattleText.t("四倍广阔战场", "4x wide battlefield"));
        right.addView(row1, new LayoutParams(-1, 0, 1.08f));

        // Row 2: 3 compact mode cards (3D Mode + Spectate + Sandbox)
        LinearLayout row2 = s.row();
        addModeCard(row2, R.id.garden_trial, R.string.menu_garden_title, 0,
            1, MenuSkin.MUTED, BattleText.t("优化中", "BETA"), false, v -> host.garden3DMenu(v),
            BattleText.t("经典 3D 地图", "Original 3D map"));
        addModeCard(row2, R.id.menu_spectate, 0, R.string.menu_spectate_desc,
            3, MenuSkin.MUTED, null, false, v -> host.spectatorMenu(v),
            null, BattleText.t("观战 AI", "Spectate AI"));
        addModeCard(row2, R.id.menu_sandbox, R.string.menu_sandbox_title, 0,
            5, MenuSkin.MUTED, null, false, v -> TacticalModes.launchSandbox(host, 0),
            BattleText.t("自由试用道具", "Try all items"));
        LayoutParams r2lp = new LayoutParams(-1, 0, 1.0f);
        r2lp.topMargin = s.dp(10);
        right.addView(row2, r2lp);

        // Row 3: Local Link glass bar (Wi-Fi + Bluetooth)
        LinearLayout localBar = s.row();
        localBar.setBackground(s.glassCard(12, MenuSkin.LINE));
        localBar.setPadding(s.dp(16), s.dp(6), s.dp(10), s.dp(6));
        TextView localLbl = s.text(BattleText.t("本地联机", "Local link"), 14f, MenuSkin.INK, true);
        localBar.addView(localLbl, new LayoutParams(0, -2, 1f));

        LinearLayout wifi = buildLinkChip(R.id.menu_wifi, R.drawable.ui_wifi,
            activity.getString(R.string.ui_wifi), () -> host.multiplayerMenu(null));
        LinearLayout bt = buildLinkChip(R.id.menu_bluetooth, R.drawable.ui_bluetooth,
            activity.getString(R.string.bt_multiplayer), () -> host.bluetoothMenu(null));
        LayoutParams lclp1 = new LayoutParams(-2, s.dp(34));
        LayoutParams lclp2 = new LayoutParams(-2, s.dp(34));
        lclp2.leftMargin = s.dp(8);
        localBar.addView(wifi, lclp1);
        localBar.addView(bt, lclp2);

        LayoutParams r3lp = new LayoutParams(-1, s.dp(46));
        r3lp.topMargin = s.dp(10);
        right.addView(localBar, r3lp);

        ScrollView rightScroll = new ScrollView(activity);
        rightScroll.setFillViewport(true);
        rightScroll.setClipToPadding(false);
        rightScroll.setScrollbarFadingEnabled(false);
        rightScroll.addView(right, new ScrollView.LayoutParams(-1, -2));
        stage.addView(rightScroll, new LayoutParams(0, -1, 63f));

        // Subtle staggered entrance motion (respects system reduced-motion)
        staggerEnter(hero, 0);
        staggerEnter(row1, 55);
        staggerEnter(row2, 105);
        staggerEnter(localBar, 150);
    }

    private FrameLayout buildHeroCard(MainMenuActivity activity) {
        FrameLayout card = new FrameLayout(activity);
        card.setClipToOutline(true);
        card.setOutlineProvider(new ViewOutlineProvider() {
            @Override public void getOutline(View view, Outline outline) {
                outline.setRoundRect(0, 0, view.getWidth(), view.getHeight(), s.dp(16));
            }
        });
        card.setBackgroundColor(MenuSkin.BG_DEEP);

        ImageView bg = new ImageView(activity);
        bg.setImageResource(R.drawable.fjord_hero);
        bg.setScaleType(ImageView.ScaleType.CENTER_CROP);
        bg.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        card.addView(bg, new FrameLayout.LayoutParams(-1, -1));

        // Subtle top/bottom vignette scrim for crisp typography contrast
        View scrim = new View(activity);
        scrim.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
            new int[]{0xbe071d2f,0x39071d2f,0x00021723,0xc0061d28}));
        card.addView(scrim, new FrameLayout.LayoutParams(-1, -1));

        if (ValueAnimator.areAnimatorsEnabled()) {
            heroPulse = ObjectAnimator.ofFloat(bg, View.ALPHA, 0.90f, 1.0f);
            heroPulse.setDuration(4200);
            heroPulse.setRepeatMode(ValueAnimator.REVERSE);
            heroPulse.setRepeatCount(ValueAnimator.INFINITE);
            heroPulse.setInterpolator(new AccelerateDecelerateInterpolator());
            heroPulse.start();
        }

        LinearLayout content = s.column();
        content.setGravity(Gravity.CENTER_HORIZONTAL);
        content.setPadding(s.dp(16), s.dp(14), s.dp(16), s.dp(10));

        TextView title = s.text(BattleText.t("全境战役", "Atlas"), 29f, MenuSkin.INK, true);
        title.setGravity(Gravity.CENTER);
        title.setSingleLine();
        title.setAutoSizeTextTypeUniformWithConfiguration(s.dp(18),s.dp(30),1,android.util.TypedValue.COMPLEX_UNIT_PX);
        title.setLetterSpacing(0.04f);
        title.setAccessibilityHeading(true);
        content.addView(title, new LayoutParams(-1,s.dp(43)));

        TextView edition = s.text(BattleText.t("3D  ·  50 张战场", "3D  /  50 Maps"), 14.5f, MenuSkin.INK, true);
        edition.setGravity(Gravity.CENTER);
        edition.setLetterSpacing(0.10f);
        LayoutParams elp = new LayoutParams(-2, -2);
        elp.topMargin = s.dp(1);
        content.addView(edition, elp);

        content.addView(new Space(activity), new LayoutParams(1, 0, 1));

        Button ice = s.button(BattleText.t("进入全境战役", "Enter Atlas"), () -> host.fjord(null));
        ice.setId(R.id.menu_fjord);
        ice.setTextSize(16f);
        ice.setMinHeight(0);
        ice.setMinimumHeight(0);
        ice.setPadding(0,0,0,0);
        ice.setTextColor(0xff042331);
        ice.setBackground(s.primaryFill(12));
        LayoutParams ia = new LayoutParams(-1,s.dp(48));
        ia.leftMargin=ia.rightMargin=s.dp(7);
        ia.bottomMargin=s.dp(7);
        content.addView(ice,ia);
        LinearLayout shortcuts=s.row();
        Button featured=s.button(BattleText.t("经典 2D","Classic 2D"),
            ()->host.startActivity(com.xenris.liquidwarsos.ClassicPair.setup(host)));
        Button all=s.button(BattleText.t("全部旧图","All 2D"),()->host.singlePlayerMenu(null));
        all.setId(R.id.menu_single);
        featured.setId(R.id.menu_classics);
        for(Button b:new Button[]{featured,all}){
            b.setSingleLine();
            b.setPadding(s.dp(4),0,s.dp(4),0);
            b.setAutoSizeTextTypeUniformWithConfiguration(9,14,1,android.util.TypedValue.COMPLEX_UNIT_SP);
            LayoutParams half=new LayoutParams(0,-1,1);
            if(b==featured)half.rightMargin=s.dp(6);
            shortcuts.addView(b,half);
        }
        featured.setTextColor(0xffffdda0);
        featured.setBackground(s.surface(0xe43b3224,11,0xf0ce9d4c));
        all.setBackground(s.surface(0xc40a2431,11,0x997cb5bf));
        all.setContentDescription(BattleText.t("全部 59 张旧版地图","All 59 classic maps"));
        LayoutParams ctaLp=new LayoutParams(-1,s.dp(42));
        ctaLp.leftMargin=ctaLp.rightMargin=s.dp(7);
        content.addView(shortcuts,ctaLp);

        card.addView(content, new FrameLayout.LayoutParams(-1, -1));

        // Crisp 1dp hairline border overlay
        View border = new View(activity);
        border.setBackground(s.surface(0x00000000, 16, MenuSkin.LINE));
        border.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        card.addView(border, new FrameLayout.LayoutParams(-1, -1));
        return card;
    }

    private void addModeCard(LinearLayout row, int id, int titleRes, int descRes, int iconKind,
                             int iconColor, String badge, boolean wide, OnClickListener action) {
        addModeCard(row, id, titleRes, descRes, iconKind, iconColor, badge, wide, action, null, null);
    }

    private void addModeCard(LinearLayout row, int id, int titleRes, int descRes, int iconKind,
                             int iconColor, String badge, boolean wide, OnClickListener action,
                             String descOverride) {
        addModeCard(row, id, titleRes, descRes, iconKind, iconColor, badge, wide, action, descOverride, null);
    }

    private void addModeCard(LinearLayout row, int id, int titleRes, int descRes, int iconKind,
                             int iconColor, String badge, boolean wide, OnClickListener action,
                             String descOverride, String titleOverride) {
        String titleStr = titleOverride != null ? titleOverride : host.getString(titleRes);
        String descStr = descOverride != null ? descOverride : host.getString(descRes);

        FrameLayout wrap = new FrameLayout(host);
        wrap.setId(id);
        wrap.setBackground(s.pressable(false));
        wrap.setClickable(true);
        wrap.setFocusable(true);
        wrap.setMinimumHeight(s.dp(wide ? 78 : 74));
        wrap.setOnClickListener(action);
        wrap.setContentDescription(titleStr + "，" + descStr);
        markAsButton(wrap);
        s.attachPressScale(wrap);

        LinearLayout inner = s.column();
        inner.setGravity(Gravity.CENTER);
        inner.setPadding(s.dp(10), s.dp(wide ? 10 : 8), s.dp(10), s.dp(wide ? 10 : 8));
        inner.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);

        Icon ic = new Icon(host, iconKind, iconColor, false);
        int icSz = s.dp(wide ? 28 : 24);
        inner.addView(ic, new LayoutParams(icSz, icSz));

        TextView tvTitle = s.text(titleStr, wide ? 16.5f : 15f, MenuSkin.INK, true);
        tvTitle.setGravity(Gravity.CENTER);
        LayoutParams tlp = new LayoutParams(-2, -2);
        tlp.topMargin = s.dp(wide ? 7 : 6);
        inner.addView(tvTitle, tlp);

        TextView tvDesc = s.text(descStr, 11f, MenuSkin.MUTED, false);
        tvDesc.setGravity(Gravity.CENTER);
        tvDesc.setMaxLines(1);
        LayoutParams dlp = new LayoutParams(-2, -2);
        dlp.topMargin = s.dp(2.5f);
        inner.addView(tvDesc, dlp);

        wrap.addView(inner, new FrameLayout.LayoutParams(-1, -1));

        if (badge != null) {
            TextView bv = s.text(badge, 9.5f, 0xffc7dcd5, true);
            bv.setBackground(s.surface(0xd026444f, 6, 0xff3b6675));
            bv.setPadding(s.dp(6), s.dp(2), s.dp(6), s.dp(2));
            bv.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
            FrameLayout.LayoutParams blp = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.END);
            blp.topMargin = s.dp(7);
            blp.rightMargin = s.dp(7);
            wrap.addView(bv, blp);
        }

        LayoutParams lp = new LayoutParams(0, -1, 1f);
        if (row.getChildCount() > 0) lp.leftMargin = s.dp(10);
        row.addView(wrap, lp);
    }

    private LinearLayout buildLinkChip(int id, int iconRes, String label, Runnable action) {
        LinearLayout chip = s.row();
        chip.setId(id);
        chip.setGravity(Gravity.CENTER);
        chip.setBackground(s.pillGlass());
        chip.setPadding(s.dp(12), s.dp(4), s.dp(14), s.dp(4));
        chip.setClickable(true);
        chip.setFocusable(true);
        chip.setContentDescription(label);
        markAsButton(chip);
        chip.setOnClickListener(v -> action.run());
        s.attachPressScale(chip);

        ImageView iv = new ImageView(host);
        iv.setImageResource(iconRes);
        iv.setColorFilter(MenuSkin.MUTED, PorterDuff.Mode.SRC_IN);
        iv.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        chip.addView(iv, new LayoutParams(s.dp(14), s.dp(14)));

        TextView tv = s.text(label, 12.2f, MenuSkin.INK, true);
        tv.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        LayoutParams tlp = new LayoutParams(-2, -2);
        tlp.leftMargin = s.dp(6);
        chip.addView(tv, tlp);
        return chip;
    }

    private void markAsButton(View v) {
        v.setAccessibilityDelegate(new AccessibilityDelegate() {
            @Override public void onInitializeAccessibilityNodeInfo(View h, AccessibilityNodeInfo n) {
                super.onInitializeAccessibilityNodeInfo(h, n);
                n.setClassName(Button.class.getName());
            }
        });
    }

    private void staggerEnter(View v, long delayMs) {
        if (!ValueAnimator.areAnimatorsEnabled()) return;
        v.setAlpha(0.05f);
        v.setTranslationY(s.dp(10));
        v.animate().alpha(1f).translationY(0f).setStartDelay(delayMs).setDuration(240)
            .setInterpolator(new DecelerateInterpolator(1.6f)).start();
    }

    @Override protected void onDetachedFromWindow() {
        if (heroPulse != null) { heroPulse.cancel(); heroPulse = null; }
        super.onDetachedFromWindow();
    }

    private static final class DropletMark extends View {
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path drop = PathParser.createPathFromPathData("M12,2 C12,2 5,10.2 5,15 C5,18.9 8.1,22 12,22 C15.9,22 19,18.9 19,15 C19,10.2 12,2 12,2 Z");
        private final Path sheen = PathParser.createPathFromPathData("M9.2,13.5 C8.6,15.3 9.2,17.2 10.6,18.2");
        DropletMark(Context c) {
            super(c);
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        }
        @Override protected void onDraw(Canvas c) {
            c.save();
            c.scale(getWidth() / 24f, getHeight() / 24f);
            paint.setStyle(Paint.Style.FILL);
            paint.setShader(new LinearGradient(6, 3, 18, 22, 0xff6af5c1, 0xff2bb585, Shader.TileMode.CLAMP));
            c.drawPath(drop, paint);
            paint.setShader(null);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(1.8f);
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setColor(0xaa071c15);
            c.drawPath(sheen, paint);
            c.restore();
        }
    }

    private static final class Icon extends View {
        private final Path path;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        Icon(Context c, int kind, int color, boolean filled) {
            super(c);
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
            String[] paths = {
                "M4,3 L19,18 M20,3 L5,18 M2,15 L9,22 M22,15 L15,22",
                "M12,2 L21,7 L21,17 L12,22 L3,17 L3,7 Z M3,7 L12,12 L21,7 M12,12 L12,22",
                "M2,5 L8,2 L16,5 L22,2 L22,19 L16,22 L8,19 L2,22 Z M8,2 L8,19 M16,5 L16,22",
                "M2,4 L22,4 L22,17 L2,17 Z M12,17 L12,21 M8,21 L16,21 M10,7.5 L15.5,10.5 L10,13.5 Z",
                "M6,21 L6,3 M6,4 L18.5,4 L15.5,8.5 L18.5,13 L6,13",
                "M9,3 L15,3 M10,3 L10,9 L5,19 C4.5,20 5.2,21 6.3,21 L17.7,21 C18.8,21 19.5,20 19,19 L14,9 L14,3",
                "M6,4 L20,12 L6,20 Z"
            };
            path = PathParser.createPathFromPathData(paths[kind]);
            paint.setColor(color);
            paint.setStyle(filled ? Paint.Style.FILL : Paint.Style.STROKE);
            paint.setStrokeWidth(1.55f);
            paint.setStrokeJoin(Paint.Join.ROUND);
            paint.setStrokeCap(Paint.Cap.ROUND);
        }
        @Override protected void onDraw(Canvas c) {
            c.save();
            c.scale(getWidth() / 24f, getHeight() / 24f);
            c.drawPath(path, paint);
            c.restore();
        }
    }
}
