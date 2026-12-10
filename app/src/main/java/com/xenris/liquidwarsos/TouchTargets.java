//    This file is part of Liquid Wars.
//
//    Copyright (C) 2013 Henry Shepperd (hshepperd@gmail.com)
//
//    Liquid Wars is free software: you can redistribute it and/or modify
//    it under the terms of the GNU General Public License as published by
//    the Free Software Foundation, either version 3 of the License, or
//    (at your option) any later version.
//
//    Liquid Wars is distributed in the hope that it will be useful,
//    but WITHOUT ANY WARRANTY; without even the implied warranty of
//    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
//    GNU General Public License for more details.
//
//    You should have received a copy of the GNU General Public License
//    along with Liquid Wars.  If not, see <http://www.gnu.org/licenses/>.

package com.xenris.liquidwarsos;

import android.view.MotionEvent;

import java.util.Arrays;

public final class TouchTargets {
    /** Optional upward finger-offset (in view pixels) to avoid thumb occlusion on small screens. */
    public static volatile float verticalOffsetPx = 0f;

    private TouchTargets() {}

    public static void update(MotionEvent event, int viewWidth, int viewHeight, short[] xs, short[] ys) {
        update(event,viewWidth,viewHeight,xs,ys,null);
    }
    public static void update(MotionEvent event,int viewWidth,int viewHeight,short[] xs,short[] ys,WorldCamera camera){
        update(event,viewWidth,viewHeight,xs,ys,camera,0f,0f,null,0,false);
    }

    public static float applyVerticalOffset(float localY, int viewHeight) {
        float offset = verticalOffsetPx;
        if (offset <= 0.5f || viewHeight <= 0) return localY;
        // Smoothly taper offset near the top edge so the top strip remains 100% reachable.
        float zone = Math.max(offset * 2.2f, 1f);
        float factor = localY < zone ? Math.max(0f, localY / zone) : 1f;
        return Math.max(0f, Math.min(viewHeight - 1f, localY - offset * factor));
    }

    public static boolean update(MotionEvent event,int viewWidth,int viewHeight,short[] xs,short[] ys,WorldCamera camera,
                                 float offsetX,float offsetY,int[] allowedPointerIds,int allowedCount,boolean forceEndTouch){
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_CANCEL) {
            // Preserve all active multi-finger targets (e.g., if OS three-finger gesture intercepts).
            if(camera!=null)camera.endTouch();
            return xs[0] >= 0 && ys[0] >= 0;
        }
        if (viewWidth <= 0 || viewHeight <= 0) {
            return false;
        }

        if(camera!=null&&action==MotionEvent.ACTION_DOWN)camera.endTouch();
        int liftedIndex = (!forceEndTouch && action == MotionEvent.ACTION_POINTER_UP) ? event.getActionIndex() : -1;
        boolean ending = forceEndTouch || action == MotionEvent.ACTION_UP;
        int target = 0;
        for (int pointer = 0; pointer < event.getPointerCount() && target < xs.length; pointer++) {
            if (pointer == liftedIndex) {
                continue;
            }
            int pointerId = event.getPointerId(pointer);
            if (allowedPointerIds != null && !contains(allowedPointerIds, allowedCount, pointerId)) {
                continue;
            }
            float localX = event.getX(pointer) - offsetX;
            float localY = applyVerticalOffset(event.getY(pointer) - offsetY, viewHeight);
            if(camera!=null&&!ending)camera.beginTouch(pointerId);
            xs[target] = camera==null?GameViewport.mapX(localX,viewWidth):camera.touchX(localX,viewWidth,pointerId);
            ys[target] = camera==null?(short)(MyRenderer.HEIGHT-1-scale(localY,viewHeight,MyRenderer.HEIGHT)):camera.touchY(localY,viewHeight,pointerId);
            if(camera!=null&&!ending)camera.trackTouch(target,pointerId,localX/viewWidth,localY/viewHeight);
            target++;
        }
        if (target == 0) {
            return false;
        }
        clearFrom(xs, ys, target);
        if(camera!=null)camera.finishTouchTargets(ending ? 0 : target);
        if(camera!=null&&action==MotionEvent.ACTION_POINTER_UP&&!forceEndTouch)camera.endTouch(event.getPointerId(event.getActionIndex()));
        if(camera!=null&&ending)camera.endTouch();
        return true;
    }

    private static boolean contains(int[] ids, int count, int targetId) {
        int limit = Math.min(count, ids.length);
        for (int i = 0; i < limit; i++) {
            if (ids[i] == targetId) return true;
        }
        return false;
    }

    private static void clearFrom(short[] xs, short[] ys, int fromIndex) {
        Arrays.fill(xs, fromIndex, xs.length, (short) -1);
        Arrays.fill(ys, fromIndex, ys.length, (short) -1);
    }

    private static short scale(float value, int viewSize, int mapSize) {
        int coordinate = (int) (value * mapSize / viewSize);
        return (short) Math.max(0, Math.min(mapSize - 1, coordinate));
    }
}
