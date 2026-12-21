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

package com.xenris.liquidwarsos.activities;

import android.content.Context;
import android.content.res.Configuration;
import android.content.res.Resources;
import android.os.LocaleList;

import androidx.appcompat.app.AppCompatActivity;

import java.util.Locale;

public abstract class LocalizedActivity extends AppCompatActivity {
    private static final java.util.concurrent.atomic.AtomicBoolean CRASH_GUARD = new java.util.concurrent.atomic.AtomicBoolean();
    static final String CRASH_FILE = "last_crash.txt";

    private static void installLocalCrashLog(Context ctx) {
        if (!CRASH_GUARD.compareAndSet(false, true) || ctx == null) return;
        final Context app = ctx.getApplicationContext();
        final Thread.UncaughtExceptionHandler prev = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler((thread, err) -> {
            try {
                java.io.StringWriter sw = new java.io.StringWriter();
                sw.append("Liquid Wars OS ").append(com.xenris.liquidwarsos.BuildConfig.VERSION_NAME)
                        .append(" (").append(String.valueOf(com.xenris.liquidwarsos.BuildConfig.VERSION_CODE)).append(")\n")
                        .append("Android ").append(android.os.Build.VERSION.RELEASE)
                        .append(" (API ").append(String.valueOf(android.os.Build.VERSION.SDK_INT)).append(") · ")
                        .append(android.os.Build.MANUFACTURER).append(' ').append(android.os.Build.MODEL).append("\n")
                        .append("Thread: ").append(thread == null ? "?" : thread.getName()).append("\n\n");
                if (err != null) err.printStackTrace(new java.io.PrintWriter(sw));
                String body = sw.toString();
                if (body.length() > 8192) body = body.substring(0, 8192);
                java.io.File out = new java.io.File(app.getFilesDir(), CRASH_FILE);
                try (java.io.FileOutputStream fos = new java.io.FileOutputStream(out)) {
                    fos.write(body.getBytes(java.nio.charset.StandardCharsets.UTF_8));
                }
            } catch (Throwable ignored) {}
            if (prev != null) prev.uncaughtException(thread, err);
        });
    }

    @Override protected void onCreate(android.os.Bundle state) {
        installLocalCrashLog(this);
        super.onCreate(state);
        try { getWindow().setBackgroundDrawableResource(com.xenris.liquidwarsos.R.drawable.ui_backdrop); } catch (Throwable ignored) {}
        if (android.os.Build.VERSION.SDK_INT >= 28) {
            try {
                android.view.WindowManager.LayoutParams p=getWindow().getAttributes();
                p.layoutInDisplayCutoutMode=android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
                getWindow().setAttributes(p);
            } catch (Throwable ignored) {}
        }
    }

    /** Menus paint behind the camera cutout; interactive content stays inside it.
     * The battlefield keeps its existing GameWindow/GL coordinate ownership. */
    @Override public void onContentChanged() {
        super.onContentChanged();
        android.view.ViewGroup content=findViewById(android.R.id.content);
        if(content==null||content.getChildCount()==0||findViewById(com.xenris.liquidwarsos.R.id.mySurfaceView)!=null)return;
        android.view.View root=content.getChildAt(0);
        final int l=root.getPaddingLeft(),t=root.getPaddingTop(),r=root.getPaddingRight(),b=root.getPaddingBottom();
        root.setFitsSystemWindows(false);
        try {
            androidx.core.view.WindowCompat.setDecorFitsSystemWindows(getWindow(),false);
            androidx.core.view.ViewCompat.setOnApplyWindowInsetsListener(root,(view,insets)->{
                androidx.core.graphics.Insets safe=insets.getInsets(androidx.core.view.WindowInsetsCompat.Type.systemBars()|androidx.core.view.WindowInsetsCompat.Type.displayCutout()|androidx.core.view.WindowInsetsCompat.Type.ime());
                view.setPadding(l+safe.left,t+safe.top,r+safe.right,b+safe.bottom);
                return insets;
            });
            if (androidx.core.view.ViewCompat.isAttachedToWindow(root)) {
                androidx.core.view.ViewCompat.requestApplyInsets(root);
            } else {
                root.post(() -> { try { androidx.core.view.ViewCompat.requestApplyInsets(root); } catch (Throwable ignored) {} });
            }
        } catch (Throwable ignored) {}
    }
    /** Menu-only back affordance; existing activity lifecycle owns connection cleanup. */
    public void uiBack(android.view.View view) {
        finish();
    }
    public void modelSettings(android.view.View view){startActivity(new android.content.Intent(this,ModelSettingsActivity.class));}

    static Locale uiLocale(LocaleList systemLocales) {
        return !systemLocales.isEmpty() && "zh".equals(systemLocales.get(0).getLanguage())
                ? Locale.SIMPLIFIED_CHINESE : Locale.ENGLISH;
    }

    @Override
    protected void attachBaseContext(Context base) {
        Configuration language = (base != null && base.getResources() != null)
                ? new Configuration(base.getResources().getConfiguration())
                : new Configuration();
        com.xenris.liquidwarsos.BattleText.configure(Resources.getSystem().getConfiguration().getLocales());
        language.setLocale(uiLocale(Resources.getSystem().getConfiguration().getLocales()));
        super.attachBaseContext(base != null ? base.createConfigurationContext(language) : null);
    }
}
