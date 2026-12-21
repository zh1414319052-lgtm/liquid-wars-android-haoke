// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

/** UI-only camera. Player intent supplies bounded look-ahead; the real army supplies travel. */
public final class WorldCamera {
 private static final float GARDEN_WIDE_WIDTH=560f,GARDEN_DETAIL_WIDTH=200f;
 public int width=800,height=480,id=-1,flip;
 public float left,bottom,viewWidth=800,viewHeight=480;
 public boolean overview=true,following=true;
 public boolean detail=false;
 /** Optional 2D classic-map zoom factor (1.0f = full map, 1.35f / 1.75f = zoomed tactical follow). */
 public float classicZoom=1.0f;
 private boolean spectatorMode;
 private final boolean[] touchProjection=new boolean[32];
 private final int[] touchOrder={-1,-1,-1,-1,-1};
 private final float[] touchNX=new float[32],touchNY=new float[32];
 private float aspect=2.2f,goalX,goalY,armyX,armyY,velocityX,velocityY;
 private boolean hasTarget;private long lastFrame;
 public boolean touching(){for(boolean held:touchProjection)if(held)return true;return false;}
 public boolean large(){return id==1001||width>800||height>480;}
 public boolean classicZoomed(){return !large()&&!spectatorMode&&classicZoom>1.01f;}
 private boolean activeCamera(){return large()||classicZoomed();}
 public void setClassicZoom(float zoom){
  float clamped=clamp(zoom,1.0f,2.0f);
  if(Math.abs(clamped-classicZoom)<0.005f)return;
  classicZoom=clamped;
  if(!large()){
   overview=spectatorMode||classicZoom<=1.01f;
   following=!overview;
   focus(armyX,armyY);
  }
 }
 private static float clamp(float v,float a,float b){return Math.max(a,Math.min(b,v));}
 private static float soft(float v,float zone){return Math.copySign(Math.max(0,Math.abs(v)-zone),v);}
 // A smooth shoulder keeps thumb tremor in the central36% of the view from panning.
 private static float lead(float v){float t=clamp((Math.abs(v)-.18f)/.26f,0,1);return Math.copySign(.14f*t*t*(3-2*t),v);}
 public void viewport(float ratio){if(ratio>0&&Math.abs(ratio-aspect)>.0001f){float x=left+viewWidth/2,y=bottom+viewHeight/2;aspect=ratio;focus(x,y);}}
 public void world(int w,int h,int map,int transform,boolean spectator,float x,float y){
  endTouch();width=w;height=h;id=map;flip=transform;spectatorMode=spectator;
  overview=(!large()&&!(classicZoom>1.01f&&!spectator))||spectator||(id==1001&&w<=800);
  following=true;detail=false;
  armyX=x;armyY=y;hasTarget=false;focus(x,y);
 }
 public void focus(float x,float y){goalX=x;goalY=y;resetSmoothing();place(x,y);}
 private void place(float x,float y){
  if(!large()){
   if(!classicZoomed()||overview){viewWidth=width;viewHeight=height;left=bottom=0;return;}
   viewWidth=width/classicZoom;
   viewHeight=height/classicZoom;
   left=clamp(x-viewWidth/2,0,width-viewWidth);
   bottom=clamp(y-viewHeight/2,0,height-viewHeight);
   return;
  }
  float followWidth=id==1001&&width>=3264?(detail?GARDEN_DETAIL_WIDTH:GARDEN_WIDE_WIDTH):
      id==1001&&width<=800?400:(detail?400:800);
  viewWidth=overview?Math.max(width,height*aspect):Math.min(followWidth,width);
  viewHeight=overview?Math.max(height,width/aspect):Math.min(height,viewWidth/aspect);
  left=overview?(width-viewWidth)/2:clamp(x-viewWidth/2,0,width-viewWidth);
  bottom=overview?(height-viewHeight)/2:clamp(y-viewHeight/2,0,height-viewHeight);
 }
 /** Read-only centroid from the existing shared snapshot, including while held or inspecting. */
 public void follow(float x,float y){if(Float.isFinite(x)&&Float.isFinite(y)){armyX=clamp(x,0,width-1);armyY=clamp(y,0,height-1);}}
 public void frame(long nanos){
  if(lastFrame==0){lastFrame=nanos;return;}
  float dt=(nanos-lastFrame)/1e9f;lastFrame=nanos;
  if(!activeCamera()||overview||!following||dt<=0){velocityX=velocityY=0;return;}
  // Lost frames never turn into catch-up jumps. Restart gently after lifecycle stalls.
  if(dt>.20f){velocityX=velocityY=0;return;}dt=Math.min(dt,.05f);
  float x=left+viewWidth/2,y=bottom+viewHeight/2;
  float lx=0,ly=0;
  if(touching()&&touchOrder[0]>=0){int p=touchOrder[0];lx=lead(touchNX[p]-.5f);ly=lead(.5f-touchNY[p]);}
  else if(hasTarget){lx=lead((goalX-armyX)/viewWidth);ly=lead((goalY-armyY)/viewHeight);}
  float wantedX=clamp(armyX+lx*viewWidth,viewWidth/2,width-viewWidth/2);
  float wantedY=clamp(armyY+ly*viewHeight,viewHeight/2,height-viewHeight/2);
  float ex=soft(wantedX-x,.025f*viewWidth),ey=soft(wantedY-y,.035f*viewHeight);
  float wantVX=ex/.32f,wantVY=ey/.32f;
  // Faster following is allowed only when real troops approach the view edge,
  // never because the finger has been held longer or the projected target is farther away.
  float reachableX=clamp(armyX,viewWidth/2,width-viewWidth/2),reachableY=clamp(armyY,viewHeight/2,height-viewHeight/2);
  float armyOffset=Math.max(Math.abs(reachableX-x)/viewWidth,Math.abs(reachableY-y)/viewHeight);
  float speed=viewWidth*(.12f+.10f*clamp((armyOffset-.22f)/.16f,0,1));
  float length=(float)Math.hypot(wantVX,wantVY);if(length>speed){wantVX*=speed/length;wantVY*=speed/length;}
  float dvx=wantVX-velocityX,dvy=wantVY-velocityY,dv=(float)Math.hypot(dvx,dvy);
  float accel=viewWidth*.60f*dt;if(dv>accel){dvx*=accel/dv;dvy*=accel/dv;}
  float nx=velocityX+dvx,ny=velocityY+dvy;
  float mx=(velocityX+nx)*.5f*dt,my=(velocityY+ny)*.5f*dt;
  // Do not overshoot the soft stable region or retain velocity against map boundaries.
  float rx=wantedX-x,ry=wantedY-y;
  if(mx*rx>0&&Math.abs(mx)>Math.abs(rx)){mx=rx;nx=0;}if(my*ry>0&&Math.abs(my)>Math.abs(ry)){my=ry;ny=0;}
  place(x+mx,y+my);velocityX=Math.abs(left+viewWidth/2-x-mx)>.01f?0:nx;velocityY=Math.abs(bottom+viewHeight/2-y-my)>.01f?0:ny;
 }
 public void touchTarget(float x,float y){
  if(!Float.isFinite(x)||!Float.isFinite(y))return;
  goalX=clamp(x,0,width-1);goalY=clamp(y,0,height-1);hasTarget=true;
  if(activeCamera()&&!overview)following=true;
 }
 public void followTarget(float x,float y){if(Float.isFinite(x)&&Float.isFinite(y)){goalX=clamp(x,0,width-1);goalY=clamp(y,0,height-1);hasTarget=true;}}
 /** Explicit discontinuities (teleport/rewind), not ordinary following. */
 public void relocate(float x,float y){endTouch();armyX=x;armyY=y;hasTarget=false;following=true;focus(x,y);}
 public void clearTarget(){endTouch();hasTarget=false;resetSmoothing();}
 public void beginTouch(){beginTouch(0);}
 public void beginTouch(int pointer){if(pointer>=0&&pointer<32)touchProjection[pointer]=true;}
 public void trackTouch(int slot,int pointer,float nx,float ny){if(slot<0||slot>=5||pointer<0||pointer>=32)return;touchOrder[slot]=pointer;touchNX[pointer]=clamp(nx,0,1);touchNY[pointer]=clamp(ny,0,1);}
 public void finishTouchTargets(int count){for(int k=count;k<5;k++)touchOrder[k]=-1;}
 public boolean fillTouchTargets(short[] xs,short[] ys){
  if(!activeCamera()||overview||!following||!touching()||touchOrder[0]<0)return false;boolean changed=false;
  for(int k=0;k<5;k++){int p=touchOrder[k];short x=p<0?(short)-1:mapX(touchNX[p],1),y=p<0?(short)-1:mapY(touchNY[p],1);changed|=xs[k]!=x||ys[k]!=y;xs[k]=x;ys[k]=y;}return changed;
 }
 public void endTouch(){java.util.Arrays.fill(touchProjection,false);java.util.Arrays.fill(touchOrder,-1);}
 public void endTouch(int pointer){if(pointer>=0&&pointer<32)touchProjection[pointer]=false;if(!touching())java.util.Arrays.fill(touchOrder,-1);}
 public short touchX(float px,float pixels){return mapX(px,pixels);}
 public short touchY(float py,float pixels){return mapY(py,pixels);}
 public short touchX(float px,float pixels,int pointer){return mapX(px,pixels);}
 public short touchY(float py,float pixels,int pointer){return mapY(py,pixels);}
 public void resetSmoothing(){lastFrame=0;velocityX=velocityY=0;}
 public void pan(float x,float y){endTouch();overview=false;following=false;focus(x,y);}
 /** Manual viewing scale only; default scales and authoritative coordinates stay unchanged. */
 public void detailToggle(){if(!large()||(id==1001&&width<3264))return;endTouch();float x=left+viewWidth/2,y=bottom+viewHeight/2;detail=!detail;overview=false;focus(x,y);}
 public void toggle(float x,float y){endTouch();if(overview||!following){overview=false;following=true;}else overview=true;hasTarget=false;focus(x,y);}
 /** Exclude the two margins of a fitted overview before mapX/mapY clamp. */
 public boolean onGround(float px,float py,float w,float h){
  if(!(px>=0&&py>=0&&px<w&&py<h))return false;
  float x=left+px*viewWidth/w,y=bottom+viewHeight-py*viewHeight/h;
  return x>=0&&x<width&&y>0&&y<=height;
 }
 public short mapX(float px,float pixels){return (short)clamp((int)(left+px*viewWidth/Math.max(1,pixels)),0,width-1);}
 public short mapY(float py,float pixels){return (short)clamp((int)Math.ceil(bottom+viewHeight-1-py*viewHeight/Math.max(1,pixels)),0,height-1);}
 public float screenX(float x,float pixels){return (x+.5f-left)/viewWidth*pixels;}
 public float screenY(float y,float pixels){return (bottom+viewHeight-.5f-y)/viewHeight*pixels;}
}
