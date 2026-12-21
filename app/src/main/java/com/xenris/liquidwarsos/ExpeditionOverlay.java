// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;
import android.app.*;import android.content.*;import android.graphics.*;import android.util.AttributeSet;import android.view.*;import android.widget.*;
/** UI consumes filtered authority facts; never awards items or predicts purchases. Noto Sans SC / OFL. */
public final class ExpeditionOverlay extends View {
 private final LargeMapHud largeHud=new LargeMapHud(this);private final Paint p=new Paint(3);private final ActiveSlots slots;private final BlackHoleVisual blackHole;private final Bitmap[] icons=new Bitmap[11];private Bitmap terrain;
 private ExpeditionSnapshot snap;private int[] sight,modesSnap;private long readAt,noticeUntil;private int serial,ack,teleports=-1,aim=-1,modal,tab,lastKingEvent,fogVersion=-1;private String notice="";
 private Bitmap fogBmp;private final int[] fogPixels=new int[128*80];
 private int audioTime=-1,audioCoins,audioHoleUntil,audioEvapReady;private final int[] audioStock=new int[ActiveSlots.COUNT],audioReady=new int[2];
 private float unit=1,w=960,h=440,mapZoom=1,mapDX,mapDY,downX,downY,lastX,lastY,pinch;private int hit=-1;private boolean moved;
 private final String[] names={com.xenris.liquidwarsos.BattleText.t("冻结","Freeze"),com.xenris.liquidwarsos.BattleText.t("净化","Cleanse"),BattleText.t("黑洞","Black hole"),BattleText.t("半数蒸发","Half Evaporate")};
 private final String[] errors={com.xenris.liquidwarsos.BattleText.t("已生效","Activated"),com.xenris.liquidwarsos.BattleText.t("背包里没有该道具","This item is not in your inventory"),com.xenris.liquidwarsos.BattleText.t("道具冷却中","Item is cooling down"),com.xenris.liquidwarsos.BattleText.t("目标不可用","Target unavailable"),com.xenris.liquidwarsos.BattleText.t("超出施放距离或视野","Target is out of range or sight"),com.xenris.liquidwarsos.BattleText.t("目标受保护或区域禁止施放","Target is protected or this area blocks casting"),com.xenris.liquidwarsos.BattleText.t("落点无法容纳整支分队","The destination cannot fit the entire squad"),com.xenris.liquidwarsos.BattleText.t("金币不足","Not enough coins"),com.xenris.liquidwarsos.BattleText.t("已达最高等级","Maximum level reached"),com.xenris.liquidwarsos.BattleText.t("对局已结束或军团已淘汰","Match ended or your army was eliminated"),com.xenris.liquidwarsos.BattleText.t("命令已处理","Command already handled")};
 public ExpeditionOverlay(Context c,AttributeSet a){super(c,a);slots=new ActiveSlots(c);blackHole=new BlackHoleVisual(c);p.setTypeface(Typeface.createFromAsset(c.getAssets(),"fonts/NotoSansSC-Intro.ttf"));p.setFontVariationSettings("'wght' 600");String[] assets={"freeze","cleanse","teleport","anchor","devour","fortify","death","life","coin","shoes","armor"};for(int i=0;i<assets.length;i++)try(java.io.InputStream in=c.getAssets().open("expedition/"+assets[i]+".png")){icons[i]=BitmapFactory.decodeStream(in);}catch(java.io.IOException ignored){}try(java.io.InputStream in=c.getAssets().open("garden3d/arena-image.png")){BitmapFactory.Options o=new BitmapFactory.Options();o.inSampleSize=2;terrain=BitmapFactory.decodeStream(in,null,o);}catch(java.io.IOException ignored){}setContentDescription(com.xenris.liquidwarsos.BattleText.t("远征背包与战术地图","Expedition inventory and tactical map"));}
 private MyGLSurfaceView surface(){return ((View)getParent()).findViewById(R.id.mySurfaceView);}
 private TacticalOverlay orders(){return ((View)getParent()).findViewById(R.id.tactical_overlay);}
 private ItemOverlay old(){return ((View)getParent()).findViewById(R.id.item_overlay);}
 boolean modalOpen(){return modal!=0||largeHud.expanded();}
 boolean isAiming(){return active()&&aim>=0;}
 boolean canUseActiveSlot(){return active()&&snap!=null&&snap.count(StaticBits.team)>0;}
 float hudAlpha(){View parent=(View)getParent();boolean touching=parent instanceof BattleTouchLayout&&((BattleTouchLayout)parent).isBattleTouching();if(!touching&&parent!=null){TacticalOverlay to=orders();if(to!=null&&to.isBattleActive())touching=true;}return (touching&&BattleVisualPrefs.isHudAutoFade(getContext()))?0.26f:1f;}
 int hitUsableActiveSlot(float x,float y){if(!active())return largeHud.hitUsableActiveSlot(x,y);if(!canUseActiveSlot()||modal!=0)return -1;layout();return slots.hitUsable(x/unit,y/unit,w,h);}
 boolean isHudControl(float x,float y){if(!active())return largeHud.isHudControl(x,y);layout();x/=unit;y/=unit;return modal!=0||aim>=0||topTarget(x,y)>=0||mini().contains(x,y)||(x>w-110&&x<w-6&&y>h-68&&y<h-48)||(snap!=null&&snap.raw[snap.seat(StaticBits.team)+39]>0&&Math.abs(x-w/2)<115&&y>h-90&&y<h-64);}
 private boolean active(){return GardenSession.expeditionSeats>0;}
 private int origin=-1,originAt=-1;
 private void readHole(){
  if(snap.holeUntil<=snap.time)origin=originAt=-1;
  else if(origin<0||originAt!=snap.holeStart){
   originAt=snap.holeStart;
   origin=NativeInterface.blackHolePoint(originAt);
  }
  ItemOverlay controls=old();
  if(controls!=null&&controls.placingHole()&&!holeReady())controls.cancelHole();
 }
 boolean holeReady(){
  return canUseActiveSlot()&&snap.holeStock>0&&snap.holeUntil<=snap.time&&slots.frozen<=0;
 }
 void placeHole(int x,int y){
  if(holeReady())send(102,x,y);
 }
 private void layout(){unit=BattleHudLayout.unit(getWidth(),getHeight());w=getWidth()/unit;h=getHeight()/unit;}
 void frame(long nanos){if(!active()){if(largeHud.active())invalidate();return;}long now=nanos/1000000;if(now-readAt>=70){readAt=now;int[] d=NativeInterface.expeditionSnapshot();if(d!=null&&d.length>11){snap=new ExpeditionSnapshot(d);observeSound();slots.expedition(snap,StaticBits.team);readHole();sight=NativeInterface.minimapSnapshot(false);modesSnap=NativeInterface.modesSnapshot();syncModesHud();int a=snap.seat(StaticBits.team);serial=Math.max(serial,d[a+7]);if(d[a+7]>ack){ack=d[a+7];note(errors[Math.max(0,Math.min(errors.length-1,d[a+8]))]);}OperationsSnapshot ops=orders().facts();if(ops!=null){long x=0,y=0,n=0;int[] selected=orders().selectedPosition();for(int g=0;g<3;g++){int b=ops.group(StaticBits.team,g),count=ops.raw[b];x+=(long)ops.raw[b+1]*count;y+=(long)ops.raw[b+2]*count;n+=count;}if(n>0){float xx=selected==null?x/(float)n:selected[0],yy=selected==null?y/(float)n:selected[1];surface().camera.follow(xx,yy);if(teleports>=0&&teleports!=d[a+9]){old().resetControl();surface().camera.relocate(xx,yy);}teleports=d[a+9];}}}}
  surface().camera.frame(nanos);surface().refreshHeldTargets(old());surface().applyCamera();invalidate();}
 private void syncModesHud(){
  if(modesSnap==null||modesSnap.length<20||modesSnap[0]!=TacticalModes.MAGIC)return;
  int ev=modesSnap[12];
  if(ev>0&&ev!=lastKingEvent){
   lastKingEvent=ev;
   int winner=modesSnap[14],flipped=modesSnap[17];
   String msg=winner==StaticBits.team
    ?BattleText.t("擒王成功！收编敌军 +"+flipped+" 颗","King Captured! Absorbed +"+flipped+" units")
    :BattleText.t("席位 "+(winner+1)+" 擒王成功！收编 +"+flipped+" 颗","Seat "+(winner+1)+" captured a King! +"+flipped);
   note(msg);
   surface().audio().play(AudioEvents.ITEM);
  }
  if((modesSnap[1]&TacticalModes.FLAG_FOG)!=0){
   byte[] raw=NativeInterface.godotFog(fogVersion);
   if(raw!=null&&raw.length==4+128*80){
    fogVersion=(raw[0]&255)|((raw[1]&255)<<8)|((raw[2]&255)<<16)|((raw[3]&255)<<24);
    for(int y=0;y<80;y++){
     int dstRow=(79-y)*128,srcRow=4+y*128;
     for(int x=0;x<128;x++){
      int v=raw[srcRow+x]&255;
      int alpha=v>=220?0:v>=95?Math.round((220-v)*0.84f):Math.min(185,Math.round(105+(95-v)*1.35f));
      fogPixels[dstRow+x]=(alpha<<24)|0x000e1c22;
     }
    }
    if(fogBmp==null)fogBmp=Bitmap.createBitmap(128,80,Bitmap.Config.ARGB_8888);
    fogBmp.setPixels(fogPixels,0,128,0,0,128,80);
   }
  }
 }
 private void observeSound(){int a=snap.seat(StaticBits.team);boolean baseline=audioTime<0||snap.time<audioTime;int cue=-1;if(!baseline){if(snap.raw[a+4]>audioCoins||snap.holeStock>audioStock[2]||snap.evapStock>audioStock[3]||snap.holeUntil>audioHoleUntil||snap.evapReady>audioEvapReady)cue=AudioEvents.ITEM;for(int k=0;k<2;k++)if(snap.raw[a+11+k]>audioStock[k]||snap.raw[a+19+k]>audioReady[k])cue=AudioEvents.ITEM;if(snap.raw[a+7]>ack&&snap.raw[a+8]!=0)cue=AudioEvents.ALERT;}audioTime=snap.time;audioCoins=snap.raw[a+4];audioStock[2]=snap.holeStock;audioStock[3]=snap.evapStock;audioHoleUntil=snap.holeUntil;audioEvapReady=snap.evapReady;for(int k=0;k<2;k++){audioStock[k]=snap.raw[a+11+k];audioReady[k]=snap.raw[a+19+k];}if(cue>=0)surface().audio().play(cue);}
 private void note(String s){notice=s;noticeUntil=android.os.SystemClock.uptimeMillis()+3500;invalidate();}
 public void reset(){origin=originAt=-1;largeHud.reset();audioTime=-1;snap=null;sight=null;modesSnap=null;lastKingEvent=0;fogVersion=-1;readAt=0;serial=ack=0;teleports=-1;aim=-1;modal=tab=0;hit=-1;mapZoom=1;mapDX=mapDY=0;}
 private void zone(Canvas c,int x,int y,int radius,int color){MyGLSurfaceView v=surface();float xx=(v.getLeft()+v.camera.screenX(x,v.getWidth()))/unit,yy=(v.getTop()+v.camera.screenY(y,v.getHeight()))/unit,r=radius*v.getWidth()/v.camera.viewWidth/unit;p.setStyle(Paint.Style.FILL);p.setColor((color&0xffffff)|0x16000000);c.drawCircle(xx,yy,r,p);p.setStyle(Paint.Style.STROKE);p.setColor((color&0xffffff)|0xa0000000);p.setStrokeWidth(1.1f);c.drawCircle(xx,yy,r,p);p.setStyle(Paint.Style.FILL);}
 private void box(Canvas c,float x,float y,float width,float height,int color){p.setStyle(Paint.Style.FILL);p.setColor(color);c.drawRoundRect(x,y,x+width,y+height,6,6,p);}
 private void hudBox(Canvas c,float x,float y,float width,float height,int fill,float ha){box(c,x,y,width,height,BattleHudLayout.scaleAlpha(fill,ha));p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(0.8f);p.setColor(BattleHudLayout.scaleAlpha(0x3a2e5a68,ha));c.drawRoundRect(x,y,x+width,y+height,6,6,p);p.setStyle(Paint.Style.FILL);}
 private void text(Canvas c,String s,float x,float y,float size,int color){p.setStyle(Paint.Style.FILL);p.setColor(color);p.setTextSize(size);p.setTextAlign(Paint.Align.CENTER);c.drawText(s,x,y,p);}
 private void hudText(Canvas c,String s,float x,float y,float size,int color,float ha){p.setShadowLayer(0.9f,0,0.5f,BattleHudLayout.scaleAlpha(0x88000000,ha));text(c,s,x,y,size,BattleHudLayout.scaleAlpha(color,ha));p.clearShadowLayer();}
 private void icon(Canvas c,int i,float x,float y,float size,int alpha){if(icons[i]==null)return;p.setColor(Color.WHITE);p.setAlpha(alpha);c.drawBitmap(icons[i],null,new RectF(x-size/2,y-size/2,x+size/2,y+size/2),p);p.setAlpha(255);}
 private RectF mini(){return BattleHudLayout.mini(w,surface().camera.width,surface().camera.height);}
 // Keep rendering and touch interception aligned when moving the utility row.
 private float utilityX(int index){return BattleHudLayout.utilityX(w,index);}
 private RectF mapBox(){float mh=h-134,mw=mh*surface().camera.width/surface().camera.height;return new RectF(w/2-mw/2,56,w/2+mw/2,56+mh);}
 private RectF mapImage(RectF frame,boolean expanded){float z=expanded?mapZoom:1,cx=frame.centerX()+(expanded?mapDX:0),cy=frame.centerY()+(expanded?mapDY:0);return new RectF(cx-frame.width()*z/2,cy-frame.height()*z/2,cx+frame.width()*z/2,cy+frame.height()*z/2);}
 private float mx(int x,RectF r){return r.left+x*r.width()/surface().camera.width;}
 private float my(int y,RectF r){return r.top+(surface().camera.height-1-y)*r.height()/surface().camera.height;}
 private int[] atMap(float x,float y,RectF r){return new int[]{Math.round((x-r.left)*surface().camera.width/r.width()),Math.round(surface().camera.height-1-(y-r.top)*surface().camera.height/r.height())};}
 private void marker(Canvas c,RectF r,int x,int y,int team,float radius,String label){float xx=mx(x,r),yy=my(y,r);p.setStyle(Paint.Style.FILL);p.setColor(0xff193238);c.drawCircle(xx,yy,radius+1.5f,p);p.setColor(TeamPalette.color(team));c.drawCircle(xx,yy,radius,p);if(label!=null)text(c,label,xx,yy+3,8,Color.WHITE);}
 private final double[] mapSumX=new double[10],mapSumY=new double[10],mapWeight=new double[10],mapNearest=new double[10];
 private final int[] mapAnchor=new int[10];
 private void drawEnemySight(Canvas c,RectF r,boolean expanded,int own){
  if(snap.recon!=own||sight==null||sight.length<5)return;
  java.util.Arrays.fill(mapSumX,0);java.util.Arrays.fill(mapSumY,0);java.util.Arrays.fill(mapWeight,0);java.util.Arrays.fill(mapNearest,Double.MAX_VALUE);java.util.Arrays.fill(mapAnchor,-1);
  // Preserve every visible distribution sample; label each army once rather
  // than placing an outlined numbered badge on every 32-cell sample.
  for(int i=0;i<sight[4];i++){int b=5+i*4;if(b+3>=sight.length)break;int t=sight[b],n=sight[b+3];if(t<0||t>=10||t==own||n<=0)continue;
   mapSumX[t]+=(double)sight[b+1]*n;mapSumY[t]+=(double)sight[b+2]*n;mapWeight[t]+=n;
   p.setColor(TeamPalette.color(t));p.setStyle(Paint.Style.FILL);c.drawCircle(mx(sight[b+1],r),my(sight[b+2],r),expanded?2.2f:1.2f,p);
  }
  // Anchor the badge to a received sample, never an invented point in a wall
  // or a hidden full-army centre. Visibility remains server/native filtered.
  for(int i=0;i<sight[4];i++){int b=5+i*4;if(b+3>=sight.length)break;int t=sight[b];if(t<0||t>=10||t==own||mapWeight[t]==0)continue;double dx=sight[b+1]-mapSumX[t]/mapWeight[t],dy=sight[b+2]-mapSumY[t]/mapWeight[t],d=dx*dx+dy*dy;if(d<mapNearest[t]){mapNearest[t]=d;mapAnchor[t]=b;}}
  for(int t=0;t<10;t++){int b=mapAnchor[t];if(b>=0)marker(c,r,sight[b+1],sight[b+2],t,expanded?5:2.3f,expanded?""+(t+1):null);}
 }
 private void resourceMark(Canvas c,int kind,float x,float y,float radius){
  p.setStyle(Paint.Style.FILL);p.setColor(0xdd193238);c.drawCircle(x,y,radius+1.2f,p);p.setColor(kind==2?0xffffca54:kind==0?0xff77ddff:kind==1?0xffffe5b0:kind==5?0xffff7a88:0xfff4f5e4);p.setStrokeWidth(1.4f);
  if(kind==2){c.drawCircle(x,y,radius,p);p.setColor(0xff92712b);c.drawLine(x,y-radius*.6f,x,y+radius*.6f,p);}
  else if(kind==0){for(int a=0;a<3;a++){double t=a*Math.PI/3;c.drawLine(x-(float)Math.cos(t)*radius,y-(float)Math.sin(t)*radius,x+(float)Math.cos(t)*radius,y+(float)Math.sin(t)*radius,p);}}
  else if(kind==1||kind==5){Path q=new Path();q.moveTo(x,y-radius);q.lineTo(x+radius,y);q.lineTo(x,y+radius);q.lineTo(x-radius,y);q.close();c.drawPath(q,p);}
  else if(kind==4)slots.holeMarker(c,x,y,radius);else c.drawRect(x-radius*.8f,y-radius*.8f,x+radius*.8f,y+radius*.8f,p);
 }
 private void resourceDetails(float x,float y){RectF r=mapImage(mapBox(),true);String[] auto=getResources().getStringArray(R.array.item_names);java.util.LinkedHashMap<String,Integer> counts=new java.util.LinkedHashMap<>();for(int i=0;i<snap.loot;i++){int b=snap.lootBase+i*5,k=snap.raw[b+1];if(Math.hypot(mx(snap.raw[b+2],r)-x,my(snap.raw[b+3],r)-y)>22)continue;String name=k==2?com.xenris.liquidwarsos.BattleText.t("金币","Coins"):k<2?names[k]:k==ExpeditionSnapshot.BLACK_HOLE_LOOT?names[2]:k==ExpeditionSnapshot.EVAPORATE_LOOT?names[3]:(k-3<auto.length?auto[k-3]:com.xenris.liquidwarsos.BattleText.t("自动道具","Auto item"));counts.put(name,counts.containsKey(name)?counts.get(name)+1:1);}if(!counts.isEmpty()){StringBuilder message=new StringBuilder();for(java.util.Map.Entry<String,Integer> e:counts.entrySet())message.append(e.getKey()).append(" × ").append(e.getValue()).append("  ");note(message.toString());}}
 private void drawMap(Canvas c,RectF frame,boolean expanded){float mapHa=expanded?1f:(hudAlpha()<0.9f?0.45f:0.80f);RectF r=mapImage(frame,expanded);box(c,frame.left-2.5f,frame.top-2.5f,frame.width()+5,frame.height()+5,BattleHudLayout.scaleAlpha(expanded?0xf0193035:0x82162c34,mapHa));c.save();c.clipRect(frame);p.setColor(Color.WHITE);if(terrain!=null){p.setAlpha(Math.round(255*mapHa));c.drawBitmap(terrain,null,r,p);p.setAlpha(255);}
  int own=StaticBits.team,a=snap.seat(own);
  if(fogBmp!=null&&modesSnap!=null&&modesSnap.length>=20&&(modesSnap[1]&TacticalModes.FLAG_FOG)!=0&&snap.recon!=own){
   p.setColor(Color.WHITE);c.drawBitmap(fogBmp,null,r,p);
  }
  p.setColor((TeamPalette.color(own)&0xffffff)|0x55000000);c.drawCircle(mx(snap.raw[a+2],r),my(snap.raw[a+3],r),42*r.width()/surface().camera.width,p);
  // Public resources are sampled once. Dense markers aggregate by screen cell.
  java.util.LinkedHashMap<Long,float[]> clusters=new java.util.LinkedHashMap<>();float cell=expanded?18:10;
  for(int i=0;i<snap.loot;i++){int b=snap.lootBase+i*5,k=snap.raw[b+1],category=k<3?k:k==ExpeditionSnapshot.BLACK_HOLE_LOOT?4:k==ExpeditionSnapshot.EVAPORATE_LOOT?5:3;float x=mx(snap.raw[b+2],r),y=my(snap.raw[b+3],r);long key=((long)Math.floor(x/cell)<<32)^((long)Math.floor(y/cell)&0xffffffffL);float[] v=clusters.get(key);if(v==null){v=new float[9];clusters.put(key,v);}v[0]+=x;v[1]+=y;v[2]++;v[3+category]++;}
  for(float[] v:clusters.values()){float x=v[0]/v[2],y=v[1]/v[2];int kinds=0;for(int k=0;k<6;k++)if(v[3+k]>0)kinds++;int j=0;for(int k=0;k<6;k++)if(v[3+k]>0){float dx=(j++-(kinds-1)/2f)*(expanded?10:5);resourceMark(c,k,x+dx,y,expanded?5:3);}if(v[2]>1)text(c,""+(int)v[2],x+(expanded?10:6),y-4,expanded?9:7,0xff142d36);}

  OperationsSnapshot ops=orders().facts();if(ops!=null){for(int i=0;i<ops.sites();i++){int b=ops.site(i);float x=mx(ops.raw[b],r),y=my(ops.raw[b+1],r);box(c,x-7,y-7,14,14,0xff183138);text(c,i==0?"+":"▲",x,y+4,12,ops.raw[b+2]<0?0xfff3dfa0:TeamPalette.color(ops.raw[b+2]));}for(int g=0;g<3;g++){int b=ops.group(own,g);if(ops.raw[b]>0)marker(c,r,ops.raw[b+1],ops.raw[b+2],own,expanded?6:3.5f,expanded?""+(char)('A'+g):null);if(expanded&&ops.raw[b]>0&&ops.raw[b+3]!=0){p.setStyle(Paint.Style.STROKE);p.setColor(TeamPalette.color(own));p.setStrokeWidth(1);float px=mx(ops.raw[b+1],r),py=my(ops.raw[b+2],r);for(int k=ops.raw[b+6];k<ops.raw[b+7];k++){float nx=mx(ops.raw[b+8+k*2],r),ny=my(ops.raw[b+9+k*2],r);c.drawLine(px,py,nx,ny,p);px=nx;py=ny;}p.setStyle(Paint.Style.FILL);}}}
  drawEnemySight(c,r,expanded,own);
  if(modesSnap!=null&&modesSnap.length>=20&&modesSnap[0]==TacticalModes.MAGIC){
   if(modesSnap[6]>0){
    float sx=mx(modesSnap[7],r),sy=my(modesSnap[8],r),sr=modesSnap[9]*r.width()/surface().camera.width;
    p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(expanded?1.8f:1.2f);
    p.setColor(modesSnap[6]==1?0xaa92e0b4:0xeeff6b57);
    c.drawCircle(sx,sy,sr,p);p.setStyle(Paint.Style.FILL);
   }
   if((modesSnap[1]&TacticalModes.FLAG_KING)!=0){
    int tc=modesSnap[2];
    for(int t=0;t<tc;t++){
     int base=20+t*6;if(base+5>=modesSnap.length||modesSnap[base+1]==0)continue;
     float kx=mx(modesSnap[base+2],r),ky=my(modesSnap[base+3],r),kr=expanded?5.5f:3.2f;
     p.setStyle(Paint.Style.FILL);p.setColor(t==own?0xffffdc58:0xffff8a4c);
     Path diamond=new Path();diamond.moveTo(kx,ky-kr);diamond.lineTo(kx+kr,ky);diamond.lineTo(kx,ky+kr);diamond.lineTo(kx-kr,ky);diamond.close();c.drawPath(diamond,p);
    }
   }
  }
  if(snap.holeUntil>snap.time&&origin>=0)slots.holeMarker(c,mx(origin>>>16,r),my(origin&65535,r),expanded?8:6);
  WorldCamera cam=surface().camera;p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1);p.setColor(0xdde9f4eb);c.drawRect(mx((int)cam.left,r),my((int)(cam.bottom+cam.viewHeight),r),mx((int)(cam.left+cam.viewWidth),r),my((int)cam.bottom,r),p);p.setStyle(Paint.Style.FILL);c.restore();}
 @Override protected void onDraw(Canvas c){
  ItemOverlay picker=old();
  if(picker!=null&&picker.placingHole()){
   if(active())picker.drawHoleSelection(c);
   return;
  }
  if(!active()){largeHud.draw(c);return;}if(snap==null)return;View intro=((View)getParent()).findViewById(R.id.match_intro);if(intro!=null&&intro.getVisibility()==VISIBLE)return;layout();c.save();c.scale(unit,unit);int own=StaticBits.team,a=snap.seat(own);WorldCamera cam=surface().camera;
  drawBlackHole(c,cam);
  if(snap.count(own)>0)zone(c,snap.raw[a+2],snap.raw[a+3],42,TeamPalette.color(own));
  else if(modal==0){box(c,w/2-160,67,320,34,0xe420343b);text(c,com.xenris.liquidwarsos.BattleText.t("已淘汰 · 等待最终排名 / 返回退出","Eliminated · Awaiting final ranking / Back to exit"),w/2,90,14,0xffe8dbbc);}
  for(int i=0;i<snap.anchors;i++){int b=snap.anchorBase+i*4;zone(c,snap.raw[b+1],snap.raw[b+2],48,0xffc5a2ed);}
  for(int i=0;i<snap.chills;i++){int b=snap.chillBase+i*4;zone(c,snap.raw[b+1],snap.raw[b+2],38,0xff84d9f3);}
  float ha=hudAlpha();float ty=BattleHudLayout.TOP_Y,th=BattleHudLayout.TOP_H,tm=ty+th*0.5f+2.8f;
  hudBox(c,6,ty,104,th,0x3a0e2028,ha);hudText(c,com.xenris.liquidwarsos.BattleText.t("远征 · ","Exp · ")+snap.count(own)+com.xenris.liquidwarsos.BattleText.t("颗",""),58,tm,8.5f,0xcce6f0e5,ha);
  hudBox(c,114,ty,40,th,0x3a0e2028,ha);hudText(c,cam.overview||!cam.following?com.xenris.liquidwarsos.BattleText.t("跟随","Follow"):com.xenris.liquidwarsos.BattleText.t("全图","Map"),134,tm,8.5f,0xc8b6e7d5,ha);
  hudBox(c,158,ty,40,th,0x3a0e2028,ha);hudText(c,cam.detail?com.xenris.liquidwarsos.BattleText.t("远景","Far"):com.xenris.liquidwarsos.BattleText.t("近景","Near"),178,tm,8.5f,0xc8b6e7d5,ha);
  hudBox(c,utilityX(0),ty,43,th,0x3a0e2028,ha);hudText(c,surface().audio().enabled()?com.xenris.liquidwarsos.BattleText.t("声音开","Sound"):com.xenris.liquidwarsos.BattleText.t("静音","Mute"),utilityX(0)+21.5f,tm,8.0f,0xc8b6e7d5,ha);
  hudBox(c,utilityX(1),ty,41,th,0x3a0e2028,ha);hudText(c,com.xenris.liquidwarsos.BattleText.t("帧率","FPS"),utilityX(1)+20.5f,tm,8.5f,0xc8b6e7d5,ha);
  hudBox(c,utilityX(2),ty,41,th,0x3a0e2028,ha);hudText(c,com.xenris.liquidwarsos.BattleText.t("玩法","Guide"),utilityX(2)+20.5f,tm,8.5f,0xcce8dfbd,ha);
  hudBox(c,w/2-76,ty,152,25,0x38162a30,ha);String recon=snap.recon<0?com.xenris.liquidwarsos.BattleText.t("侦察空档","No scout"):snap.recon==own?com.xenris.liquidwarsos.BattleText.t("你的侦察回合","Your scouting"):com.xenris.liquidwarsos.BattleText.t("席位 ","Seat ")+(snap.recon+1)+com.xenris.liquidwarsos.BattleText.t(" 侦察"," scout");hudText(c,recon+" · "+(snap.reconRemaining+999)/1000+com.xenris.liquidwarsos.BattleText.t("秒","s"),w/2,ty+10.5f,8.0f,0xcce9edcf,ha);hudText(c,com.xenris.liquidwarsos.BattleText.t("剩余 ","Left ")+Math.max(0,(snap.duration-snap.time)/60000)+":"+String.format(java.util.Locale.ROOT,"%02d",Math.max(0,(snap.duration-snap.time)/1000)%60),w/2,ty+20.5f,7.5f,0xc0d8e6d8,ha);
  if(modal==0&&modesSnap!=null&&modesSnap.length>=20&&modesSnap[0]==TacticalModes.MAGIC){
   float chipX=6,chipY=ty+th+3;
   int ownBase=20+own*6;
   if((modesSnap[1]&TacticalModes.FLAG_GENE)!=0&&ownBase<modesSnap.length&&modesSnap[ownBase]>0){
    int g=modesSnap[ownBase];String gt=BattleText.t("基因 · ","Gene · ")+TacticalModes.geneName(g);
    p.setTextSize(7.8f);float gw=p.measureText(gt)+11;
    hudBox(c,chipX,chipY,gw,15.5f,0x3a10242a,ha);hudText(c,gt,chipX+gw/2,chipY+10.6f,7.8f,(TacticalModes.geneColor(g)&0xffffff)|0xcc000000,ha);
    chipX+=gw+4;
   }
   if(modesSnap[6]>0){
    String st=modesSnap[6]==1
     ?BattleText.t("安全圈预告 · ","Storm in ")+((modesSnap[11]+999)/1000)+BattleText.t("秒","s")
     :BattleText.t("风暴收缩中 · R","Storm R")+modesSnap[9];
    p.setTextSize(7.8f);float sw=p.measureText(st)+11;
    hudBox(c,chipX,chipY,sw,15.5f,modesSnap[6]==1?0x3a10242a:0x4e4a1c22,ha);
    hudText(c,st,chipX+sw/2,chipY+10.6f,7.8f,modesSnap[6]==1?0xcca8e6c1:0xdcffb2a3,ha);
   }
  }
  if(modal==0){drawMap(c,mini(),false);hudText(c,com.xenris.liquidwarsos.BattleText.t("点击展开 · 战术地图","Tap to expand map"),mini().centerX(),mini().bottom+11,7.8f,0xbce5efdf,ha);
  float bx=w-110,by=h-68;hudBox(c,bx,by,104,20,0x48183036,ha);hudText(c,com.xenris.liquidwarsos.BattleText.t("金币 ","Coins ")+snap.raw[a+4]+com.xenris.liquidwarsos.BattleText.t(" · 装备"," · Gear"),bx+52,by+13,8.5f,0xd8ead89e,ha);
  if(snap.count(own)>0)slots.draw(c,w,h,ha);}
  int pending=snap.raw[a+39];if(pending>0){hudBox(c,w/2-115,h-90,230,24,0x64183036,ha);hudText(c,pending==3?com.xenris.liquidwarsos.BattleText.t("传送已拾取 · 点此选落点","Teleport · Choose destination"):com.xenris.liquidwarsos.BattleText.t("自动道具已拾取 · 点此选敌军","Item · Choose an enemy"),w/2,h-74.5f,9.5f,0xdce8e1c3,ha);}
  if(aim==3)text(c,com.xenris.liquidwarsos.BattleText.t("点击合法陆地传送 · 返回取消选择","Tap valid land to teleport · Back to cancel"),w/2,77,13,0xffe7eecb);
  String shown=android.os.SystemClock.uptimeMillis()<noticeUntil?notice:"";

  if(modal==1){box(c,20,44,w-40,h-50,0xf815292f);drawMap(c,mapBox(),true);box(c,w-96,52,64,28,0xff416456);text(c,com.xenris.liquidwarsos.BattleText.t("关闭","Close"),w-64,71,12,0xffe4f0df);String[] tabs={com.xenris.liquidwarsos.BattleText.t("查看","View"),com.xenris.liquidwarsos.BattleText.t("定位镜头","Camera"),com.xenris.liquidwarsos.BattleText.t("下达命令","Orders")};for(int i=0;i<3;i++){box(c,w/2-158+i*108,h-68,102,28,tab==i?0xff3c6658:0xff223f46);text(c,tabs[i],w/2-107+i*108,h-49,12,0xffe1eadb);}text(c,com.xenris.liquidwarsos.BattleText.t("金币圆点 冻结冰晶 净化菱形 黑洞紫涡 蒸发红菱 自动方点 产兵+ 攻击▲ · 点资源查看","Coin ●  Freeze ❄  Cleanse ◆  Black hole  Evaporate ◆  Auto ■  Growth +  Attack ▲ · Tap for info"),w/2,h-19,10.5f,0xffd6e4d3);}
  if(modal==2){box(c,w/2-245,65,490,h-130,0xf6182e33);text(c,com.xenris.liquidwarsos.BattleText.t("军团装备  ·  金币 ","Army gear · Coins ")+snap.raw[a+4],w/2,98,19,0xffe9e5cb);for(int i=0;i<2;i++){int level=snap.raw[a+5+i];float x=w/2-220+i*230;icon(c,9+i,x+104,157,72,255);text(c,(i==0?com.xenris.liquidwarsos.BattleText.t("鞋子","Shoes"):com.xenris.liquidwarsos.BattleText.t("护甲","Armor"))+" · "+level+" / 3",x+104,208,15,0xffdceadd);text(c,i==0?com.xenris.liquidwarsos.BattleText.t("移速 +8% / 14% / 20%","Speed +8% / 14% / 20%"):com.xenris.liquidwarsos.BattleText.t("防御 ×1.10 / 1.20 / 1.30","Defense ×1.10 / 1.20 / 1.30"),x+104,234,11,0xffa7c8bc);box(c,x,250,208,37,level==3?0xff39494a:0xff486d59);text(c,level==3?com.xenris.liquidwarsos.BattleText.t("已满级","Max level"):com.xenris.liquidwarsos.BattleText.t("升级 · ","Upgrade · ")+new int[]{40,70,110}[level]+com.xenris.liquidwarsos.BattleText.t(" 金币"," coins"),x+104,274,14,0xfff2e8c5);}box(c,w/2-45,h-112,90,30,0xff3b5959);text(c,com.xenris.liquidwarsos.BattleText.t("返回战场","Back to battle"),w/2,h-91,12,0xffe0eadd);}
  if(!shown.isEmpty()){p.setTextSize(11.5f);float nw=Math.max(108,Math.min(w-320,p.measureText(shown)+28));float ny=modal==1?54:47;box(c,w/2-nw/2,ny,nw,24,0xe2182d31);text(c,shown,w/2,ny+16,11.5f,0xfff3e8c7);}
  c.restore();}
 public boolean back(){if(!active())return largeHud.back();if(aim>=0){aim=-1;note(com.xenris.liquidwarsos.BattleText.t("已取消，道具保留","Canceled; item retained"));return true;}if(modal!=0){modal=0;invalidate();return true;}return false;}
 boolean blocks(float x,float y){if(!active())return largeHud.blocks(x,y);layout();x/=unit;y/=unit;return modal!=0||aim>=0||topTarget(x,y)>=0||mini().contains(x,y)||(snap!=null&&snap.count(StaticBits.team)>0&&slots.hitUsable(x,y,w,h)>=0)||(x>w-110&&x<w-6&&y>h-68&&y<h-48)||(snap!=null&&snap.raw[snap.seat(StaticBits.team)+39]>0&&Math.abs(x-w/2)<115&&y>h-90&&y<h-64);}
 private void drawBlackHole(Canvas c,WorldCamera cam){
  MyGLSurfaceView v=surface();
  float left=v.getLeft()/unit,top=v.getTop()/unit,width=v.getWidth()/unit,height=v.getHeight()/unit;
  c.save();c.clipRect(left,top,left+width,top+height);
  Bitmap icon=slots.blackHoleIcon();
  if(icon!=null)for(int i=0;i<snap.loot;i++){
   int at=snap.lootBase+i*5;
   if(snap.raw[at+1]!=ExpeditionSnapshot.BLACK_HOLE_LOOT)continue;
   float x=left+cam.screenX(snap.raw[at+2],width),y=top+cam.screenY(snap.raw[at+3],height);
   if(x<left-20||x>left+width+20||y<top-20||y>top+height+20)continue;
   int facts=snap.raw[snap.seat(i/4)+13+i%4];
   float fraction=Math.min(1,(facts&2047)/1200f);
   float half=Math.max(5,Math.min(25,8*width/cam.viewWidth))*(.5f+.5f*fraction);
   boolean filter=p.isFilterBitmap();p.setFilterBitmap(false);p.setColor(Color.WHITE);
   c.drawBitmap(icon,null,new RectF(x-half,y-half,x+half,y+half),p);p.setFilterBitmap(filter);
   if(fraction<1){p.setColor(0xdd202032);c.drawRect(x-half,y-half-4,x+half,y-half-2,p);
    p.setColor(0xffc1a1fa);c.drawRect(x-half,y-half-4,x-half+2*half*fraction,y-half-2,p);}
  }
  if(snap.holeUntil>snap.time&&origin>=0)blackHole.drawAt(c,cam,left,top,width,height,1,NativeInterface.playTimeMillis(),snap.holeStart,snap.holeUntil,snap.holeAbsorbed,snap.lastHoleAbsorb,origin>>>16,origin&65535);
  c.restore();
 }
 private void send(int kind,int x,int y){if(snap==null)return;int seq=++serial;if(!NativeInterface.expeditionCommand(StaticBits.team,seq,kind,orders().selectedGroup(),x,y))note(com.xenris.liquidwarsos.BattleText.t("命令队列繁忙，请重试","Command queue busy; please retry"));else note(com.xenris.liquidwarsos.BattleText.t("已提交，等待生效","Sent; awaiting activation"));aim=-1;}
 void joystickItem(int kind){if(snap!=null&&kind>=0&&kind<ActiveSlots.COUNT)choose(kind);}
 private void choose(int kind){if(snap.bag(StaticBits.team,kind)==0){note(names[kind]+com.xenris.liquidwarsos.BattleText.t("：先拾取，最多累积10个",": collect first; up to 10 per type"));return;}if(snap.cooldown(StaticBits.team,kind)>0){note(com.xenris.liquidwarsos.BattleText.t("冷却中，库存保留","Cooling down; item retained"));return;}
  if(kind==ActiveSlots.BLACK_HOLE&&BuildConfig.SHOALS){
   if(holeReady()){aim=-1;modal=0;old().beginHole();}
   return;
  }
  send(kind,0,0);
 }
 private void pending(){int a=snap.seat(StaticBits.team),kind=snap.raw[a+39];if(kind==3){aim=3;modal=0;orders().cancelForModal();return;}java.util.ArrayList<Integer> ts=new java.util.ArrayList<>();java.util.ArrayList<String> labels=new java.util.ArrayList<>();for(int t=0;t<snap.teams;t++)if(t!=StaticBits.team&&snap.count(t)>0){ts.add(t);labels.add(com.xenris.liquidwarsos.BattleText.t("席位 ","Seat ")+(t+1));}AlertDialog d=new AlertDialog.Builder(getContext()).setTitle(com.xenris.liquidwarsos.BattleText.t("选择敌军 · 隐藏或受保护目标不可用","Choose an enemy · Hidden or protected targets are unavailable")).setItems(labels.toArray(new String[0]),(v,k)->sendPending(ts.get(k),0)).setNegativeButton(com.xenris.liquidwarsos.BattleText.t("取消","Cancel"),null).create();d.show();fontDialog(d);}
 private void sendPending(int x,int y){int nonce=snap.raw[snap.seat(StaticBits.team)+40];NativeInterface.expeditionCommand(StaticBits.team,++serial,101,nonce,x,y);aim=-1;}
 private void fontDialog(AlertDialog d){android.view.View root=d.getWindow().getDecorView();fontTree(root);for(int id:new int[]{AlertDialog.BUTTON_POSITIVE,AlertDialog.BUTTON_NEGATIVE,AlertDialog.BUTTON_NEUTRAL})if(d.getButton(id)!=null)d.getButton(id).setTextColor(0xffa9d8c5);}
 private void fontTree(View v){if(v instanceof TextView)((TextView)v).setTypeface(p.getTypeface());if(v instanceof android.view.ViewGroup){android.view.ViewGroup g=(android.view.ViewGroup)v;for(int i=0;i<g.getChildCount();i++)fontTree(g.getChildAt(i));}}
 public void guide(){TextView v=new TextView(getContext());v.setTypeface(p.getTypeface());v.setTextSize(15);int pad=(int)(18*getResources().getDisplayMetrics().density);v.setPadding(pad,pad,pad,pad);v.setText(com.xenris.liquidwarsos.BattleText.t("远征 · 2—10席自由混战\n\n每席轮流侦察60秒，非本回合小地图不显示敌军；主战场仅显示正常视野内敌军。淘汰席位留下空档，不给其他人额外侦察。两轮后按真实粒子数排名，同数并列。\n\n点击目标、长按拖动、松手续行；左下切换画线，选A/B/C分队分别下令。小地图点击展开，查看、定位镜头和下令三个模式互不混用。\n\n道具和金币都需持续贴近吞噬；缩小与碎粒显示进度，离开后进度保留。整轮道具全部吃完才刷新下一轮，金币独立刷新。\n\n经典自动道具拾取后按原规则生效，传送/结盟保持后续选择。右下为冻结、净化、黑洞和半数蒸发，每种最多10个。半数蒸发无需选目标，一键立即削减场上所有非无敌敌军一半数量（50%，保留王核，替命符可挡一次），冷却45秒，经典模式与3D远征同样生效。黑洞持续5秒。点黑洞后在全图拖动选点，松手释放，取消会保留道具，前1.5秒可正常移动和使用净化，之后吸力逐渐增加。引力线表示受到吸引。越近拉得越快，吸引包括己方在内的所有粒子，障碍物仍会阻挡粒子。进入黑洞即死亡。净化可解除己方本次吸引。冻结无需选目标，冻结所有敌军5秒，冷却30秒；净化可在被冻结时使用，立即解除己方全军冻结并免冻5秒，冷却8秒，未冻时也可预防使用。重复冻结不延长，自然解冻后免冻5秒。\n\n道具失效或取消不消耗。金币仅用于本局鞋子、护甲三级升级40/70/110金币，重开清零。本人出生区42格内防御2倍，离开失效；与最高护甲叠加至2.6倍。\n\n据点24颗驻守4秒占领，夺敌点先中立化；双方至少3颗争夺时停止。产兵点每2秒10颗，达初始兵力2倍或无空位暂停，不积欠；攻击点+15%。\n\n限时道具持续5秒。\n\n【拓展战术玩法（开局可自由开关）】\n• 擒王模式（王核）：每队自带 1 颗金色王冠高血量王核（移速略慢，友军紧贴可缓慢回血）；包围吞噬敌方王核即可令该阵营全军瞬间归降！\n• 战略地形与边界收缩：古道移速 +15%，林间/浅滩移速 -20% 但防御 +20%；中后期海面潮汐安全圈向岛心收缩，圈外持续扣血逼迫决战。\n• 战争迷雾云层：视野外笼罩流动迷雾云层，小地图仅在己方侦察回合拨云见日。\n• 开局液态基因（3选1）：高粘稠护甲、疾速汞流、嗜血虹吸、破冰抗性、溃散威慑五选三，零额外按键负担。","Expedition · 2–10 seats, free-for-all\n\nEach seat receives 60 seconds of scouting in turn. Only that seat sees enemies on its minimap; the battlefield shows enemies in normal sight. Eliminated seats leave a gap in the rotation. After two rounds, actual particle counts determine ranking; ties share a rank.\n\nTap a destination, hold and drag to follow, then release to continue. Switch to routes at the lower left. Select A/B/C to command squads. The expanded map separates viewing, camera positioning and issuing orders.\n\nItems and coins take sustained contact to consume. Shrinking models, fragments and a short bar show progress, which is retained when you leave. All items in a wave must be consumed before the next wave. Coins refresh independently.\n\nClassic automatic items retain their rules. Teleport and alliance still require a follow-up selection. Freeze, Cleanse, Black Hole and Half Evaporate each stack to 10. Half Evaporate needs no target and instantly halves every non-invincible enemy army (50%, preserving Kings; Death Ward blocks once), with a 45-second cooldown, working identically in Classic and 3D. A black hole lasts 5 seconds. Tap it, drag on the map and release to cast. Cancel to keep it. The first 1.5 seconds allow normal movement and Cleanse before attraction ramps up. Fine strands mark affected particles. It pulls all particles, including yours. Obstacles still block particles. Closer particles move faster and die when they enter the core. Cleanse frees your army from that black hole. Freeze needs no target and freezes every enemy for 5 seconds, with a 30-second cooldown. Cleanse works while frozen, releases your entire army immediately and grants 5 seconds of immunity, with an 8-second cooldown; preventive use is allowed. Repeated freezes do not extend an existing freeze. Natural thaw grants 5 seconds of immunity.\n\nCanceled or invalid targeted casts retain the item. Coins buy shoes and armor for this match: three upgrades cost 40/70/110. Gear resets next match. Your army has twice the defense within 42 cells of its own spawn; leaving removes this bonus. With maximum armor, defense reaches 2.6 times normal.\n\nHold 24 units at an outpost for 4 seconds to capture it. Enemy ownership is neutralized first. Contests of at least 3 units per side pause capture. Growth outposts produce 10 units every 2 seconds, stopping at twice starting army size or if space is blocked, without queuing missed units. Attack outposts grant +15% attack.\n\nFreeze lasts 5 seconds. Both modes share the same item effects."));ScrollView s=new ScrollView(getContext());s.setScrollbarFadingEnabled(false);v.setTextColor(0xffe4efe9);s.addView(v);AlertDialog d=new AlertDialog.Builder(getContext()).setView(s).setPositiveButton(com.xenris.liquidwarsos.BattleText.t("返回战场","Back to battle"),null).create();d.show();fontDialog(d);}
 private int topTarget(float x,float y){float ty=BattleHudLayout.TOP_Y;if(y>=ty&&y<=ty+BattleHudLayout.TOP_H){if(x>=114&&x<=154)return 30;if(x>=158&&x<=198)return 31;for(int i=0;i<3;i++)if(x>=utilityX(i)&&x<=utilityX(i)+(i==0?43:41))return 32+i;}return -1;}
 private int target(float x,float y){if(modal==2){if(y>=250&&y<=287&&x>=w/2-220&&x<=w/2+218)return x<w/2?60:61;return 62;}if(modal==1){if(x>w-100&&y<84)return 41;for(int i=0;i<3;i++)if(y>h-70&&y<h-38&&x>w/2-158+i*108&&x<w/2-56+i*108)return 42+i;return 45;}
  int top=topTarget(x,y);if(top>=0)return top;if(mini().contains(x,y))return 40;if(x>w-110&&x<w-6&&y>h-68&&y<h-48)return 50;int active=snap.count(StaticBits.team)>0?slots.hitUsable(x,y,w,h):-1;if(active>=0)return active;if(snap.raw[snap.seat(StaticBits.team)+39]>0&&Math.abs(x-w/2)<115&&y>h-90&&y<h-64)return 71;if(aim>=0)return 70;return -1;}
 @Override public boolean onTouchEvent(MotionEvent e){if(!active())return largeHud.touch(e);if(snap==null)return false;layout();float x=e.getX()/unit,y=e.getY()/unit;int action=e.getActionMasked();if(action==MotionEvent.ACTION_DOWN){hit=target(x,y);if(hit<0)return false;downX=lastX=x;downY=lastY=y;moved=false;pinch=0;return true;}if(hit<0)return false;if(action==MotionEvent.ACTION_CANCEL){hit=-1;return true;}if(action==MotionEvent.ACTION_POINTER_DOWN&&modal==1){pinch=(float)Math.hypot(e.getX(0)-e.getX(1),e.getY(0)-e.getY(1));moved=true;return true;}
  if(action==MotionEvent.ACTION_MOVE){if(Math.hypot(x-downX,y-downY)>6)moved=true;if(modal==1&&hit==45){if(e.getPointerCount()>1){float n=(float)Math.hypot(e.getX(0)-e.getX(1),e.getY(0)-e.getY(1));if(pinch>0)mapZoom=Math.max(1,Math.min(4,mapZoom*n/pinch));pinch=n;}else{mapDX+=x-lastX;mapDY+=y-lastY;}RectF box=mapBox();mapDX=Math.max(-box.width()*(mapZoom-1)/2,Math.min(box.width()*(mapZoom-1)/2,mapDX));mapDY=Math.max(-box.height()*(mapZoom-1)/2,Math.min(box.height()*(mapZoom-1)/2,mapDY));invalidate();}lastX=x;lastY=y;return true;}
  if(action!=MotionEvent.ACTION_UP)return true;int clicked=hit;hit=-1;if(moved)return true;performClick();if(clicked<ActiveSlots.COUNT)choose(clicked);else if(clicked==71)pending();else if(clicked==30){WorldCamera cam=surface().camera;cam.toggle(cam.left+cam.viewWidth/2,cam.bottom+cam.viewHeight/2);}else if(clicked==31)surface().camera.detailToggle();else if(clicked==32){surface().audio().toggle();}else if(clicked==33)old().showFrameOptions();else if(clicked==34)guide();else if(clicked==40){orders().cancelForModal();modal=1;aim=-1;}else if(clicked==41||clicked==62)modal=0;else if(clicked>=42&&clicked<=44)tab=clicked-42;else if(clicked==50){orders().cancelForModal();modal=2;aim=-1;}else if(clicked==60||clicked==61)send(100,clicked-60,0);else if(clicked==45&&tab==0){resourceDetails(x,y);}else if(clicked==45&&tab>0&&mapBox().contains(x,y)){int[] v=atMap(x,y,mapImage(mapBox(),true));if(tab==1)surface().camera.pan(v[0],v[1]);else{orders().orderAt(v[0],v[1]);if(!orders().joystickEnabled())note(com.xenris.liquidwarsos.BattleText.t("已向所选分队下令","Order sent to selected squads"));}}else if(clicked==70){MyGLSurfaceView v=surface();sendPending(v.camera.mapX(e.getX()-v.getLeft(),v.getWidth()),v.camera.mapY(e.getY()-v.getTop(),v.getHeight()));}invalidate();return true;}
 @Override protected void onDetachedFromWindow(){largeHud.dispose();super.onDetachedFromWindow();}
 @Override public boolean performClick(){super.performClick();return true;}
}
