// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.app.Instrumentation;
import android.app.UiAutomation;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.os.ParcelFileDescriptor;
import android.os.SystemClock;
import android.util.Log;
import android.view.InputDevice;
import android.view.MotionEvent;
import androidx.test.platform.app.InstrumentationRegistry;
import com.xenris.liquidwarsos.activities.FjordActivity;
import org.json.JSONArray;
import org.junit.Test;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.FileOutputStream;
import java.util.HashSet;
import java.util.Set;

import static org.junit.Assert.*;

/** Run with -PfjordQa on the separate QA package, landscape 2400x1080.
 * Dispatch Android MotionEvents to the activity. Observe normal debug telemetry
 * from the FjordActivity process; no simulated commands or in-process rules. */
public class FjordTouchTest {
    final Instrumentation inst=InstrumentationRegistry.getInstrumentation();
    final UiAutomation ui=inst.getUiAutomation();
    final Context context=inst.getTargetContext();
    final int[] ids={0,3,9,14,21};
    long down;
    FjordActivity activity;
    private void visible() {
        assertNotNull(activity);
        boolean[] active={false};
        inst.runOnMainSync(()->active[0]=activity.hasWindowFocus()&&!activity.isFinishing());
        assertTrue("Fjord window visible",active[0]);
    }
    private void send(int count,int action,int index,int[] xy){
        long now=SystemClock.uptimeMillis();
        if(action==MotionEvent.ACTION_DOWN)down=now;
        MotionEvent.PointerProperties[] pp=new MotionEvent.PointerProperties[count];
        MotionEvent.PointerCoords[] pc=new MotionEvent.PointerCoords[count];
        for(int k=0;k<count;k++){
            pp[k]=new MotionEvent.PointerProperties();
            pp[k].id=ids[k];
            pp[k].toolType=MotionEvent.TOOL_TYPE_FINGER;
            pc[k]=new MotionEvent.PointerCoords();
            pc[k].x=xy[k*2];pc[k].y=xy[k*2+1];
            pc[k].size=.1f;pc[k].pressure=1;
        }
        MotionEvent e=MotionEvent.obtain(down,now,action|(index<<MotionEvent.ACTION_POINTER_INDEX_SHIFT),
                count,pp,pc,0,0,1,1,-1,0,InputDevice.SOURCE_TOUCHSCREEN,0);
        boolean[] handled={false};
        try{
            inst.runOnMainSync(()->handled[0]=activity.dispatchTouchEvent(e));
            assertTrue("window handled touch",handled[0]);
        }
        finally{ e.recycle(); }
    }
    private void tap(int x,int y){
        visible();
        int[] p={x,y};
        send(1,MotionEvent.ACTION_DOWN,0,p);
        SystemClock.sleep(45);
        send(1,MotionEvent.ACTION_UP,0,p);
        SystemClock.sleep(185);
    }
    private void screenshot(String name) throws Exception {
        visible();
        Bitmap snap=ui.takeScreenshot();
        assertNotNull(snap);
        try(FileOutputStream output=context.openFileOutput("fjord-touch-"+name+".png",Context.MODE_PRIVATE)){
            assertEquals(2400,snap.getWidth());
            assertEquals(1080,snap.getHeight());
            snap.compress(Bitmap.CompressFormat.PNG,100,output);
        }finally{snap.recycle();}
    }
    private JSONArray stateAfter(long since) throws Exception{
        for(int i=0;i<14;i++){
            ParcelFileDescriptor log=ui.executeShellCommand("logcat -d -t 40 -s FjordPlay:I");
            JSONArray result=null;
            try(BufferedReader r=new BufferedReader(new InputStreamReader(
                    new ParcelFileDescriptor.AutoCloseInputStream(log)))){
                for(String s;(s=r.readLine())!=null;){
                    int f=s.indexOf("frame="),p=s.indexOf(" state=");
                    if(f<0||p<=f||Long.parseLong(s.substring(f+6,p))<since)continue;
                    result=new JSONArray(s.substring(p+7));
                }
            }
            if(result!=null)return result;
            SystemClock.sleep(145);
        }
        fail("Debug frame after "+since+" unavailable");
        return null;
    }
    @Test public void fivePointersAndResume() throws Exception{
        assertTrue("QA build",BuildConfig.DEBUG);
        assertEquals("com.xenris.liquidwarsos.haoke.fjord",context.getPackageName());
        activity=(FjordActivity)inst.startActivitySync(new Intent(context,FjordActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        SystemClock.sleep(4200);
        screenshot("briefing");
        tap(272,535);tap(479,732);tap(473,893);
        SystemClock.sleep(320);
        visible();
        int[] pos={825,385,1036,720,1640,580,1226,324,575,685};
        for(int n=1;n<=5;n++){
            send(n,n==1?MotionEvent.ACTION_DOWN:MotionEvent.ACTION_POINTER_DOWN,n-1,pos);
            SystemClock.sleep(84);
        }
        for(int i=0;i<6;i++){
            for(int k=0;k<5;k++){pos[2*k]+=k==4?-13:17;pos[2*k+1]+=k==1?9:-5;}
            send(5,MotionEvent.ACTION_MOVE,0,pos);
            SystemClock.sleep(67);
        }
        for(int n=5;n>0;n--){
            send(n,n==1?MotionEvent.ACTION_UP:MotionEvent.ACTION_POINTER_UP,n-1,pos);
            SystemClock.sleep(47);
        }
        JSONArray split=stateAfter(SystemClock.elapsedRealtime()+45);
        screenshot("five");
        assertEquals(5,split.getInt(25));
        int count=0;
        Set<String> destinations=new HashSet<>();
        for(int k=0;k<5;k++){
            int n=split.getInt(34+k*5);
            assertTrue("Squad "+k+" active",n>0);
            count+=n;
            destinations.add(split.getInt(35+k*5)+","+split.getInt(36+k*5));
        }
        assertEquals(5,destinations.size());
        assertEquals(split.getInt(4),count);
        assertEquals(4800,count+split.getInt(5));
        Log.i("FjordTouch","five active squads at "+destinations+", total "+count);
        tap(1481,990);
        JSONArray merged=stateAfter(SystemClock.elapsedRealtime()+50);
        screenshot("merged");
        assertEquals(1,merged.getInt(25));
        assertEquals(split.getInt(35),merged.getInt(35));
        assertEquals(split.getInt(36),merged.getInt(36));
        tap(82,72);
        screenshot("pause");
        tap(1200,600);
        JSONArray resumed=stateAfter(SystemClock.elapsedRealtime()+50);
        assertTrue(resumed.getDouble(0)>merged.getDouble(0));
        assertEquals(resumed.getInt(4)+resumed.getInt(5),4800);
        Log.i("FjordTouch","merge and resume "+merged.getInt(0)+" to "+resumed.getInt(0));
    }
}
