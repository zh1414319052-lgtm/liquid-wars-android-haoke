// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;
import android.graphics.RectF;
/** Shared logical geometry for the 2D large-map and 3D expedition HUDs. */
final class BattleHudLayout {
 static final float TOP_Y = 5f, TOP_H = 20f;
 static float unit(float width,float height){return Math.min(width/960f,height/440f);}
 static float utilityX(float width,int index){return width-304+(index==0?0:index==1?47:92);}
 static RectF mini(float width,int worldW,int worldH){return new RectF(width-158,TOP_Y,width-8,TOP_Y+150f*worldH/worldW);}
 static RectF expanded(float width,float height,int worldW,int worldH){float mh=height-150,mw=mh*worldW/worldH;if(mw>width-110){mw=width-110;mh=mw*worldH/worldW;}return new RectF((width-mw)/2,58+(height-150-mh)/2,(width+mw)/2,58+(height-150+mh)/2);}
 static int scaleAlpha(int argb,float factor){int a=Math.max(0,Math.min(255,Math.round(((argb>>>24)&0xff)*factor)));return (argb&0x00ffffff)|(a<<24);}
 private BattleHudLayout(){}
}
