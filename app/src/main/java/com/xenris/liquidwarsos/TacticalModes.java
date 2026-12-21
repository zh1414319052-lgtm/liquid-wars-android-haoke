// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import com.xenris.liquidwarsos.activities.GameActivity;
import com.xenris.liquidwarsos.activities.ClassicSandboxActivity;

/** Shared mode flags, gene definitions, 3-pick-1 gene dialog and sandbox launcher. Noto Sans SC / OFL. */
public final class TacticalModes {
    public static final int MAGIC = 0x4c574d31;
    public static final int TELEMETRY_MAGIC = 0x4c575432;

    public static final int FLAG_KING           = 1 << 0;
    public static final int FLAG_TERRAIN_STORM  = 1 << 1;
    public static final int FLAG_GENE           = 1 << 2;
    public static final int FLAG_FOG            = 1 << 3;
    public static final int FLAG_SANDBOX        = 1 << 4;
    public static final int FLAG_NO_ITEMS       = 1 << 5;
    public static final int FLAG_BALANCED_ITEMS = 1 << 6;
    public static final int FLAG_ENDGAME_FAIR   = 1 << 7;

    private static final int CLASSIC_MASK = FLAG_KING | FLAG_GENE | FLAG_FOG | FLAG_TERRAIN_STORM | FLAG_NO_ITEMS | FLAG_BALANCED_ITEMS;

    public static final int DEFAULT_EXPEDITION_FLAGS = FLAG_KING | FLAG_TERRAIN_STORM | FLAG_GENE | FLAG_FOG;
    public static final int DEFAULT_CLASSIC_FLAGS    = FLAG_KING | FLAG_GENE;

    public static final String EXTRA_MODE_FLAGS   = "tactical_mode_flags";
    public static final String EXTRA_SANDBOX_ITEM = "sandbox_item_kind";

    private static final String PREFS = "battle-controls";
    private static final String KEY_EXPEDITION = "tactical-flags-expedition";
    private static final String KEY_CLASSIC    = "tactical-flags-classic";

    public static final int GENE_NONE       = 0;
    public static final int GENE_VISCOUS    = 1;
    public static final int GENE_MERCURY    = 2;
    public static final int GENE_SIPHON     = 3;
    public static final int GENE_FROSTBREAK = 4;
    public static final int GENE_ROUT       = 5;

    private TacticalModes() {}

    public static int loadExpeditionFlags(Context c) {
        return c.getSharedPreferences(PREFS, 0).getInt(KEY_EXPEDITION, DEFAULT_EXPEDITION_FLAGS);
    }

    public static void saveExpeditionFlags(Context c, int flags) {
        c.getSharedPreferences(PREFS, 0).edit().putInt(KEY_EXPEDITION, flags & 0x0f).apply();
    }

    public static int loadClassicFlags(Context c) {
        boolean pair=c instanceof Activity && ClassicPair.active((Activity)c);
        return c.getSharedPreferences(PREFS, 0).getInt(pair?KEY_CLASSIC+"-pair":KEY_CLASSIC,
            pair?0:DEFAULT_CLASSIC_FLAGS) & CLASSIC_MASK;
    }

    public static void saveClassicFlags(Context c, int flags) {
        boolean pair=c instanceof Activity && ClassicPair.active((Activity)c);
        c.getSharedPreferences(PREFS, 0).edit().putInt(pair?KEY_CLASSIC+"-pair":KEY_CLASSIC,
            flags & CLASSIC_MASK).apply();
    }

    public static String geneName(int geneId) {
        switch (geneId) {
            case GENE_VISCOUS:    return BattleText.t("高粘稠护甲", "Viscous Armor");
            case GENE_MERCURY:    return BattleText.t("疾速汞流", "Mercury Surge");
            case GENE_SIPHON:     return BattleText.t("嗜血虹吸", "Siphon Flow");
            case GENE_FROSTBREAK: return BattleText.t("破冰抗性", "Frostbreaker");
            case GENE_ROUT:       return BattleText.t("溃散威慑", "Encirclement Rout");
            default:              return BattleText.t("无基因", "No Gene");
        }
    }

    public static String geneTag(int geneId) {
        switch (geneId) {
            case GENE_VISCOUS:    return BattleText.t("防御型", "DEFENSE");
            case GENE_MERCURY:    return BattleText.t("突袭型", "SPEED");
            case GENE_SIPHON:     return BattleText.t("续航型", "SUSTAIN");
            case GENE_FROSTBREAK: return BattleText.t("反控型", "ANTI-CC");
            case GENE_ROUT:       return BattleText.t("包抄型", "FLANK");
            default:              return "";
        }
    }

    public static String geneDesc(int geneId) {
        switch (geneId) {
            case GENE_VISCOUS:    return BattleText.t("受击减伤 +15%，移速 -8% · 正面稳扎稳打", "Damage taken -15%, speed -8%");
            case GENE_MERCURY:    return BattleText.t("移速 +18%，新转化液滴初始血量 -1 · 极速包抄抢点", "Speed +18%, fresh converts -1 HP");
            case GENE_SIPHON:     return BattleText.t("每转化 1 颗敌军，为周围最多 3 颗友军回血 · 团战越打越硬", "Each capture heals up to 3 nearby allies");
            case GENE_FROSTBREAK: return BattleText.t("被冻结时长减半，受击转化时每次提前破冰 0.35 秒", "Halves freeze duration; hits thaw faster");
            case GENE_ROUT:       return BattleText.t("五面合围残血敌兵直接触发士气溃散，瞬间变色归降", "5-side surround instantly converts weakened foes");
            default:              return BattleText.t("保留纯粹默认属性", "Standard liquid properties");
        }
    }

    public static int geneColor(int geneId) {
        switch (geneId) {
            case GENE_VISCOUS:    return 0xff7ec8e3;
            case GENE_MERCURY:    return 0xffffd166;
            case GENE_SIPHON:     return 0xff80ed99;
            case GENE_FROSTBREAK: return 0xff8be9fd;
            case GENE_ROUT:       return 0xffff8fa3;
            default:              return 0xffc6d8d3;
        }
    }

    public interface GeneCallback {
        void onChosen(int geneId);
    }

    public static AlertDialog showGenePicker(Activity activity, int[] offer, GeneCallback callback) {
        float dp = activity.getResources().getDisplayMetrics().density;
        Typeface font = Typeface.createFromAsset(activity.getAssets(), "fonts/NotoSansSC-Intro.ttf");

        LinearLayout root = new LinearLayout(activity);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(Math.round(18 * dp), Math.round(14 * dp), Math.round(18 * dp), Math.round(10 * dp));
        root.setBackgroundColor(android.graphics.Color.TRANSPARENT);

        TextView title = new TextView(activity);
        title.setTypeface(font);
        title.setFontVariationSettings("'wght' 700");
        title.setTextSize(18);
        title.setTextColor(0xfff5e6ba);
        title.setGravity(Gravity.CENTER);
        title.setText(BattleText.t("选择本局液态基因（3 选 1）", "Choose Match Liquid Gene (Pick 1 of 3)"));
        root.addView(title);

        TextView sub = new TextView(activity);
        sub.setTypeface(font);
        sub.setTextSize(11.5f);
        sub.setTextColor(0xff9dc2bc);
        sub.setGravity(Gravity.CENTER);
        sub.setPadding(0, Math.round(4 * dp), 0, Math.round(10 * dp));
        sub.setText(BattleText.t("仅本局生效，零额外操作按键 · AI 对手也会各自携带随机基因", "Active for this match only · AI armies also carry random genes"));
        root.addView(sub);

        LinearLayout row = new LinearLayout(activity);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER);
        root.addView(row);

        final AlertDialog[] holder = new AlertDialog[1];
        for (int i = 0; i < 3; i++) {
            final int g = (offer != null && i < offer.length && offer[i] >= 1 && offer[i] <= 5) ? offer[i] : (i + 1);
            int accent = geneColor(g);

            LinearLayout card = new LinearLayout(activity);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setPadding(Math.round(11 * dp), Math.round(10 * dp), Math.round(11 * dp), Math.round(10 * dp));
            GradientDrawable bg = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0xe01b3440, 0xec13262f});
            bg.setCornerRadius(12 * dp);
            bg.setStroke(Math.round(1.4f * dp), accent);
            card.setBackground(bg);

            TextView badge = new TextView(activity);
            badge.setTypeface(font);
            badge.setTextSize(10);
            badge.setTextColor(accent);
            badge.setText(geneTag(g));
            card.addView(badge);

            TextView name = new TextView(activity);
            name.setTypeface(font);
            name.setFontVariationSettings("'wght' 700");
            name.setTextSize(14.5f);
            name.setTextColor(0xfff4f7f2);
            name.setPadding(0, Math.round(3 * dp), 0, Math.round(5 * dp));
            name.setText(geneName(g));
            card.addView(name);

            TextView desc = new TextView(activity);
            desc.setTypeface(font);
            desc.setTextSize(11);
            desc.setTextColor(0xffc9dcd7);
            desc.setText(geneDesc(g));
            card.addView(desc);

            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, 1f);
            lp.setMargins(Math.round(5 * dp), 0, Math.round(5 * dp), 0);
            card.setLayoutParams(lp);
            card.setClickable(true);
            card.setOnClickListener(v -> {
                if (holder[0] != null) holder[0].dismiss();
                if (callback != null) callback.onChosen(g);
            });
            row.addView(card);
        }

        ScrollView scroll = new ScrollView(activity);
        scroll.setScrollbarFadingEnabled(false);
        scroll.addView(root);
        AlertDialog dialog = new AlertDialog.Builder(activity)
                .setView(scroll)
                .setCancelable(false)
                .setNegativeButton(BattleText.t("跳过（不使用基因）", "Skip (No Gene)"), (d, w) -> {
                    if (callback != null) callback.onChosen(GENE_NONE);
                })
                .create();
        holder[0] = dialog;
        dialog.setCanceledOnTouchOutside(false);
        dialog.show();
        if (dialog.getButton(AlertDialog.BUTTON_NEGATIVE) != null) {
            dialog.getButton(AlertDialog.BUTTON_NEGATIVE).setTypeface(font);
            dialog.getButton(AlertDialog.BUTTON_NEGATIVE).setTextColor(0xffa9c8c0);
        }
        return dialog;
    }

    public static void launchSandbox(Context context, int itemKind) {
        Activity a=DisplayFrameRate.activity(context);
        if(a instanceof ClassicSandboxActivity) {
            if(!((ClassicSandboxActivity)a).trySandboxItem(itemKind))
                android.widget.Toast.makeText(context,BattleText.t("暂时没有空地，请稍后重试","No space right now. Try again shortly."),android.widget.Toast.LENGTH_SHORT).show();
            return;
        }
        Intent intent = new Intent(context, ClassicSandboxActivity.class);
        if(a instanceof GameActivity && ClassicPair.active(a)){
            intent.putExtra(ClassicSandboxActivity.ARENA,StaticBits.map);
            intent.putExtra(ClassicPair.FLIP,ClassicPair.orientation(a,StaticBits.map));
        }
        intent.putExtra(EXTRA_MODE_FLAGS, FLAG_SANDBOX);
        intent.putExtra(EXTRA_SANDBOX_ITEM, itemKind);
        context.startActivity(intent);
    }
}
