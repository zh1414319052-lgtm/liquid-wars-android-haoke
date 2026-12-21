// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.content.Intent;
import android.view.View;
import android.widget.ImageView;
import android.widget.Spinner;
import java.io.InputStream;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import com.xenris.liquidwarsos.activities.GameActivity;
import com.xenris.liquidwarsos.activities.SinglePlayerGameSetupActivity;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.android.controller.ActivityController;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;
import static org.robolectric.Shadows.shadowOf;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=34,qualifiers="zh-rCN-w792dp-h360dp-land-xxhdpi")
public class ClassicPairTest {
    private ActivityController<SinglePlayerGameSetupActivity> build(){
        Intent pair=ClassicPair.setup(RuntimeEnvironment.getApplication());
        return Robolectric.buildActivity(SinglePlayerGameSetupActivity.class,pair).create().start().resume().visible();
    }

    @Test public void legacyMenusAndTwoMapMenuHaveIndependentSettings(){
        ActivityController<SinglePlayerGameSetupActivity> c=build();
        SinglePlayerGameSetupActivity a=c.get();
        Spinner map=a.findViewById(R.id.map_spinner),size=a.findViewById(R.id.teamsize_spinner);
        assertEquals("featured",SetupPreferences.scope(a));
        assertEquals(2,map.getCount());
        assertEquals(48,ClassicPair.map(map.getSelectedItemPosition()));
        assertEquals("1000",size.getSelectedItem().toString());
        assertEquals(0,TacticalModes.loadClassicFlags(a));
        assertEquals(View.GONE,a.findViewById(R.id.setup_models).getVisibility());
        assertEquals(View.GONE,a.findViewById(R.id.classic_overlay).getVisibility());
        assertTrue(a.findViewById(R.id.classic_routes).performClick());
        assertEquals(View.VISIBLE,a.findViewById(R.id.classic_overlay).getVisibility());
        a.nextMap(null);
        assertEquals(1,map.getSelectedItemPosition());
        a.nextMap(null);
        assertEquals(0,map.getSelectedItemPosition());
        a.previousMap(null);
        assertEquals(1,map.getSelectedItemPosition());
        c.pause().stop().destroy();

        ActivityController<SinglePlayerGameSetupActivity> normal=Robolectric.buildActivity(SinglePlayerGameSetupActivity.class).create().start();
        SinglePlayerGameSetupActivity lobby=normal.get();
        assertFalse(ClassicPair.active(lobby));
        assertEquals("classic",SetupPreferences.scope(lobby));
        assertEquals(60,((Spinner)lobby.findViewById(R.id.map_spinner)).getCount());
        assertEquals(View.VISIBLE,lobby.findViewById(R.id.setup_models).getVisibility());
        assertNull(lobby.findViewById(R.id.classic_overlay));
        normal.stop().destroy();
    }
    @Test public void twoMovieOrientationsAndRestoration(){
        ActivityController<SinglePlayerGameSetupActivity> c=build();
        SinglePlayerGameSetupActivity a=c.get();
        ImageView image=a.findViewById(R.id.map_imageview);
        assertEquals(-1f,image.getScaleX(),0f);
        assertEquals(-1f,image.getScaleY(),0f);
        assertEquals(2,ClassicPair.orientation(a,40));
        assertEquals(3,ClassicPair.orientation(a,48));
        a.findViewById(R.id.classic_flip_y).performClick();
        assertEquals(1,ClassicPair.orientation(a,48));
        assertEquals(1f,image.getScaleY(),0f);
        assertEquals(2,ClassicPair.orientation(a,40));
        a.findViewById(R.id.classic_flip_x).performClick();
        assertEquals(0,ClassicPair.orientation(a,48));
        a.findViewById(R.id.classic_original).performClick();
        assertEquals(3,ClassicPair.orientation(a,48));
        a.findViewById(R.id.classic_flip_x).performClick();
        a.findViewById(R.id.start_button).performClick();
        Intent play=shadowOf(a).getNextStartedActivity();
        assertEquals(GameActivity.class.getName(),play.getComponent().getClassName());
        assertEquals(2,play.getIntExtra(ClassicPair.FLIP,-1));
        c.pause().stop().destroy();
    }
    @Test public void previewRoutesStayClearOfWallsAtEveryOrientation() throws Exception {
        for(int id:new int[]{40,48}){
            int[][] routes=id==40?ClassicPreview.CORAL:ClassicPreview.CRYSTAL;
            Bitmap wall;
            try(InputStream in=RuntimeEnvironment.getApplication().getAssets().open("maps/"+id+"-map.png")){
                wall=BitmapFactory.decodeStream(in);
            }
            assertEquals(800,wall.getWidth());
            assertEquals(480,wall.getHeight());
            assertEquals(255,wall.getPixel(0,0)>>>24);
            assertEquals(0,wall.getPixel(400,240)>>>24);
            for(int bits=0;bits<4;bits++)for(int[] route:routes){
                int end=route.length-2;
                assertEquals(routes[0][routes[0].length-2],route[end]);
                assertEquals(routes[0][routes[0].length-1],route[end+1]);
                for(int j=0;j<end;j+=2){
                    for(int k=0;k<=250;k++){
                        int x=Math.round(route[j]+(route[j+2]-route[j])*k/250f);
                        int y=Math.round(route[j+1]+(route[j+3]-route[j+1])*k/250f);
                        int showX=(bits&1)!=0?x:800-x;
                        int showY=(bits&2)!=0?y:480-y;
                        for(int dx=-5;dx<=5;dx++)for(int dy=-5;dy<=5;dy++){
                            int col=(bits&1)!=0?799-showX:showX;
                            int row=(bits&2)!=0?479-showY:showY;
                            assertEquals(0,wall.getPixel(col+dx,row+dy)>>>24);
                        }
                    }
                }
            }
        }
    }
}
