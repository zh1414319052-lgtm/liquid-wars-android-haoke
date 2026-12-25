// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.graphics.Rect;
import androidx.test.core.app.ActivityScenario;
import com.xenris.liquidwarsos.activities.GameActivity;

/** Coordinates for historical tests using the current adjustable overlay. */
final class JoystickProbeGeometry {
    final float leftX,rightX,y,rightY,radius,travel,scale;
    private JoystickProbeGeometry(JoystickOverlay pads,Rect hud) {
        int[] origin=new int[2];
        pads.getLocationOnScreen(origin);
        leftX=origin[0]+pads.padX(0)-hud.left;
        rightX=origin[0]+pads.padX(1)-hud.left;
        y=origin[1]+pads.padY(0)-hud.top;
        rightY=origin[1]+pads.padY(1)-hud.top;
        radius=pads.radius();
        travel=.66f*radius;
        JoystickPlacement prefs=new JoystickPlacement();
        prefs.load(pads.getContext().getSharedPreferences("battle-controls",0));
        scale=prefs.size();
    }
    static JoystickProbeGeometry read(ActivityScenario<GameActivity> scene,Rect hud) {
        JoystickProbeGeometry[] out=new JoystickProbeGeometry[1];
        scene.onActivity(a->out[0]=new JoystickProbeGeometry(a.findViewById(R.id.joystick_overlay),hud));
        return out[0];
    }
}
