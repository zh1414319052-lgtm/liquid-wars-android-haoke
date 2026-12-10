// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;
import android.app.AlertDialog;
import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.Drawable;
import android.util.AttributeSet;
import android.view.*;
import android.widget.*;
import java.util.Arrays;
/** Shared authoritative HUD and touch/item targeting for solo/host/client. */
public final class ItemOverlay extends View {
 private final Paint p=new Paint(3);private final BattleEffects fx=new BattleEffects();private final BlackHoleVisual blackHole;
 private final Drawable[] icons=new Drawable[24];private final ActiveSlots slots;private int slotTouch=-1;private final String[] names,descriptions;
 private final float dp;private final boolean zh;private final Typeface font;
 private int[] data,modesSnap;private boolean attached,guideTouch,frameTouch,audioTouch,aiming,cardTouch,mapTouch,sandboxTouch;private int lastNonce=-1,lastKingEvent;private String kingBanner="";private long kingBannerUntil;
 private float left,top,sw,sh;
 final JoystickCursor followCursor=new JoystickCursor();
 private boolean targetReady;private float targetX,targetY;private int observedEpoch=-1;
 private final short[] visibleX=empty(),visibleY=empty();
 private int[] minimap;private long lastSight;private boolean miniTeleport;private int miniNonce,miniPointer=-1,lastRejectSerial=-1;private MiniMapLayout gestureMini;
 private int lastCameraEvent,lastCameraTeleport;private long lastSnapshot,lastCameraRead;private int visualTime;private boolean miniTouch,cameraTouch,detailTouch,zoomTouch;private Bitmap miniBitmap;private int miniMapId=-1;
 // One vsync source shared with GL; expensive read-only HUD facts stay at ~30 Hz.
 void onDisplayFrame(long frameTime){if(GardenSession.expeditionSeats>0)return;if(!attached||!isShown())return;long now=frameTime/1000000L;boolean factsChanged=false;WorldCamera cam=surface().camera;
  if(lastSnapshot==0||now-lastSnapshot>=33){int[] next=NativeInterface.itemSnapshot();factsChanged=!Arrays.equals(data,next);data=next;modesSnap=NativeInterface.modesSnapshot();if(modesSnap!=null&&modesSnap.length>=20&&modesSnap[0]==TacticalModes.MAGIC&&modesSnap[12]>0&&modesSnap[12]!=lastKingEvent){lastKingEvent=modesSnap[12];int win=modesSnap[14],fl=modesSnap[17];kingBanner=win==StaticBits.team?BattleText.t("擒王成功！收编敌军 +"+fl+" 颗","King Captured! +"+fl):BattleText.t(Util.teamToNameString(getContext(),win)+" 擒王成功！+"+fl,Util.teamToNameString(getContext(),win)+" captured a King! +"+fl);kingBannerUntil=android.os.SystemClock.uptimeMillis()+3400;surface().audio().play(AudioEvents.ITEM);factsChanged=true;}slots.classic(data,StaticBits.team);lastSnapshot=now;if(data!=null&&data.length>208){if(observedEpoch>=0&&observedEpoch!=data[146]){resetControl();if(!spectator()){int own=147+StaticBits.team*10;cam.relocate(data[own+2],data[own+3]);}}observedEpoch=data[146];if(data[13+StaticBits.team]<=0){resetControl();cam.following=false;}if(!spectator())for(int k=0;k<data[208];k++){int at=209+k*9;if(at+8>=data.length)break;int serial=data[at];if(serial>lastCameraEvent&&data[at+1]==3&&data[at+2]==StaticBits.team&&data[at+5]>0&&data[at+8]==2){resetControl();cam.relocate(data[at+3],data[at+4]);lastCameraTeleport=serial;}lastCameraEvent=Math.max(lastCameraEvent,serial);}}}
  if((cam.large()||cam.classicZoomed()||teleportReady())&&(lastSight==0||now-lastSight>=100)){minimap=NativeInterface.minimapSnapshot(spectator());lastSight=now;factsChanged=true;}
  visualTime=NativeInterface.playTimeMillis();if(!spectator()&&factsChanged)followArmy();if(targetReady&&!spectator())cam.followTarget(targetX,targetY);cam.frame(frameTime);if(!spectator())surface().refreshHeldTargets(this);surface().applyCamera();if(factsChanged||animated())invalidate();
 }
 private boolean animated(){
  if(data==null||data.length<209)return false;
  if(slots.holeUntil>visualTime||com.xenris.liquidwarsos.cloud.SnapshotItems.count(data)>0||data[207]>0)return true;
  for(int team=0;team<6;team++)for(int kind=0;kind<20;kind++)if(data[25+team*20+kind]>0)return true;
  for(int k=0;k<data[208];k++){int at=209+k*9;if(at+8>=data.length)break;int age=visualTime-data[at+6];if(age>=0&&age<=2200)return true;}
  return false;
 }
 public ItemOverlay(Context c,AttributeSet a){super(c,a);slots=new ActiveSlots(c);blackHole=new BlackHoleVisual(c);dp=getResources().getDisplayMetrics().density;zh="zh".equals(getResources().getConfiguration().getLocales().get(0).getLanguage());names=Arrays.copyOf(getResources().getStringArray(R.array.item_names),24);names[21]=zh?"时序净化":"Cleanse";names[20]=zh?"时间冻结":"Time freeze";names[22]=BattleText.t("黑洞","Black hole");names[23]=BattleText.t("半数蒸发","Half Evaporate");descriptions=Arrays.copyOf(getResources().getStringArray(R.array.item_descriptions),24);descriptions[20]="拾取入背包，每种最多10个。一键冻结所有敌军10秒，冷却30秒。不会刷新已有冻结，解冻后免冻5秒。";descriptions[21]="拾取入背包。冻结时也能用；解除己方全军冻结并免冻6秒，冷却8秒。未冻时可预防使用，也能解除己方本次黑洞吸引。";descriptions[22]=BattleText.t("最多10个。点击在全图中心释放10秒，吸引包括己方在内的全部粒子。前1.5秒可正常移动和使用净化，之后吸力逐渐增加。引力线表示受到吸引。越近越快，障碍物仍会挡住粒子，进入黑洞即死亡。净化解除己方吸引。","Stacks to 10. Tap to open a black hole at the map center for 10 seconds. It warns for 1.5 seconds while movement and Cleanse remain available, then ramps up its pull. Fine strands show affected particles. It pulls every particle, including yours. Obstacles still block particles. The pull strengthens nearby and the core kills. Cleanse frees your army.");descriptions[23]=BattleText.t("拾取入右下角主动槽，最多10个。一键释放立即削减场上所有非无敌敌军一半数量（50%，保留王核，替命符可挡一次），冷却45秒。经典模式与3D远征同样生效。","Stacks to 10 in the active bar. Tap to instantly evaporate 50% of every non-invincible enemy army (preserves Kings; Death Ward blocks once), 45s cooldown. Works identically in Classic and 3D.");font=Typeface.createFromAsset(c.getAssets(),"fonts/NotoSansSC-Intro.ttf");p.setTypeface(font);fx.p.setTypeface(font);fx.zh=zh;fx.symbols=icons;p.setFontVariationSettings("'wght' 500");int[] ids={R.drawable.item_00,R.drawable.item_01,R.drawable.item_02,R.drawable.item_03,R.drawable.item_04,R.drawable.item_05,R.drawable.item_06,R.drawable.item_07,R.drawable.item_08,R.drawable.item_09,R.drawable.item_10,R.drawable.item_11,R.drawable.item_12,R.drawable.item_13,R.drawable.item_14,R.drawable.item_15,R.drawable.item_16,R.drawable.item_17,R.drawable.item_18,R.drawable.item_19};for(int i=0;i<20;i++)icons[i]=c.getDrawable(ids[i]);icons[20]=c.getDrawable(R.drawable.item_02);icons[21]=c.getDrawable(R.drawable.item_11);if(slots.blackHoleIcon()!=null){android.graphics.drawable.BitmapDrawable icon=new android.graphics.drawable.BitmapDrawable(getResources(),slots.blackHoleIcon());icon.setFilterBitmap(false);icons[22]=icon;}icons[23]=c.getDrawable(R.drawable.item_07);setContentDescription(zh?"触屏移动、道具与目标选择":"Touch movement and item targeting");}
 @Override protected void onAttachedToWindow(){super.onAttachedToWindow();attached=true;lastSnapshot=0;}
 @Override protected void onDetachedFromWindow(){releasePointerGesture();attached=false;super.onDetachedFromWindow();}
 private MyGLSurfaceView surface(){return ((View)getParent()).findViewById(R.id.mySurfaceView);}
 int[] facts(){return data;}
 int[] minimapFacts(){return minimap;}
 int pendingNonce(){return nonce();}
 String itemName(int kind){return kind>=0&&kind<names.length?names[kind]:"道具";}
 void chooseMapTeleport(int x,int y,int token){if(teleportReady()&&nonce()==token)choose(x,y);}
 boolean blocksTactical(float x,float y){if(GardenSession.expeditionSeats>0)return ((ExpeditionOverlay)((View)getParent()).findViewById(R.id.expedition_overlay)).blocks(x,y);WorldCamera c=surface().camera;if(c.large()&&((ExpeditionOverlay)((View)getParent()).findViewById(R.id.expedition_overlay)).blocks(x,y))return true;return (!c.large()&&isSandboxRespawn(x,y))||(!c.large()&&slots.hit(x/dp,y/dp,getWidth()/dp,getHeight()/dp)>=0)||topControl(x,y)>=0||aiming||(!c.large()&&(teleportReady()||c.classicZoomed())&&miniLayout().contains(x,y))||(teleportReady()&&y>getHeight()-80*dp)||(data!=null&&data.length>208&&data[147+StaticBits.team*10]>0&&y>getHeight()-80*dp&&Math.abs(x-getWidth()/2f)<controlCardWidth()/2);}
 private boolean isSandboxMode(){return modesSnap!=null&&modesSnap.length>=20&&modesSnap[0]==TacticalModes.MAGIC&&(modesSnap[1]&TacticalModes.FLAG_SANDBOX)!=0&&modesSnap[19]>=0;}
 private boolean isSandboxRespawn(float x,float y){if(!isSandboxMode())return false;float xd=x/dp,yd=y/dp;return yd>=8&&yd<=35&&xd>=152&&xd<=242;}
 boolean isAiming(){return aiming;}
 int hitActiveSlot(float x,float y){
  if(spectator()||getWidth()<=0||getHeight()<=0)return -1;
  MyGLSurfaceView v=surface();if(v==null)return -1;
  if(GardenSession.expeditionSeats>0){
   ExpeditionOverlay exp=((View)getParent()).findViewById(R.id.expedition_overlay);
   if(exp==null||!exp.canUseActiveSlot())return -1;
   float u=BattleHudLayout.unit(getWidth(),getHeight());
   return ActiveSlots.hit(x/u,y/u,getWidth()/u,getHeight()/u);
  }
  if(v.camera.large()){
   float u=BattleHudLayout.unit(getWidth(),getHeight());
   return ActiveSlots.hit(x/u,y/u,getWidth()/u,getHeight()/u);
  }
  return ActiveSlots.hit(x/dp,y/dp,getWidth()/dp,getHeight()/dp);
 }
 boolean isHudControl(float x,float y){
  if(GardenSession.expeditionSeats>0)return false;
  MyGLSurfaceView v=surface();if(v==null)return false;
  WorldCamera c=v.camera;
  return (!c.large()&&isSandboxRespawn(x,y))||topControl(x,y)>=0||aiming||(!c.large()&&(teleportReady()||c.classicZoomed())&&miniLayout().contains(x,y))||(teleportReady()&&y>getHeight()-80*dp)||(data!=null&&data.length>208&&data[147+StaticBits.team*10]>0&&y>getHeight()-80*dp&&Math.abs(x-getWidth()/2f)<controlCardWidth()/2);
 }
 private boolean spectator(){android.app.Activity a=DisplayFrameRate.activity(getContext());return a!=null&&a.getIntent().getBooleanExtra("spectator",false);}
 boolean teleportReady(){return !spectator()&&data!=null&&data.length>208&&data[13+StaticBits.team]>0&&data[147+StaticBits.team*10]==3;}
 private int nonce(){return data!=null&&data.length>208?data[148+StaticBits.team*10]:-1;}
 private float controlCardWidth(){return Math.max(80*dp,Math.min(360*dp,getWidth()-24*dp));}
 private MiniMapLayout miniLayout(){WorldCamera c=surface().camera;return new MiniMapLayout(getWidth(),getHeight(),dp,c.width,c.height,teleportReady());}
 private static int pickupRadius(int hp){if(hp<=0)return 0;for(int r=2;r<8;r++)if(hp*64<=1200*r*r)return r;return 8;}
 private void drawHealth(Canvas c,int slot,float x,float y){
  int hp=com.xenris.liquidwarsos.cloud.SnapshotItems.hp(data,slot),max=com.xenris.liquidwarsos.cloud.SnapshotItems.maxHp(data,slot),leader=com.xenris.liquidwarsos.cloud.SnapshotItems.leader(data,slot);
  float w=44*dp,h=5*dp;p.setStyle(Paint.Style.FILL);p.setColor(0xee111c25);c.drawRoundRect(x-w/2-2*dp,y-2*dp,x+w/2+2*dp,y+h+2*dp,3*dp,3*dp,p);
  p.setColor(leader>=0&&leader<6?TeamPalette.color(leader):0xffead794);c.drawRoundRect(x-w/2,y,x-w/2+w*Math.max(0,Math.min(1,hp/(float)Math.max(1,max))),y+h,2*dp,2*dp,p);

 }
 private void send(short[] x,short[] y){MyGLSurfaceView v=surface();if(v!=null)v.controls(x,y);}
 private short[] empty(){short[] x=new short[5];Arrays.fill(x,(short)-1);return x;}
 public void releasePointerGesture(){MyGLSurfaceView v=surface();if(v!=null)v.camera.endTouch();}
 public void resetControl(){followCursor.clear();releasePointerGesture();surface().camera.clearTarget();lastSight=0;aiming=false;miniTouch=false;miniPointer=-1;targetReady=false;Arrays.fill(visibleX,(short)-1);Arrays.fill(visibleY,(short)-1);invalidate();}
 public void noteTargets(short[] x,short[] y){if(x[0]<0||y[0]<0){resetControl();return;}followCursor.bounds(surface().camera.width,surface().camera.height);followCursor.target(x[0],y[0]);targetReady=true;targetX=x[0];targetY=y[0];System.arraycopy(x,0,visibleX,0,5);System.arraycopy(y,0,visibleY,0,5);surface().camera.touchTarget(targetX,targetY);invalidate();}
 void keepPrimaryTarget(){Arrays.fill(visibleX,1,5,(short)-1);Arrays.fill(visibleY,1,5,(short)-1);}
 void noteJoystickTarget(int x,int y){
  // Shared with noteTargets; do not round the cursor's sub-cell accumulator here.
  keepPrimaryTarget();visibleX[0]=(short)x;visibleY[0]=(short)y;targetReady=true;targetX=x;targetY=y;
  surface().camera.touchTarget(x,y);invalidate();
 }
 void drawFollowTargets(Canvas c){
  if(spectator())return;MyGLSurfaceView v=surface();
  int activeCount=0;for(int k=0;k<5;k++)if(visibleX[k]>=0&&visibleY[k]>=0)activeCount++;
  if(activeCount==0)return;
  int teamColor=TeamPalette.color(StaticBits.team);
  float offsetPx=TouchTargets.verticalOffsetPx;
  c.save();c.clipRect(v.getLeft(),v.getTop(),v.getRight(),v.getBottom());
  int shown=0;
  for(int k=0;k<5;k++)if(visibleX[k]>=0&&visibleY[k]>=0){
   shown++;
   float x=v.getLeft()+v.camera.screenX(visibleX[k],v.getWidth()),y=v.getTop()+v.camera.screenY(visibleY[k],v.getHeight());
   if(offsetPx>1f){
    p.setShader(null);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.0f*dp);p.setColor((teamColor&0xffffff)|0x48000000);
    c.drawLine(x,y+4.5f*dp,x,Math.min(v.getBottom()-2*dp,y+offsetPx),p);
   }
   if(activeCount>=2){
    float r=9.5f*dp;
    p.setShader(null);p.setStyle(Paint.Style.FILL);p.setColor(0xb8101e26);c.drawCircle(x,y,r,p);
    p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.7f*dp);p.setColor((teamColor&0xffffff)|0xee000000);c.drawCircle(x,y,r,p);
    p.setStyle(Paint.Style.FILL);p.setColor(0xfff4f8f5);p.setTextSize(10f*dp);p.setTextAlign(Paint.Align.CENTER);
    c.drawText(String.valueOf(shown),x,y+3.5f*dp,p);
   }else{
    p.setShader(null);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.1f*dp);p.setColor(0xa097caba);c.drawCircle(x,y,4.6f*dp,p);
    p.setStyle(Paint.Style.FILL);p.setColor((teamColor&0xffffff)|0x95000000);c.drawCircle(x,y,1.6f*dp,p);
   }
  }c.restore();
 }
 @Override public void onWindowFocusChanged(boolean focus){super.onWindowFocusChanged(focus);if(!focus)releasePointerGesture();}
 private void followArmy(){
  if(data==null||data.length<209)return;int at=147+StaticBits.team*10;
  TacticalOverlay tactical=((View)getParent()).findViewById(R.id.tactical_overlay);int[] selected=tactical==null?null:tactical.selectedPosition();if(selected!=null)surface().camera.follow(selected[0],selected[1]);else if(data[at+9]>0)surface().camera.follow(data[at+2],data[at+3]);
 }
 private void choose(int x,int y){if(data==null)return;resetControl();int a=147+StaticBits.team*10;short[] xs=empty(),ys=empty();xs[0]=ys[0]=-2;xs[3]=(short)x;ys[3]=(short)y;xs[4]=-3;ys[4]=(short)data[a+1];send(xs,ys);}
 private float xx(int x){return left+surface().camera.screenX(x,sw);}private float yy(int y){return top+surface().camera.screenY(y,sh);}
 private void text(Canvas c,String s,float x,float y,float size,int color){p.setStyle(Paint.Style.FILL);p.setShader(null);p.setColor(color);p.setTextSize(size*dp);p.setTextAlign(Paint.Align.CENTER);c.drawText(s,x,y,p);}
 private void card(Canvas c,float x,float y,float w,float h){p.setStyle(Paint.Style.FILL);p.setColor(0x70182530);c.drawRoundRect(x,y,x+w,y+h,8*dp,8*dp,p);}
 private void icon(Canvas c,int k,float x,float y,float radius){Drawable d=icons[k];if(d==null)return;d.setBounds(Math.round(x-radius),Math.round(y-radius),Math.round(x+radius),Math.round(y+radius));d.draw(c);}
 private int topControl(float x,float y){if(surface().camera.large())return -1;x/=dp;y/=dp;float w=getWidth()/dp;if(y<8||y>35)return -1;if(!surface().garden3D()&&!spectator()&&x>w-237&&x<w-191)return 6;if(x>w-185&&x<w-149)return 0;if(x>w-143&&x<w-82)return 1;if(x>w-76&&x<w-8)return 2;if(surface().camera.large()&&x>=152&&x<=200)return 3;if(surface().garden3D()&&surface().camera.width>=3264&&x>=206&&x<=254)return 4;return x>=8&&x<=146?5:-1;}
 private void audioButton(Canvas c){float x=getWidth()-167*dp,y=21*dp;card(c,x-18*dp,8*dp,36*dp,27*dp);p.setShader(null);p.setColor(surface().audio().enabled()?0xffb6dfcc:0xff8a999b);p.setStyle(Paint.Style.FILL);Path speaker=new Path();speaker.moveTo(x-12*dp,y-4*dp);speaker.lineTo(x-7*dp,y-4*dp);speaker.lineTo(x,y-10*dp);speaker.lineTo(x,y+10*dp);speaker.lineTo(x-7*dp,y+4*dp);speaker.lineTo(x-12*dp,y+4*dp);speaker.close();c.drawPath(speaker,p);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.8f*dp);if(surface().audio().enabled()){c.drawArc(x-4*dp,y-7*dp,x+9*dp,y+7*dp,-65,130,false,p);c.drawArc(x-6*dp,y-12*dp,x+15*dp,y+12*dp,-60,120,false,p);}else{c.drawLine(x+5*dp,y-5*dp,x+13*dp,y+5*dp,p);c.drawLine(x+5*dp,y+5*dp,x+13*dp,y-5*dp,p);}p.setStyle(Paint.Style.FILL);}
 @Override protected void onDraw(Canvas c){super.onDraw(c);if(GardenSession.expeditionSeats>0)return;if(data==null||data.length<209)return;View surface=surface();if(surface==null)return;left=surface.getLeft();top=surface.getTop();sw=surface.getWidth();sh=surface.getHeight();View intro=((View)getParent()).findViewById(R.id.match_intro);if(intro!=null&&intro.getVisibility()==VISIBLE)return;
  WorldCamera cam=surface().camera;fx.viewer=StaticBits.team;fx.all=spectator();fx.worldWidth=cam.width;fx.worldHeight=cam.height;fx.space(left-cam.left/cam.viewWidth*sw,top+(cam.bottom+cam.viewHeight-cam.height)/cam.viewHeight*sh,sw*cam.width/cam.viewWidth,sh*cam.height/cam.viewHeight,dp,visualTime);fx.viewportLeft=left;fx.viewportTop=top;fx.viewportWidth=sw;fx.viewportHeight=sh;c.save();c.clipRect(left,top,left+sw,top+sh);fx.draw(c,data);blackHole.draw(c,cam,left,top,sw,sh,dp,visualTime,slots.holeStart,slots.holeUntil,slots.holeAbsorbed,slots.lastHoleAbsorb);
  for(int k=0;k<com.xenris.liquidwarsos.cloud.SnapshotItems.slots(data);k++){int at=com.xenris.liquidwarsos.cloud.SnapshotItems.offset(data,k),kind=data[at];if(kind<0||kind>=icons.length)continue;float x=xx(data[at+1]),y=yy(data[at+2]);int hp=com.xenris.liquidwarsos.cloud.SnapshotItems.hp(data,k),maxHp=com.xenris.liquidwarsos.cloud.SnapshotItems.maxHp(data,k),body=pickupRadius(hp);float rx=body*sw/cam.viewWidth,ry=body*sh/cam.viewHeight,radius=Math.min(rx,ry);if(x<left-radius||x>left+sw+radius||y<top-radius||y>top+sh+radius)continue;if(kind!=BlackHoleVisual.CLASSIC_PICKUP)fx.pickup(c,kind,x,y,radius);icon(c,kind,x,y,Math.max(dp,radius-dp));fx.devour(c,kind,x,y,rx,ry,hp,maxHp,com.xenris.liquidwarsos.cloud.SnapshotItems.leader(data,k),com.xenris.liquidwarsos.cloud.SnapshotItems.devouring(data,k),data);drawHealth(c,k,x,y-radius-9*dp);}
  drawClassicKings(c);

  c.restore();if(!cam.large()){
   boolean sandbox=isSandboxMode();
   String leftText=sandbox?(BattleText.t("沙盒 · ","Sandbox · ")+itemName(modesSnap[19])):(surface().garden3D()?"3D · "+data[13+StaticBits.team]+(zh?"颗":" units"):(com.xenris.liquidwarsos.cloud.SnapshotItems.count(data)>0?(zh?"本波还剩 ":"Items left ")+com.xenris.liquidwarsos.cloud.SnapshotItems.count(data)+(zh?"件":""):(data[2]==0?(zh?"首波道具 ":"First items ")+Math.max(0,(data[1]-data[0]+999)/1000)+"s":(zh?"下一波即将出现":"Next wave ready")))+" · "+data[3]);
   card(c,8*dp,8*dp,138*dp,27*dp);text(c,leftText,77*dp,26*dp,10,0xffdce6e1);
   if(sandbox){p.setStyle(Paint.Style.FILL);p.setColor(0xd02b6052);c.drawRoundRect(152*dp,8*dp,242*dp,35*dp,8*dp,8*dp,p);text(c,BattleText.t("再刷 1 个","Spawn +1"),197*dp,26*dp,10.5f,0xfff3ecc8);}
   else if(modesSnap!=null&&modesSnap.length>=26&&modesSnap[0]==TacticalModes.MAGIC&&(modesSnap[1]&TacticalModes.FLAG_GENE)!=0){
    int ownGene=modesSnap[20+StaticBits.team*6];
    if(ownGene>0){String gt=BattleText.t("基因 · ","Gene · ")+TacticalModes.geneName(ownGene);p.setTextSize(9.5f*dp);float gw=p.measureText(gt)+18*dp;card(c,8*dp,39*dp,gw,21*dp);text(c,gt,8*dp+gw/2,53*dp,9.5f,TacticalModes.geneColor(ownGene));}
   }
   card(c,getWidth()-76*dp,8*dp,68*dp,27*dp);text(c,surface().garden3D()?(zh?"玩法说明":"PLAY GUIDE"):(zh?"道具图鉴":"ITEM GUIDE"),getWidth()-42*dp,26*dp,10,0xffede2c7);
  }
  if(android.os.SystemClock.uptimeMillis()<kingBannerUntil&&!kingBanner.isEmpty()){
   p.setTextSize(13*dp);float bw=Math.min(getWidth()-40*dp,p.measureText(kingBanner)+32*dp);
   p.setStyle(Paint.Style.FILL);p.setColor(0xec2b2110);c.drawRoundRect(getWidth()/2f-bw/2,44*dp,getWidth()/2f+bw/2,72*dp,9*dp,9*dp,p);
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.5f*dp);p.setColor(0xffffd85a);c.drawRoundRect(getWidth()/2f-bw/2,44*dp,getWidth()/2f+bw/2,72*dp,9*dp,9*dp,p);
   text(c,kingBanner,getWidth()/2f,63*dp,13,0xffffe88a);
  }
  if(!cam.large()&&(teleportReady()||cam.classicZoomed()))drawNavigation(c,cam);
  if(data[6]>0&&data[7]>=0&&data[7]<names.length&&!fx.hidden(data,data[8])&&data[0]-data[12]<2700){int kind=data[7],team=data[8];String title=Util.teamToNameString(getContext(),team)+(zh?" · ":" · ")+names[kind];if(kind==0)title+=" +"+data[11];if(kind==23&&data[11]>0)title+=(zh?" · 削减敌军 -":" · -")+data[11]+(zh?"颗":"");if((kind==7||kind==8)&&data[208]>0){int at=209+(data[208]-1)*9,target=data[at+7];if(target>=0&&target<6)title+=(kind==7?(zh?" · 蒸发 ":" · halved "):(zh?" · 停战 ":" · ceasefire "))+Util.teamToNameString(getContext(),target)+(kind==7&&data[11]>0?" -"+data[11]:"");}if(data[11]<0){boolean retry=(kind==3||kind==7||kind==8)&&data[147+team*10]==kind;title=names[kind]+(retry?(zh?" · 目标不可用，请重选":" · TARGET UNAVAILABLE"):(zh?" · 已被克制":" · COUNTERED"));}p.setTextSize(13*dp);float w=Math.min(getWidth()-(cam.large()?499:444)*dp,p.measureText(title)+26*dp),x=cam.large()?(255*dp+getWidth()-244*dp)/2:getWidth()/2f;card(c,x-w/2,9*dp,w,32*dp);text(c,title,x,31*dp,13,TeamPalette.color(team));}
  if(!spectator()&&!cam.large()){c.save();c.scale(dp,dp);slots.draw(c,getWidth()/dp,getHeight()/dp);c.restore();}
  if(!cam.large()){
   if(!surface().garden3D()&&!spectator()){
    String zl=cam.classicZoom>1.55f?"1.75x":cam.classicZoom>1.15f?"1.35x":"1.0x";
    card(c,getWidth()-237*dp,8*dp,46*dp,27*dp);
    text(c,zl,getWidth()-214*dp,26*dp,10,cam.classicZoomed()?0xffffdf8a:0xffb6dfcc);
   }
   audioButton(c);card(c,getWidth()-143*dp,8*dp,61*dp,27*dp);MyGLSurfaceView gameView=surface();String rate=(DisplayFrameRate.preference(getContext())==0?(zh?"自动 ":"AUTO "):"")+Math.round(gameView.targetHz());text(c,rate,getWidth()-112.5f*dp,26*dp,10,0xffb6dfcc);
  }
  int row=0;for(int team=0;team<6;team++){if(!spectator()&&team!=StaticBits.team)continue;StringBuilder line=new StringBuilder();for(int k=0;k<20;k++){int ms=data[25+team*20+k];if(ms>0){if(line.length()>0)line.append(" · ");line.append(names[k]).append(' ').append((k==16?(zh?"1次 · ":"1 charge · "):"")+((ms+999)/1000)+"s");}}if(line.length()==0)continue;String s=(spectator()?Util.teamToNameString(getContext(),team)+" · ":"")+line;p.setTextSize(10*dp);float max=getWidth()-24*dp;while(p.measureText(s)>max-20*dp&&s.length()>8)s=s.substring(0,s.length()-2);float w=Math.min(max,p.measureText(s)+20*dp),y=49*dp+row++*24*dp;card(c,12*dp,y,w,22*dp);text(c,s,12*dp+w/2,y+15*dp,10,TeamPalette.color(team));}
  if(!spectator()){int g=com.xenris.liquidwarsos.cloud.SnapshotItems.group(data,StaticBits.team);StringBuilder allies=new StringBuilder();for(int t=0;t<6;t++)if(t!=StaticBits.team&&data[13+t]>0&&com.xenris.liquidwarsos.cloud.SnapshotItems.group(data,t)==g){if(allies.length()>0)allies.append(" · ");allies.append(Util.teamToNameString(getContext(),t));}if(allies.length()>0){String label=(zh?"盟友 ":"ALLIES ")+allies;p.setTextSize(11*dp);float w=p.measureText(label)+20*dp;card(c,getWidth()-w-10*dp,49*dp,w,25*dp);text(c,label,getWidth()-w/2-10*dp,66*dp,11,0xff9fe2bb);}}
  if(data[207]>0){card(c,getWidth()/2f-110*dp,getHeight()/2f-40*dp,220*dp,80*dp);text(c,zh?"时间回溯 · 重新集结":"REWIND · REGROUP",getWidth()/2f,getHeight()/2f-10*dp,16,0xffd0beff);text(c,""+((data[207]+999)/1000),getWidth()/2f,getHeight()/2f+23*dp,27,0xfff2e5ff);}
  if(!spectator()){int a=147+StaticBits.team*10,kind=data[a];if(lastNonce!=data[a+1]||kind==0){lastNonce=data[a+1];aiming=false;}if(kind>0){float bw=controlCardWidth(),x=getWidth()/2f;card(c,x-bw/2,getHeight()-70*dp,bw,58*dp);text(c,names[kind]+(kind==3?(zh?" · 小地图直选传送":" · TAP MINIMAP"):(zh?" · 点此选队伍":" · SELECT TEAM")),x,getHeight()-46*dp,13,BattleEffects.COLOR[kind]);text(c,aiming?(zh?"点地图或小地图地面确认":"Tap floor or minimap"):(kind==3?(zh?"直接点放大的小地图；点此可选主图":"Tap enlarged minimap, or here for main map"):(zh?"道具已保留，等你使用":"Stored until you choose")),x,getHeight()-26*dp,10,0xffd5e0de);if(aiming){p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(2*dp);p.setColor(BattleEffects.COLOR[3]);c.drawRect(left+5*dp,top+5*dp,left+sw-5*dp,top+sh-5*dp,p);p.setStyle(Paint.Style.FILL);}}}
 }
 @Override public boolean onTouchEvent(MotionEvent e){if(GardenSession.expeditionSeats>0)return false;int action=e.getActionMasked(),index=e.getActionIndex();float x=e.getX(index),y=e.getY(index);
  if(action==MotionEvent.ACTION_DOWN&&!surface().camera.large()&&isSandboxRespawn(x,y)){sandboxTouch=true;return true;}
  if(sandboxTouch){if(action==MotionEvent.ACTION_UP){sandboxTouch=false;if(isSandboxRespawn(x,y)&&isSandboxMode()){NativeInterface.spawnSandboxItem(modesSnap[19]);surface().audio().play(AudioEvents.ORDER);invalidate();}}else if(action==MotionEvent.ACTION_CANCEL)sandboxTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN)slotTouch=surface().camera.large()?-1:slots.hit(x/dp,y/dp,getWidth()/dp,getHeight()/dp);if(slotTouch>=0){if(action==MotionEvent.ACTION_UP){int k=slotTouch;slotTouch=-1;if(slots.hit(x/dp,y/dp,getWidth()/dp,getHeight()/dp)==k)((TacticalOverlay)((View)getParent()).findViewById(R.id.tactical_overlay)).activeItem(k);}else if(action==MotionEvent.ACTION_CANCEL)slotTouch=-1;return true;}
  WorldCamera cam=surface().camera;
  if(action==MotionEvent.ACTION_DOWN)zoomTouch=topControl(x,y)==6;
  if(zoomTouch){if(action==MotionEvent.ACTION_UP){zoomTouch=false;if(topControl(x,y)==6){performClick();BattleVisualPrefs vp=new BattleVisualPrefs();vp.load(getContext().getSharedPreferences(BattleVisualPrefs.PREFS,0));vp.cycleZoom();vp.save(getContext().getSharedPreferences(BattleVisualPrefs.PREFS,0));vp.applyLive(getContext(),cam);surface().applyCamera();invalidate();}}else if(action==MotionEvent.ACTION_CANCEL)zoomTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN)audioTouch=topControl(x,y)==0;
  if(audioTouch){if(action==MotionEvent.ACTION_UP){audioTouch=false;performClick();surface().audio().toggle();announceForAccessibility(surface().audio().enabled()?(zh?"音效已开启":"Sound on"):(zh?"音效已关闭":"Sound off"));invalidate();}else if(action==MotionEvent.ACTION_CANCEL)audioTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN){gestureMini=miniLayout();miniTouch=!cam.large()&&(teleportReady()||cam.classicZoomed())&&gestureMini.contains(x,y);miniTeleport=teleportReady();miniNonce=nonce();miniPointer=e.getPointerId(0);cameraTouch=topControl(x,y)==3;}
  if(action==MotionEvent.ACTION_DOWN)detailTouch=topControl(x,y)==4;
  if(detailTouch){if(action==MotionEvent.ACTION_UP){detailTouch=false;cam.detailToggle();surface().applyCamera();invalidate();}else if(action==MotionEvent.ACTION_CANCEL)detailTouch=false;return true;}
  if(cameraTouch){if(action==MotionEvent.ACTION_UP){cameraTouch=false;int at=147+StaticBits.team*10;float cx=data!=null&&data[13+StaticBits.team]>0?data[at+2]:cam.left+cam.viewWidth/2,cy=data!=null&&data[13+StaticBits.team]>0?data[at+3]:cam.bottom+cam.viewHeight/2;cam.toggle(cx,cy);lastCameraRead=0;surface().applyCamera();invalidate();}else if(action==MotionEvent.ACTION_CANCEL)cameraTouch=false;return true;}
  if(miniTouch){if(action==MotionEvent.ACTION_CANCEL){miniTouch=false;miniPointer=-1;return true;}int pi=e.findPointerIndex(miniPointer);if(pi<0){miniTouch=false;return true;}float px=e.getX(pi),py=e.getY(pi);if(action==MotionEvent.ACTION_DOWN||action==MotionEvent.ACTION_MOVE||action==MotionEvent.ACTION_UP){int mx=gestureMini.x(px),my=gestureMini.y(py);if(miniTeleport){if(action==MotionEvent.ACTION_UP&&gestureMini.contains(px,py)&&teleportReady()&&miniNonce==nonce()){choose(mx,my);aiming=false;}}else{cam.pan(mx,my);surface().applyCamera();}if(action==MotionEvent.ACTION_UP){miniTouch=false;miniPointer=-1;}invalidate();}return true;}
  if(action==MotionEvent.ACTION_DOWN)frameTouch=topControl(x,y)==1;
  if(frameTouch){if(action==MotionEvent.ACTION_UP){frameTouch=false;performClick();showFrameOptions();}else if(action==MotionEvent.ACTION_CANCEL)frameTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN||action==MotionEvent.ACTION_POINTER_DOWN){
   if(action==MotionEvent.ACTION_DOWN){cardTouch=false;mapTouch=false;}if(action==MotionEvent.ACTION_POINTER_DOWN)return true;guideTouch=topControl(x,y)==2;if(guideTouch)return true;if(!spectator()&&data!=null&&data.length>208){int kind=data[147+StaticBits.team*10];if(kind>0&&y>getHeight()-76*dp&&Math.abs(x-getWidth()/2f)<controlCardWidth()/2){cardTouch=true;if(kind==3){aiming=!aiming;invalidate();}else showTargets(kind);return true;}if(aiming&&kind==3){mapTouch=true;return true;}}return false;}
  if(guideTouch){if(action==MotionEvent.ACTION_UP){guideTouch=false;performClick();showGuide();}if(action==MotionEvent.ACTION_CANCEL)guideTouch=false;return true;}
  if(cardTouch){if(action==MotionEvent.ACTION_UP||action==MotionEvent.ACTION_CANCEL)cardTouch=false;return true;}
  if(aiming&&mapTouch&&action==MotionEvent.ACTION_UP){if(x>=left&&x<left+sw&&y>=top&&y<top+sh){choose(cam.mapX(x-left,sw),cam.mapY(y-top,sh));aiming=false;invalidate();}return true;}return aiming;
 }
 private void showTargets(int kind){LinearLayout list=new LinearLayout(getContext());list.setOrientation(1);list.setPadding((int)(16*dp),0,(int)(16*dp),(int)(12*dp));TextView title=new TextView(getContext());title.setTypeface(font);title.setTextSize(18);title.setTextColor(BattleEffects.COLOR[kind]);title.setPadding((int)(20*dp),(int)(14*dp),0,(int)(12*dp));title.setText(names[kind]+(zh?" · 选择队伍":" · Choose team"));AlertDialog dialog=new AlertDialog.Builder(getContext()).setCustomTitle(title).setView(list).setNegativeButton(zh?"稍后使用":"Later",null).create();int own=StaticBits.team,g=com.xenris.liquidwarsos.cloud.SnapshotItems.group(data,own);for(int t=0;t<6;t++){if(data[13+t]<=0||com.xenris.liquidwarsos.cloud.SnapshotItems.group(data,t)==g||fx.hidden(data,t))continue;final int team=t;Button b=new Button(getContext());b.setAllCaps(false);b.setTypeface(font);b.setTextColor(TeamPalette.color(t));b.setText(Util.teamToNameString(getContext(),t)+" · "+data[13+t]+(zh?"颗":" units"));b.setMinHeight((int)(50*dp));b.setOnClickListener(v->{choose(team,0);dialog.dismiss();});list.addView(b);}TextView info=new TextView(getContext());info.setTypeface(font);info.setTextColor(0xffcbd8d0);info.setText(zh?"生效时按实际状态校验；受保护的目标不会消耗道具，可重新选择。":"Protected targets retain your item. Choose again when eligible.");list.addView(info);dialog.show();dialog.getButton(-2).setTextColor(0xffa9d8c5);dialog.getButton(-2).setTypeface(font);}
 private void drawNavigation(Canvas c,WorldCamera cam){
  if(cam.large()){card(c,152*dp,8*dp,48*dp,27*dp);text(c,cam.overview||!cam.following?(zh?"跟随":"FOLLOW"):(zh?"全图":"OVERVIEW"),176*dp,26*dp,10,0xffb6dfcc);}
  if(surface().garden3D()&&cam.width>=3264){card(c,206*dp,8*dp,48*dp,27*dp);text(c,cam.detail?(zh?"远景":"WIDE"):(zh?"近景":"CLOSE"),230*dp,26*dp,10,0xffb6dfcc);}
  MiniMapLayout box=miniLayout();float x=box.left,y=box.top,w=box.width,h=box.height;card(c,x-3*dp,y-3*dp,w+6*dp,h+6*dp);
  if(miniMapId!=cam.id){if(miniBitmap!=null)miniBitmap.recycle();miniBitmap=null;try(java.io.InputStream in=getContext().getAssets().open(cam.id==1001?"garden3d/arena-image.png":"maps/"+cam.id+"-image.png")){BitmapFactory.Options o=new BitmapFactory.Options();o.inSampleSize=4;o.inPreferredConfig=Bitmap.Config.RGB_565;miniBitmap=BitmapFactory.decodeStream(in,null,o);}catch(java.io.IOException ignored){}miniMapId=cam.id;}
  if(miniBitmap!=null){c.save();c.scale((cam.flip&1)!=0?-1:1,(cam.flip&2)!=0?-1:1,x+w/2,y+h/2);p.setStyle(Paint.Style.FILL);p.setShader(null);p.setColor(Color.WHITE);c.drawBitmap(miniBitmap,null,new RectF(x,y,x+w,y+h),p);c.restore();}
  if(minimap!=null&&minimap.length>=5&&minimap[0]==0x4c575349)for(int k=0;k<minimap[4];k++){int at=5+k*4;if(at+3>=minimap.length)break;int t=minimap[at];float px=x+minimap[at+1]*w/cam.width,py=y+(cam.height-1-minimap[at+2])*h/cam.height;float radius=Math.min(2.4f,1.2f+(float)Math.sqrt(minimap[at+3])*.12f)*dp;p.setStyle(Paint.Style.FILL);p.setColor(0xe00c141e);c.drawCircle(px,py,radius+.7f*dp,p);p.setColor(TeamPalette.color(t));c.drawCircle(px,py,radius,p);}
  // Every actual pickup remains visible regardless of scouting or camera.
  for(int k=0;k<com.xenris.liquidwarsos.cloud.SnapshotItems.slots(data);k++){int at=com.xenris.liquidwarsos.cloud.SnapshotItems.offset(data,k);if(data[at]<0)continue;float px=x+data[at+1]*w/cam.width,py=y+(cam.height-1-data[at+2])*h/cam.height,r=3.2f*dp;p.setStyle(Paint.Style.FILL);p.setColor(0xf0101820);c.drawCircle(px,py,r+1.3f*dp,p);p.setColor(0xffffd46a);c.drawRect(px-r*.7f,py-r*.7f,px+r*.7f,py+r*.7f,p);p.setColor(0xfffff5cb);c.drawCircle(px,py,.85f*dp,p);}
  if(teleportReady()){text(c,zh?"点小地图传送 · 墙内不会消耗":"TAP MINIMAP TO TELEPORT · walls keep item",x+w/2,y-12*dp,11,0xffd7c0ff);if(data[208]>0){int e=209+(data[208]-1)*9;if(e+8<data.length&&data[e+1]==3&&data[e+2]==StaticBits.team&&data[e+8]==3&&data[0]-data[e+6]<2700){text(c,zh?"该位置不可用，请重选":"Unavailable — choose another floor point",x+w/2,y+h+18*dp,11,0xffffd093);}}}
  p.setStyle(Paint.Style.STROKE);p.setColor(0xffd2e9df);p.setStrokeWidth(1.2f*dp);c.drawRect(x+cam.left*w/cam.width,y+(cam.height-cam.bottom-cam.viewHeight)*h/cam.height,x+(cam.left+cam.viewWidth)*w/cam.width,y+(cam.height-cam.bottom)*h/cam.height,p);p.setStyle(Paint.Style.FILL);
 }
 private void drawClassicKings(Canvas c){
  if(modesSnap==null||modesSnap.length<20||modesSnap[0]!=TacticalModes.MAGIC||(modesSnap[1]&TacticalModes.FLAG_KING)==0)return;
  int tc=modesSnap[2];float pulse=1f+0.10f*(float)Math.sin(visualTime*0.006);
  for(int t=0;t<tc;t++){
   int base=20+t*6;if(base+5>=modesSnap.length||modesSnap[base+1]==0)continue;
   float kx=xx(modesSnap[base+2]),ky=yy(modesSnap[base+3]);
   if(kx<left-20*dp||kx>left+sw+20*dp||ky<top-20*dp||ky>top+sh+20*dp)continue;
   int crownCol=t==StaticBits.team?0xffffdc58:0xffff8a4c;
   float hpFrac=Math.max(0f,Math.min(1f,modesSnap[base+4]/(float)Math.max(1,modesSnap[base+5])));
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.8f*dp);p.setColor(crownCol);c.drawCircle(kx,ky,10.5f*dp*pulse,p);
   p.setStyle(Paint.Style.FILL);p.setColor(0xdd101c22);c.drawCircle(kx,ky,7.2f*dp,p);
   p.setColor(TeamPalette.color(t));c.drawCircle(kx,ky,5.6f*dp,p);
   p.setColor(crownCol);c.drawCircle(kx,ky,2.3f*dp,p);
   float bw=28*dp,bh=3.6f*dp,by=ky-15*dp;
   p.setColor(0xee0f1b22);c.drawRoundRect(kx-bw/2-dp,by-dp,kx+bw/2+dp,by+bh+dp,2*dp,2*dp,p);
   p.setColor(crownCol);c.drawRoundRect(kx-bw/2,by,kx-bw/2+bw*hpFrac,by+bh,1.5f*dp,1.5f*dp,p);
  }
 }
 @Override public boolean performClick(){super.performClick();return true;}
 public void showFrameOptions(){
  MyGLSurfaceView view=surface();if(view==null)return;LinearLayout list=new LinearLayout(getContext());list.setOrientation(1);list.setPadding((int)(20*dp),(int)(10*dp),(int)(20*dp),(int)(12*dp));
  TextView title=new TextView(getContext());title.setTypeface(font);title.setTextSize(20);title.setTextColor(0xffdce9e3);title.setText(zh?"画面帧率":"Frame rate");list.addView(title);
  TextView info=new TextView(getContext());info.setTypeface(font);info.setTextSize(12);info.setTextColor(0xffb5c9c0);float hz=view.getDisplay()==null?60:view.getDisplay().getRefreshRate();info.setText((zh?"当前屏幕 ":"Display ")+Math.round(hz)+" Hz\n"+(zh?"自动优先高刷。此处为目标上限，实际帧率由负载、温度及系统决定；降低上限可省电。对局速度不变。":"Auto prefers high refresh. This is a target limit; workload, heat and system policy control actual FPS. Lower limits save power. Game speed stays unchanged."));list.addView(info);
  AlertDialog dialog=new AlertDialog.Builder(getContext()).setView(list).setNegativeButton(zh?"返回":"Return",null).create();int pref=DisplayFrameRate.preference(getContext());
  for(int fps:DisplayFrameRate.choices(view.getDisplay())){Button button=new Button(getContext());button.setTypeface(font);button.setAllCaps(false);button.setText((pref==fps?"✓  ":"")+(fps==0?(zh?"自动 · 优先高刷":"Auto · high refresh"):fps+" FPS"));button.setTextColor(pref==fps?0xffb6dfcc:0xffd5dfda);button.setOnClickListener(v->{DisplayFrameRate.preference(getContext(),fps);view.refreshRate();invalidate();dialog.dismiss();});list.addView(button);}
  dialog.show();dialog.getButton(-2).setTypeface(font);dialog.getButton(-2).setTextColor(0xffa9d8c5);
 }
    public void showGuide(){
        if(surface().garden3D()){
            TextView info=new TextView(getContext());info.setTypeface(Typeface.createFromAsset(getContext().getAssets(),"fonts/NotoSansSC-Lobby400.ttf"));info.setTextSize(16);info.setPadding((int)(24*dp),(int)(20*dp),(int)(24*dp),(int)(20*dp));
            info.setText(zh?"3D 花园试玩 · 十倍新大陆\n\n新大陆面积为原图10倍。每局随机位置聚团出生，开局跟随己方。\n青绿为你的队伍，珊瑚橙为电脑。双方各1000颗。\n点选目的地，或长按拖动跟随；松手继续。左下切换画线，可指定绕行路线。分兵后分别选A、B、C下令。\n左上“跟随”拉近镜头，“全图”看整个战场；点击小地图查看其它位置；“近景/远景”切换观察尺度，不改变军团命令。\n圈内驻留约4秒占领，争夺时暂停收益。每2秒固定产兵，人口上限为初始的2倍；控点达到180分或歼灭对手获胜。\n本场景暂不刷随机道具。按返回键可暂停或退出，结算后可再来一局。":"3D MAINLAND · 10x AREA\n\nEach army starts as a compact cluster at a random clear location. Starts in follow view; OVERVIEW shows the mainland.\nJade is yours; coral is the computer. 1000 particles each.\nTap, hold and drag, or switch to DRAW. Orders continue after release. SPLIT enables separate A/B/C orders.\nFOLLOW zooms in; OVERVIEW shows the map. Tap the minimap to inspect. CLOSE/WIDE switches viewing scale without changing army orders.\nHold a site for 4 seconds; contests pause income. Production every 2 seconds, capped at twice the initial army. Win by 180 control points or elimination.\nRandom items are disabled. Back pauses or exits. Replay is available after the result.");
            new AlertDialog.Builder(getContext()).setView(info).setPositiveButton(zh?"返回":"Return",null).show();return;
        }
        ScrollView scroll=new ScrollView(getContext());LinearLayout list=new LinearLayout(getContext());list.setOrientation(LinearLayout.VERTICAL);list.setPadding((int)(16*dp),(int)(8*dp),(int)(16*dp),(int)(12*dp));scroll.addView(list);
        TextView intro=new TextView(getContext());intro.setTypeface(font);intro.setFontVariationSettings("'wght' 500");intro.setText(zh?"每波随机1至6件，强效果与反制成对出现，单数多一件防御道具。回溯每局最多刷一次。全部吞噬后才刷下一波，残血道具不会被定时替换。道具会阻挡粒子，拥有1200血量；围住边缘持续吞噬，逐渐变小，约2.1秒以上才生效，离开后保留残血；争夺时累计吞噬最多的存活队获得。点击或拖动地图设置触摸点，粒子跟随触摸点移动；松手保留落点。地图跟随己方粒子，按住边缘可持续引导移动；松手保留落点；支持五指点按。传送可直接点小地图；朋友点击底部卡片选队伍；冻结、净化、黑洞、半数蒸发进入右下角主动槽，随时一键释放。单机暂停时冻结计时，联机图鉴不暂停房间。":"Random1–6 per wave; powers have same-wave counters, with a defensive odd extra. Rewind appears once per match. Finish every pickup before the next wave; partial pickups never time out. Items block particles with solid bodies that shrink while devoured. They have 1200 HP and require at least 2.1 simulation seconds of devouring; progress stays when you leave. The living team with most contribution receives it. Tap or drag anywhere on the map to set touch targets. Particles follow the targets, which stay on release. The camera gently follows your army with a small look-ahead. Hold near the edge to keep guiding it. Release keeps the last destination. Up to five fingers are supported. Teleport directly through the minimap; Friend selects a team through the stored card; Freeze, Cleanse, Black Hole and Half Evaporate go into the bottom-right active bar. Solo pause freezes timers; network guide does not pause the room.");intro.setTextColor(0xffdce5de);list.addView(intro);
        final AlertDialog[] guideHolder=new AlertDialog[1];
        for(int i=0;i<icons.length;i++){
            if(i==23)continue;
            final int itemKind=i;
            LinearLayout row=new LinearLayout(getContext());row.setGravity(Gravity.CENTER_VERTICAL);row.setPadding(0,(int)(12*dp),0,(int)(12*dp));
            ImageView image=new ImageView(getContext());
            if(icons[i]!=null&&icons[i].getConstantState()!=null)image.setImageDrawable(icons[i].getConstantState().newDrawable());
            row.addView(image,new LinearLayout.LayoutParams((int)(44*dp),(int)(44*dp)));
            TextView label=new TextView(getContext());label.setTypeface(font);label.setFontVariationSettings("'wght' 500");label.setTextSize(14);label.setTextColor(0xffe7eee8);label.setPadding((int)(12*dp),0,(int)(8*dp),0);label.setText(String.format(java.util.Locale.ROOT,"%02d · %s\n",i+1,names[i])+descriptions[i]);row.addView(label,new LinearLayout.LayoutParams(0,ViewGroup.LayoutParams.WRAP_CONTENT,1));
            Button tryBtn=new Button(getContext());tryBtn.setAllCaps(false);tryBtn.setTypeface(font);tryBtn.setFontVariationSettings("'wght' 600");tryBtn.setTextSize(12);tryBtn.setTextColor(0xfff5e8c2);tryBtn.setText(BattleText.t("试用","Try"));tryBtn.setBackgroundColor(0xff2c5b4f);tryBtn.setPadding((int)(10*dp),(int)(4*dp),(int)(10*dp),(int)(4*dp));
            tryBtn.setOnClickListener(v->{if(guideHolder[0]!=null)guideHolder[0].dismiss();TacticalModes.launchSandbox(getContext(),itemKind);});
            row.addView(tryBtn,new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,(int)(34*dp)));
            list.addView(row);
        }
        TextView title=new TextView(getContext());title.setTypeface(font);title.setFontVariationSettings("'wght' 600");title.setTextSize(19);title.setPadding((int)(20*dp),(int)(16*dp),0,(int)(8*dp));title.setTextColor(0xfff0e5d0);title.setText(zh?"战场道具图鉴 · 支持沙盒试用":"Battlefield item guide · Sandbox try");
        AlertDialog d=new AlertDialog.Builder(getContext()).setCustomTitle(title).setView(scroll).setPositiveButton(zh?"返回对局":"Return",null).create();guideHolder[0]=d;d.show();d.getButton(AlertDialog.BUTTON_POSITIVE).setTextColor(0xffa9d8c5);d.getButton(AlertDialog.BUTTON_POSITIVE).setTypeface(font);d.getButton(AlertDialog.BUTTON_POSITIVE).setFontVariationSettings("'wght' 600");
    }
}
