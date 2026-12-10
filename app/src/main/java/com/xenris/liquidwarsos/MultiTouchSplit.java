// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.view.MotionEvent;

/**
 * Coordinates unconditional multi-finger army splitting across all control modes
 * (TAP, DRAW, FOLLOW, STICK). A single finger keeps each mode's native behavior;
 * once 2+ battlefield fingers are down (including over joystick pads, excluding
 * active-item slots and non-stick HUD controls), multi-finger split takes over
 * until all fingers are released.
 */
final class MultiTouchSplit {
    static final int MAX_TRACKED = 16;

    enum Role { BATTLE, ACTIVE_ITEM, HUD }

    static final class Action {
        boolean forwardToChildren;
        boolean cancelChildren;
        boolean dispatchSplit;
        boolean forceEndTouch;
        boolean resetAfter;
        int triggerItemSlot = -1;
        int finalBattlePointerId = -1;
    }

    private boolean startedOnUi;
    private boolean splitActive;
    private boolean layoutOwnedSingle;
    private final int[] battleIds = new int[MAX_TRACKED];
    private int battleCount;
    private final int[] ignoredIds = new int[MAX_TRACKED];
    private int ignoredCount;
    private int itemPointerId = -1;
    private int itemSlot = -1;
    private final Action out = new Action();

    boolean splitActive() { return splitActive; }
    boolean startedOnUi() { return startedOnUi; }
    boolean layoutOwnedSingle() { return layoutOwnedSingle; }
    void markLayoutOwnedSingle() { layoutOwnedSingle = true; }
    int battleCount() { return battleCount; }
    int[] battleIds() { return battleIds; }
    int itemPointerId() { return itemPointerId; }

    void reset() {
        startedOnUi = false;
        splitActive = false;
        layoutOwnedSingle = false;
        battleCount = 0;
        ignoredCount = 0;
        itemPointerId = -1;
        itemSlot = -1;
    }

    Action onEvent(int maskedAction, int actionPointerId, Role actionRole, int actionItemSlot,
                   boolean blockedContext, boolean joystickHolding, boolean followMode) {
        out.forwardToChildren = false;
        out.cancelChildren = false;
        out.dispatchSplit = false;
        out.forceEndTouch = false;
        out.resetAfter = false;
        out.triggerItemSlot = -1;
        out.finalBattlePointerId = -1;

        if (maskedAction == MotionEvent.ACTION_DOWN) {
            reset();
            if (blockedContext || actionRole != Role.BATTLE) {
                startedOnUi = true;
                if (!blockedContext && actionRole != Role.BATTLE) {
                    addIgnored(actionPointerId);
                }
                out.forwardToChildren = true;
                return out;
            }
            addBattle(actionPointerId);
            out.forwardToChildren = true;
            return out;
        }

        if (blockedContext) {
            out.forwardToChildren = true;
            if (maskedAction == MotionEvent.ACTION_UP || maskedAction == MotionEvent.ACTION_CANCEL) {
                out.resetAfter = true;
            }
            return out;
        }

        if (startedOnUi) {
            // Allow 2+ battlefield fingers to activate multi-finger split even if finger 1 brushed edge HUD.
            if (maskedAction == MotionEvent.ACTION_POINTER_DOWN && actionRole == Role.BATTLE) {
                addBattle(actionPointerId);
                if (battleCount >= 2) {
                    startedOnUi = false;
                    splitActive = true;
                    out.cancelChildren = true;
                    out.dispatchSplit = true;
                    return out;
                }
            } else if (maskedAction == MotionEvent.ACTION_POINTER_UP) {
                removeBattle(actionPointerId);
                removeIgnored(actionPointerId);
            }
            out.forwardToChildren = true;
            if (maskedAction == MotionEvent.ACTION_UP || maskedAction == MotionEvent.ACTION_CANCEL) {
                out.resetAfter = true;
            }
            return out;
        }

        if (maskedAction == MotionEvent.ACTION_CANCEL) {
            if (splitActive) {
                out.dispatchSplit = true;
            } else if (!layoutOwnedSingle) {
                out.forwardToChildren = true;
            }
            out.resetAfter = true;
            return out;
        }

        if (maskedAction == MotionEvent.ACTION_POINTER_DOWN) {
            if (actionRole == Role.ACTIVE_ITEM && itemPointerId < 0) {
                itemPointerId = actionPointerId;
                itemSlot = actionItemSlot;
                if (splitActive) {
                    return out;
                }
                if (joystickHolding) {
                    out.forwardToChildren = true;
                }
                return out;
            }
            if (actionRole != Role.BATTLE) {
                addIgnored(actionPointerId);
                if (!splitActive && joystickHolding) {
                    out.forwardToChildren = true;
                }
                return out;
            }
            addBattle(actionPointerId);
            if (!splitActive && battleCount >= 2) {
                splitActive = true;
                out.cancelChildren = !layoutOwnedSingle;
                out.dispatchSplit = true;
                return out;
            }
            if (splitActive) {
                out.dispatchSplit = true;
                return out;
            }
            if (!layoutOwnedSingle) out.forwardToChildren = true;
            return out;
        }

        if (maskedAction == MotionEvent.ACTION_MOVE) {
            if (splitActive) {
                if (battleCount > 0) out.dispatchSplit = true;
                return out;
            }
            if (itemPointerId >= 0 || ignoredCount > 0) {
                if (joystickHolding) {
                    out.forwardToChildren = true;
                } else if (followMode && !layoutOwnedSingle && battleCount > 0) {
                    // Filter out concurrent item/HUD pointers so FOLLOW never pulls units toward HUD.
                    out.dispatchSplit = true;
                } else if (!layoutOwnedSingle && battleCount > 0) {
                    out.forwardToChildren = true;
                }
                return out;
            }
            if (!layoutOwnedSingle) out.forwardToChildren = true;
            return out;
        }

        if (maskedAction == MotionEvent.ACTION_POINTER_UP) {
            if (actionPointerId == itemPointerId) {
                int slot = itemSlot;
                itemPointerId = -1;
                itemSlot = -1;
                if (splitActive) {
                    if (actionRole == Role.ACTIVE_ITEM && actionItemSlot == slot) {
                        out.triggerItemSlot = slot;
                    }
                    return out;
                }
                if (joystickHolding) {
                    out.forwardToChildren = true;
                } else if (actionRole == Role.ACTIVE_ITEM && actionItemSlot == slot) {
                    out.triggerItemSlot = slot;
                }
                return out;
            }
            if (removeIgnored(actionPointerId)) {
                if (!splitActive && joystickHolding) out.forwardToChildren = true;
                return out;
            }
            boolean wasBattle = containsBattle(actionPointerId);
            if (splitActive) {
                if (wasBattle) {
                    if (battleCount == 1) {
                        out.dispatchSplit = true;
                        out.forceEndTouch = true;
                        out.finalBattlePointerId = actionPointerId;
                        removeBattle(actionPointerId);
                    } else {
                        removeBattle(actionPointerId);
                        out.dispatchSplit = true;
                    }
                }
                return out;
            }
            if (wasBattle && followMode && (itemPointerId >= 0 || ignoredCount > 0) && !layoutOwnedSingle) {
                out.dispatchSplit = true;
                out.forceEndTouch = true;
                out.finalBattlePointerId = actionPointerId;
                removeBattle(actionPointerId);
                return out;
            }
            removeBattle(actionPointerId);
            if (!layoutOwnedSingle) out.forwardToChildren = true;
            return out;
        }

        if (maskedAction == MotionEvent.ACTION_UP) {
            if (splitActive) {
                if (actionPointerId == itemPointerId) {
                    if (actionRole == Role.ACTIVE_ITEM && actionItemSlot == itemSlot) {
                        out.triggerItemSlot = itemSlot;
                    }
                } else if (containsBattle(actionPointerId)) {
                    out.dispatchSplit = true;
                    out.forceEndTouch = true;
                    out.finalBattlePointerId = actionPointerId;
                }
                out.resetAfter = true;
                return out;
            }
            if (actionPointerId == itemPointerId && !joystickHolding) {
                if (actionRole == Role.ACTIVE_ITEM && actionItemSlot == itemSlot) {
                    out.triggerItemSlot = itemSlot;
                }
                out.resetAfter = true;
                return out;
            }
            if (!layoutOwnedSingle) out.forwardToChildren = true;
            out.resetAfter = true;
            return out;
        }

        if (!splitActive && !layoutOwnedSingle) out.forwardToChildren = true;
        return out;
    }

    private void addBattle(int pointerId) {
        if (pointerId < 0 || containsBattle(pointerId) || battleCount >= MAX_TRACKED) return;
        battleIds[battleCount++] = pointerId;
    }

    private boolean containsBattle(int pointerId) {
        for (int i = 0; i < battleCount; i++) if (battleIds[i] == pointerId) return true;
        return false;
    }

    private boolean removeBattle(int pointerId) {
        for (int i = 0; i < battleCount; i++) {
            if (battleIds[i] == pointerId) {
                for (int j = i + 1; j < battleCount; j++) battleIds[j - 1] = battleIds[j];
                battleCount--;
                return true;
            }
        }
        return false;
    }

    private void addIgnored(int pointerId) {
        if (pointerId < 0 || ignoredCount >= MAX_TRACKED) return;
        for (int i = 0; i < ignoredCount; i++) if (ignoredIds[i] == pointerId) return;
        ignoredIds[ignoredCount++] = pointerId;
    }

    private boolean removeIgnored(int pointerId) {
        for (int i = 0; i < ignoredCount; i++) {
            if (ignoredIds[i] == pointerId) {
                for (int j = i + 1; j < ignoredCount; j++) ignoredIds[j - 1] = ignoredIds[j];
                ignoredCount--;
                return true;
            }
        }
        return false;
    }
}
