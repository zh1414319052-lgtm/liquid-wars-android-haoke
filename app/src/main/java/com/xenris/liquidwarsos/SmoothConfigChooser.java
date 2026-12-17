// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.content.Context;
import android.content.SharedPreferences;
import android.opengl.GLSurfaceView;
import android.util.Log;
import javax.microedition.khronos.egl.EGL10;
import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.egl.EGLDisplay;

/** GLES1-compatible selection; all three game activities share this viewport. */
public final class SmoothConfigChooser implements GLSurfaceView.EGLConfigChooser {
    private static final String PREFS = "gl-compat";
    private static final String KEY_PENDING = "gl-init-pending";
    private static final String KEY_NO_MSAA = "gl-no-msaa";
    private final int depth,renderable;
    private final Context appContext;
    public SmoothConfigChooser(){this(false,null);}
    public SmoothConfigChooser(boolean threeD){this(threeD,null);}
    public SmoothConfigChooser(boolean threeD, Context context){
        depth=threeD?16:0;renderable=threeD?4:1;
        appContext=context==null?null:context.getApplicationContext();
    }
    public static void markFrameDrawn(Context context){
        if(context==null)return;
        try{
            SharedPreferences sp=context.getApplicationContext().getSharedPreferences(PREFS,0);
            if(sp.getBoolean(KEY_PENDING,false))sp.edit().putBoolean(KEY_PENDING,false).apply();
        }catch(Throwable ignored){}
    }
    @Override public EGLConfig chooseConfig(EGL10 egl, EGLDisplay display) {
        boolean forceNoMsaa=false;
        if(appContext!=null){
            try{
                SharedPreferences sp=appContext.getSharedPreferences(PREFS,0);
                if(sp.getBoolean(KEY_PENDING,false)){
                    sp.edit().putBoolean(KEY_NO_MSAA,true).putBoolean(KEY_PENDING,false).commit();
                    Log.w("LWGraphics","Previous EGL init interrupted; forcing MSAA=0 fallback");
                }
                forceNoMsaa=sp.getBoolean(KEY_NO_MSAA,false);
            }catch(Throwable ignored){}
        }
        int[] attempts=forceNoMsaa?new int[]{0}:new int[]{4,2,0};
        for (int samples : attempts) {
            EGLConfig config = find(egl, display, 8, 8, 8, samples);
            if (config != null) {
                int actual=attribute(egl, display, config, EGL10.EGL_SAMPLES);
                if(actual>0&&appContext!=null){
                    try{appContext.getSharedPreferences(PREFS,0).edit().putBoolean(KEY_PENDING,true).commit();}catch(Throwable ignored){}
                }
                Log.i("LWGraphics", "RGB888 EGL samples=" + actual + (forceNoMsaa?" (compat)":""));
                return config;
            }
        }
        EGLConfig fallback = find(egl, display, 5, 6, 5, 0);
        if (fallback == null) throw new IllegalArgumentException("No compatible GLES1 window configuration");
        Log.w("LWGraphics", "RGB565 EGL fallback, no multisampling");
        return fallback;
    }

    private EGLConfig find(EGL10 egl, EGLDisplay display, int red, int green, int blue, int samples) {
        int[] spec = {
            EGL10.EGL_RED_SIZE, red, EGL10.EGL_GREEN_SIZE, green, EGL10.EGL_BLUE_SIZE, blue,
            EGL10.EGL_SURFACE_TYPE, EGL10.EGL_WINDOW_BIT,
            EGL10.EGL_DEPTH_SIZE,depth,
            0x3040, renderable, // Garden GLES2; classic GLES1 is unchanged.
            EGL10.EGL_SAMPLE_BUFFERS, samples == 0 ? 0 : 1,
            EGL10.EGL_SAMPLES, samples, EGL10.EGL_NONE
        };
        int[] count = new int[1];
        if (!egl.eglChooseConfig(display, spec, null, 0, count) || count[0] == 0) return null;
        EGLConfig[] configs = new EGLConfig[count[0]];
        if (!egl.eglChooseConfig(display, spec, configs, configs.length, count)) return null;
        EGLConfig best = null; int bestScore = Integer.MAX_VALUE;
        for (EGLConfig config : configs) {
            int actual = attribute(egl, display, config, EGL10.EGL_SAMPLES);
            if (samples == 0 && attribute(egl, display, config, EGL10.EGL_SAMPLE_BUFFERS) != 0) continue;
            int score = (actual-samples)*1000
                + attribute(egl, display, config, EGL10.EGL_DEPTH_SIZE)*4
                + attribute(egl, display, config, EGL10.EGL_STENCIL_SIZE)*4
                + attribute(egl, display, config, EGL10.EGL_ALPHA_SIZE);
            if (actual >= samples && score < bestScore) { best = config; bestScore = score; }
        }
        return best;
    }

    private static int attribute(EGL10 egl, EGLDisplay display, EGLConfig config, int key) {
        int[] value = new int[1];
        return egl.eglGetConfigAttrib(display, config, key, value) ? value[0] : 0;
    }
}
