// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import org.junit.Test;
import static org.junit.Assert.*;

public class OverviewTargetTest {
    @Test public void selectingBlackHoleRespectsLetterboxAndRoundTrips() {
        for(int[] world:new int[][]{{3264,2048,1001},{1600,960,59},{800,480,48}}) {
            for(int w:new int[]{1440,1920,2400}) {
                int h=1080;
                WorldCamera c=new WorldCamera();
                c.viewport((float)w/h);
                c.world(world[0],world[1],world[2],0,false,35,27);
                c.overview=true;
                c.focus(0,0);
                for(int x:new int[]{0,75,c.width-1})for(int y:new int[]{0,37,c.height-1}) {
                    float px=c.screenX(x,w),py=c.screenY(y,h);
                    assertTrue(c.onGround(px,py,w,h));
                    assertEquals(x,c.mapX(px,w));
                    assertEquals(y,c.mapY(py,h));
                }
                assertFalse(c.onGround(-1,1,w,h));
                assertFalse(c.onGround(0,h,w,h));
                if(c.left < -2) {
                    assertFalse(c.onGround(1,h/2,w,h));
                    assertFalse(c.onGround(w-1,h/2,w,h));
                }
                if(c.bottom < -2) {
                    assertFalse(c.onGround(w/2,1,w,h));
                    assertFalse(c.onGround(w/2,h-1,w,h));
                }
            }
        }
    }
}
