// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.app.Activity;
import android.content.Context;
import android.util.AttributeSet;
import android.view.MotionEvent;
import android.widget.FrameLayout;

/**
 * Top-level battlefield container enabling unconditional multi-finger (2-5 fingers)
 * splitting across TAP, DRAW, FOLLOW and STICK modes without altering single-finger
 * behavior or HUD/modal interactions.
 */
public final class BattleTouchLayout extends FrameLayout {
    private final MultiTouchSplit split = new MultiTouchSplit();
    private final int[] singlePointer = new int[1];
    private final short[] peakX = {-1, -1, -1, -1, -1};
    private final short[] peakY = {-1, -1, -1, -1, -1};
    private int peakCount;
    private boolean battleHolding;
    private boolean choosingHole;

    public BattleTouchLayout(Context context) {
        super(context);
    }

    public BattleTouchLayout(Context context, AttributeSet attrs) {
        super(context, attrs);
    }

    public BattleTouchLayout(Context context, AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
    }

    public boolean isBattleTouching() {
        return battleHolding;
    }

    private void clearPeak() {
        peakCount = 0;
        java.util.Arrays.fill(peakX, (short) -1);
        java.util.Arrays.fill(peakY, (short) -1);
    }

    private void setBattleHolding(boolean holding) {
        if (battleHolding == holding) return;
        battleHolding = holding;
        TacticalOverlay tac = tactical();
        if (tac != null) tac.invalidate();
        ItemOverlay item = items();
        if (item != null) item.invalidate();
        ExpeditionOverlay exp = expedition();
        if (exp != null) exp.invalidate();
    }

    private MyGLSurfaceView surface() { return findViewById(R.id.mySurfaceView); }
    private ItemOverlay items() { return findViewById(R.id.item_overlay); }
    private TacticalOverlay tactical() { return findViewById(R.id.tactical_overlay); }
    private ExpeditionOverlay expedition() { return findViewById(R.id.expedition_overlay); }
    private JoystickOverlay joystick() { return findViewById(R.id.joystick_overlay); }

    private boolean spectator() {
        Activity a = DisplayFrameRate.activity(getContext());
        return a != null && a.getIntent().getBooleanExtra("spectator", false);
    }

    private boolean blockedContext() {
        if (spectator()) return true;
        JoystickOverlay joy = joystick();
        if (joy != null && joy.editing()) return true;
        ExpeditionOverlay exp = expedition();
        if (exp != null && (exp.modalOpen() || exp.isAiming())) return true;
        ItemOverlay item = items();
        return item != null && item.isAiming();
    }

    private boolean introVisible() {
        android.view.View intro = findViewById(R.id.match_intro);
        return intro != null && intro.getVisibility() == VISIBLE;
    }

    private int activeSlotAt(float x, float y) {
        if (introVisible()) return -1;
        ItemOverlay item = items();
        return item == null ? -1 : item.hitActiveSlot(x, y);
    }

    private MultiTouchSplit.Role classify(float x, float y, int activeSlot) {
        if (activeSlot >= 0) return MultiTouchSplit.Role.ACTIVE_ITEM;
        TacticalOverlay tac = tactical();
        if (tac != null && tac.isHudButton(x, y)) return MultiTouchSplit.Role.HUD;
        if (introVisible()) return MultiTouchSplit.Role.BATTLE;
        ExpeditionOverlay exp = expedition();
        if (exp != null && exp.isHudControl(x, y)) return MultiTouchSplit.Role.HUD;
        ItemOverlay item = items();
        if (item != null && item.isHudControl(x, y)) return MultiTouchSplit.Role.HUD;
        return MultiTouchSplit.Role.BATTLE;
    }

    private void cancelChildren(MotionEvent source) {
        MyGLSurfaceView surf = surface();
        if (surf != null) surf.beginMultiTouchTakeover();
        MotionEvent cancel = MotionEvent.obtain(source);
        cancel.setAction(MotionEvent.ACTION_CANCEL);
        try {
            super.dispatchTouchEvent(cancel);
        } finally {
            cancel.recycle();
            if (surf != null) surf.endMultiTouchTakeover();
        }
        TacticalOverlay tac = tactical();
        if (tac != null) tac.onMultiTouchTakeover();
        JoystickOverlay joy = joystick();
        if (joy != null) joy.cancelForMultiTouch();
    }

    void cancelMultiTouch() {
        boolean wasSplit = split.splitActive();
        split.reset();
        clearPeak();
        setBattleHolding(false);
        if (wasSplit) {
            MyGLSurfaceView surf = surface();
            if (surf != null) surf.camera.endTouch();
        }
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent ev) {
        if (ev == null) return false;
        int masked = ev.getActionMasked();
        // Keep the complete placement gesture in one owner. Never let
        // pointer-up turn into a movement, a split, or a second item.
        ItemOverlay picker=items();
        if(masked==MotionEvent.ACTION_DOWN)choosingHole=picker!=null&&picker.placingHole();
        if(choosingHole){
            if(picker!=null&&picker.placingHole())picker.holeTouch(ev);
            if(masked==MotionEvent.ACTION_UP||masked==MotionEvent.ACTION_CANCEL){
                choosingHole=false;
                split.reset();
                setBattleHolding(false);
                clearPeak();
            }
            return true;
        }
        int index = ev.getActionIndex();
        int pointerId = index >= 0 && index < ev.getPointerCount() ? ev.getPointerId(index) : -1;
        float ax = index >= 0 && index < ev.getPointerCount() ? ev.getX(index) : 0f;
        float ay = index >= 0 && index < ev.getPointerCount() ? ev.getY(index) : 0f;

        boolean blocked = blockedContext();
        int slot = -1;
        MultiTouchSplit.Role role = MultiTouchSplit.Role.BATTLE;
        if (!blocked && (masked == MotionEvent.ACTION_DOWN
                || masked == MotionEvent.ACTION_POINTER_DOWN
                || masked == MotionEvent.ACTION_POINTER_UP
                || masked == MotionEvent.ACTION_UP)) {
            slot = activeSlotAt(ax, ay);
            role = classify(ax, ay, slot);
        }

        if (masked == MotionEvent.ACTION_DOWN) {
            clearPeak();
            setBattleHolding(!blocked && role == MultiTouchSplit.Role.BATTLE);
        } else if (masked == MotionEvent.ACTION_UP || masked == MotionEvent.ACTION_CANCEL) {
            setBattleHolding(false);
        }

        JoystickOverlay joy = joystick();
        TacticalOverlay tac = tactical();
        boolean stickHolding = joy != null && joy.isStickHolding();
        boolean followMode = tac != null && tac.followEnabled();

        MultiTouchSplit.Action act = split.onEvent(masked, pointerId, role, slot, blocked, stickHolding, followMode);

        if (split.splitActive() && split.battleCount() > 0) {
            setBattleHolding(true);
        }

        if (act.cancelChildren) {
            cancelChildren(ev);
        } else if (act.dispatchSplit && split.splitActive() && masked == MotionEvent.ACTION_POINTER_DOWN) {
            // Even when layout owned the first edge finger, make sure squad selection resets to ALL.
            if (tac != null) tac.onMultiTouchTakeover();
            if (joy != null) joy.cancelForMultiTouch();
        }

        boolean handled = false;
        if (act.dispatchSplit) {
            MyGLSurfaceView surf = surface();
            if (surf != null) {
                if (masked == MotionEvent.ACTION_CANCEL && peakCount >= 2) {
                    // Protect active multi-finger split targets if OS three-finger gesture intercepts.
                    surf.commitPreservedMultiTouch(peakX, peakY);
                } else if (act.finalBattlePointerId >= 0) {
                    singlePointer[0] = act.finalBattlePointerId;
                    surf.applyMultiTouch(ev, singlePointer, 1, act.forceEndTouch);
                    clearPeak();
                } else if (surf.applyMultiTouch(ev, split.battleIds(), split.battleCount(), act.forceEndTouch)) {
                    if (split.battleCount() >= 2) {
                        surf.copyMultiTargets(peakX, peakY);
                        peakCount = split.battleCount();
                    } else {
                        clearPeak();
                    }
                }
            }
            handled = true;
        }

        if (act.triggerItemSlot >= 0 && joy != null) {
            joy.useItem(act.triggerItemSlot);
        }

        if (act.forwardToChildren) {
            handled = super.dispatchTouchEvent(ev);
            if (masked == MotionEvent.ACTION_DOWN && !handled && !split.startedOnUi() && !blocked) {
                // Keep receiving subsequent ACTION_POINTER_DOWN even if finger 1 landed in classic letterbox margin.
                split.markLayoutOwnedSingle();
                handled = true;
            }
        } else if (!handled) {
            handled = true;
        }

        if (act.resetAfter) {
            split.reset();
            clearPeak();
            setBattleHolding(false);
        }
        return handled;
    }

    @Override
    public void onWindowFocusChanged(boolean hasWindowFocus) {
        super.onWindowFocusChanged(hasWindowFocus);
        if (!hasWindowFocus) cancelMultiTouch();
    }

    @Override
    protected void onDetachedFromWindow() {
        cancelMultiTouch();
        super.onDetachedFromWindow();
    }
}
