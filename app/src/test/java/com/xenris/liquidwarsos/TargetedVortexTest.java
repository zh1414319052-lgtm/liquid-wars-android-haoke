// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import java.util.Collections;
import org.junit.Test;
import static org.junit.Assert.*;

/** Exact packets used by the local two-map game. */
public class TargetedVortexTest {
    @Test public void targetSharesOneAtomicFrameWithItsSlot() {
        OrderProtocol orders=new OrderProtocol();
        short[][] order=orders.placeHole(7,237,304);
        assertArrayEquals(new short[]{-5,1,2,237,-1},order[0]);
        assertArrayEquals(new short[]{35,7,1,304,-1},order[1]);
        short[][] slot=orders.packet(OrderProtocol.ACTIVE,OrderProtocol.ALL,7,
                Collections.singletonList(new int[]{2,0}),0);
        assertEquals(0,slot[1][2]);
        assertEquals(-1,slot[0][3]);
        assertTrue(order[0][1]!=slot[0][1]);
    }

    @Test public void nextMoveDoesNotEraseOrDuplicateCast() {
        OrderProtocol orders=new OrderProtocol();
        short[][] x=new short[6][5],y=new short[6][5];
        OrderQueue queue=new OrderQueue();
        short[][] cast=orders.placeHole(1,613,88);
        assertTrue(queue.offer(0,cast[0],cast[1],x,y));
        cast[0][3]=0;
        short[] direct={234,-1,-1,-1,-1};
        assertTrue(queue.offer(0,direct,direct,x,y));
        assertEquals(1,queue.size(0));
        queue.apply(x,y);
        assertEquals(613,x[0][3]);
        assertEquals(88,y[0][3]);
        assertEquals(0,queue.size(0));
    }

    @Test public void offScreenCannotOverflowIntoAnUntargetedCast() {
        OrderProtocol orders=new OrderProtocol();
        for(int[] point:new int[][]{{-1,-1},{-1,0},{0,-1},{0,32768},{65535,230}}){
            try {
                orders.placeHole(1,point[0],point[1]);
                fail("outside coordinate accepted");
            } catch(IllegalArgumentException expected) {
                assertNotNull(expected.getMessage());
            }
        }
        assertEquals(1,orders.placeHole(99,0,0)[0][1]);
    }

    @Test public void fullMapReticleIsIndependentOfThePreviousZoom() {
        WorldCamera camera=new WorldCamera();
        for(int map:new int[]{40,48}){
            camera.world(800,480,map,map==40?2:3,false,676,193);
            for(float zoom:new float[]{1.0f,1.35f,1.75f}){
                camera.setClassicZoom(zoom);
                float previous=camera.classicZoom;
                camera.setClassicZoom(1f);
                for(int x:new int[]{0,6,207,593,799}){
                    for(int y:new int[]{0,1,178,402,479}){
                        assertEquals(x,camera.mapX(camera.screenX(x,2370),2370));
                        assertEquals(y,camera.mapY(camera.screenY(y,1080),1080));
                    }
                }
                camera.setClassicZoom(previous);
                assertEquals(zoom,camera.classicZoom,.0001f);
            }
        }
    }
}
