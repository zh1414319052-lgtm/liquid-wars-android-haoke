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
 private static final float TOP_Y=5f,TOP_H=20f,TOP_GAP=3.5f,TOP_PAD=5f,TOP_R=6f;
 private int[] data,modesSnap;private boolean attached,guideTouch,frameTouch,audioTouch,aiming,cardTouch,mapTouch,sandboxTouch,speedTouch,pauseTouch;private int lastNonce=-1,lastKingEvent,lastFlankEvent,lastRoutEvent,netDelta3s;private String kingBanner="";private long kingBannerUntil;
 private float topLeftEndDp=108f,topRightStartDp=540f,sandboxL,sandboxR;
 private final float[] topBox=new float[2];
 private int lastFogVer=-1;private long lastFogPoll;private Bitmap fogBitmap;private int[] fogPixels;private byte[] fogGrid;private final Paint fogPaint=new Paint(Paint.FILTER_BITMAP_FLAG);
 private final float[] flankX=new float[2],flankY=new float[2];private final long[] flankAt=new long[2];private final int[] flankTier=new int[2];
 private static final String[] SHORT_ZH={"增殖","噬岩","冻结","传送","回溯","穿墙","无敌","蒸发","停战","抑增","封岩","暖流","空间","因果","相位","破盾","替命","独立","隐身","显影","冻结","净化","黑洞","蒸发"};
 private static final String[] SHORT_EN={"GROW","DIG","ICE","BLNK","RWND","PHSE","INVN","EVAP","TRCE","ANTI","SEAL","THAW","ANCH","LOCK","NAIL","BRK","WARD","FREE","CLOK","SCAN","ICE","CLNS","HOLE","EVAP"};
 private float left,top,sw,sh;
 // Use the same map-space conversion as unit orders, including the 2D
 // surface's letterbox. Keep one pointer for the entire placement.
 private int holeOrigin=-1, originAt=-1, holePointer=-1, holeEpoch;
 private boolean holePick,holeAllowed,holeCancel,holePreview;
 private int wellX,wellY;
 private float oldZoom=1f,retX,retY;
 private final Paint sight=new Paint(Paint.ANTI_ALIAS_FLAG);
 private final RectF sightBox=new RectF();

 boolean placingHole(){return holePick;}
 private boolean oldOverview,oldFollowing;
 private float oldCenterX,oldCenterY;
 int holeOrigin(){return holeOrigin;}
 private boolean expeditionHole(){return GardenSession.expeditionSeats>0;}
 private ExpeditionOverlay expeditionHud(){return ((View)getParent()).findViewById(R.id.expedition_overlay);}
 private boolean holeReady(){
  if(expeditionHole())return getParent()!=null&&expeditionHud()!=null&&expeditionHud().holeReady();
  return data!=null&&data.length>=209&&!spectator()&&data[13+StaticBits.team]>0&&data[207]<=0&&
    slots.count[ActiveSlots.BLACK_HOLE]>0&&slots.cooldown[ActiveSlots.BLACK_HOLE]<=0&&slots.frozen<=0;
 }
 private void syncHole(){
  if(data==null||data.length<209||slots.holeUntil<=data[0])holeOrigin=originAt=-1;
  else if(holeOrigin<0||originAt!=slots.holeStart||observedEpoch!=data[146]){
   originAt=slots.holeStart;
   holeOrigin=NativeInterface.blackHolePoint(originAt);
  }
  if(holePick&&(!holeReady()||data[146]!=holeEpoch))cancelHole();
 }
 private void redrawPicker(){
  invalidate();
  if(getParent() instanceof View){
   View root=(View)getParent();
   View tactical=root.findViewById(R.id.tactical_overlay),joy=root.findViewById(R.id.joystick_overlay);
   if(tactical!=null)tactical.invalidate();
   if(joy!=null)joy.invalidate();
   if(expeditionHud()!=null)expeditionHud().invalidate();
  }
 }
 void beginHole(){
  if(holePick||!holeReady()||getParent()==null)return;
  MyGLSurfaceView view=surface();
  if(view==null)return;
  holePick=true;holeEpoch=expeditionHole()?-1:data[146];holePointer=-1;holePreview=holeAllowed=holeCancel=false;
  WorldCamera cam=view.camera;
  oldZoom=cam.classicZoom;
  if(cam.large()){
   oldOverview=cam.overview;oldFollowing=cam.following;
   oldCenterX=cam.left+cam.viewWidth*.5f;oldCenterY=cam.bottom+cam.viewHeight*.5f;
   cam.endTouch();cam.overview=true;cam.following=false;
   cam.focus(cam.width*.5f,cam.height*.5f);
  }else cam.setClassicZoom(1f);
  view.applyCamera();
  redrawPicker();
 }
 public boolean cancelHole(){
  if(!holePick)return false;
  holePick=holePreview=holeAllowed=holeCancel=false;holePointer=-1;
  MyGLSurfaceView view=getParent() instanceof View?surface():null;
  if(view!=null){
   WorldCamera cam=view.camera;
   if(cam.large()){
    cam.overview=oldOverview;cam.following=oldFollowing;
    cam.focus(oldCenterX,oldCenterY);
   }else cam.setClassicZoom(oldZoom);
   view.applyCamera();
  }
  redrawPicker();
  return true;
 }
 private boolean cancelAt(float x,float y){return x>=0&&x<=75*dp&&y>=0&&y<=46*dp;}
 private void aimPoint(float x,float y){
  MyGLSurfaceView view=surface();
  retX=x;retY=y;holePreview=true;holeAllowed=false;
  if(view==null||cancelAt(x,y)||x<view.getLeft()||y<view.getTop()||x>=view.getRight()||y>=view.getBottom())return;
  if(!view.camera.onGround(x-view.getLeft(),y-view.getTop(),view.getWidth(),view.getHeight()))return;
  wellX=view.camera.mapX(x-view.getLeft(),view.getWidth());
  wellY=view.camera.mapY(y-view.getTop(),view.getHeight());
  holeAllowed=NativeInterface.canPlaceBlackHole(wellX,wellY);
  retX=view.getLeft()+view.camera.screenX(wellX,view.getWidth());
  retY=view.getTop()+view.camera.screenY(wellY,view.getHeight());
 }
 void holeTouch(MotionEvent ev){
  int action=ev.getActionMasked();
  if(action==MotionEvent.ACTION_CANCEL||ev.getPointerCount()!=1){
   holePointer=-1;holePreview=holeAllowed=holeCancel=false;invalidate();return;
  }
  float x=ev.getX(),y=ev.getY();
  if(action==MotionEvent.ACTION_DOWN){
   holePointer=ev.getPointerId(0);holeCancel=cancelAt(x,y);
   holePreview=holeAllowed=false;
  }
  if(ev.getPointerId(0)!=holePointer)return;
  if(!holeCancel)aimPoint(x,y);
  if(action==MotionEvent.ACTION_UP){
   holePointer=-1;
   if(holeCancel){
    if(cancelAt(x,y))cancelHole();
    holeCancel=false;
   }else if(holeAllowed&&holeReady()&&(expeditionHole()||holeEpoch==data[146])){
    if(expeditionHole())expeditionHud().placeHole(wellX,wellY);
    else{
     TacticalOverlay tc=((View)getParent()).findViewById(R.id.tactical_overlay);
     if(tc!=null)tc.placeHole(wellX,wellY);
    }
    cancelHole();
   }
  }
  invalidate();
 }
 void drawHoleSelection(Canvas c){
  float u=dp;
  int ink=holeAllowed?0xff88fff3:0xffff8196;
  if(holePreview){
   sight.setStyle(Paint.Style.FILL);sight.setColor(holeAllowed?0x5538207a:0x4ddf123c);
   c.drawCircle(retX,retY,19*u,sight);
   sight.setStyle(Paint.Style.STROKE);sight.setColor(0xc00b0c24);sight.setStrokeWidth(3*u);
   c.drawCircle(retX,retY,19*u,sight);
   sight.setStrokeWidth(1.4f*u);sight.setColor(ink);c.drawCircle(retX,retY,19*u,sight);
   c.save();c.translate(retX,retY);
   if(!holeAllowed)c.rotate(45);
   for(int i=0;i<4;i++){c.drawLine(0,holeAllowed?13*u:0,0,24*u,sight);c.rotate(90);}
   if(holeAllowed){sight.setStyle(Paint.Style.FILL);c.drawCircle(0,0,2.3f*u,sight);}
   c.restore();
  }
  sight.setStyle(Paint.Style.FILL);sight.setTextAlign(Paint.Align.CENTER);sight.setTextSize(12*u);
  sightBox.set(6*u,6*u,71*u,38*u);
  sight.setColor(holeCancel?0xdd50296c:0xbf15142c);c.drawRoundRect(sightBox,12*u,12*u,sight);
  sight.setColor(0xfff2eaff);c.drawText(zh?"× 取消":"× Cancel",38.5f*u,26*u,sight);
  if(!holePreview||!holeAllowed){
   String hint=holePreview?(zh?"此处无法释放，换个位置":"Choose open ground"):
     (zh?"黑洞 · 拖动选点，松手释放":"Black hole · Drag to aim and release to cast");
   float width=Math.max(20*u,getWidth()-165*u);
   sight.setTextSize(11*u);
   float tw=sight.measureText(hint);
   if(tw>width)sight.setTextSize(11*u*width/tw);
   float half=sight.measureText(hint)*.5f+9*u,cx=getWidth()*.5f;
   sightBox.set(cx-half,8*u,cx+half,35*u);
   sight.setColor(0xbb101327);c.drawRoundRect(sightBox,10*u,10*u,sight);
   sight.setColor(holePreview?ink:0xffe5ddff);c.drawText(hint,cx,25*u,sight);
  }
 }

 final JoystickCursor followCursor=new JoystickCursor();
 private boolean targetReady;private float targetX,targetY;private int observedEpoch=-1;
 private final short[] visibleX=empty(),visibleY=empty();
 private int[] minimap;private long lastSight;private boolean miniTeleport;private int miniNonce,miniPointer=-1,lastRejectSerial=-1;private MiniMapLayout gestureMini;
 private int lastCameraEvent,lastCameraTeleport;private long lastSnapshot,lastCameraRead;private int visualTime;private boolean miniTouch,cameraTouch,detailTouch,zoomTouch;private Bitmap miniBitmap;private int miniMapId=-1;
 // One vsync source shared with GL; expensive read-only HUD facts stay at ~30 Hz.
 void onDisplayFrame(long frameTime){if(GardenSession.expeditionSeats>0)return;if(!attached||!isShown())return;long now=frameTime/1000000L;boolean factsChanged=false;WorldCamera cam=surface().camera;
  if(lastSnapshot==0||now-lastSnapshot>=33){int[] next=NativeInterface.itemSnapshot();factsChanged=!Arrays.equals(data,next);data=next;modesSnap=NativeInterface.modesSnapshot();if(modesSnap!=null){factsChanged|=pollModesTelemetry(now);}slots.classic(data,StaticBits.team);syncHole();lastSnapshot=now;if(data!=null&&data.length>208){if(observedEpoch>=0&&observedEpoch!=data[146]){resetControl();lastFogVer=-1;if(!spectator()){int own=147+StaticBits.team*10;cam.relocate(data[own+2],data[own+3]);}}observedEpoch=data[146];if(data[13+StaticBits.team]<=0){resetControl();cam.following=false;}if(!spectator())for(int k=0;k<data[208];k++){int at=209+k*9;if(at+8>=data.length)break;int serial=data[at];if(serial>lastCameraEvent&&data[at+1]==3&&data[at+2]==StaticBits.team&&data[at+5]>0&&data[at+8]==2){resetControl();cam.relocate(data[at+3],data[at+4]);lastCameraTeleport=serial;}lastCameraEvent=Math.max(lastCameraEvent,serial);}}}
  if((cam.large()||cam.classicZoomed()||teleportReady())&&(lastSight==0||now-lastSight>=100)){minimap=NativeInterface.minimapSnapshot(spectator());lastSight=now;factsChanged=true;}
  visualTime=NativeInterface.playTimeMillis();if(!spectator()&&factsChanged)followArmy();if(targetReady&&!spectator())cam.followTarget(targetX,targetY);cam.frame(frameTime);if(!spectator())surface().refreshHeldTargets(this);surface().applyCamera();if(factsChanged||animated())invalidate();
 }
 private boolean pollModesTelemetry(long now){
  boolean changed=false;
  if(modesSnap.length>=20&&modesSnap[0]==TacticalModes.MAGIC){
   if(modesSnap[12]>0&&modesSnap[12]!=lastKingEvent){
    lastKingEvent=modesSnap[12];int win=modesSnap[14],fl=modesSnap[17];
    kingBanner=win==StaticBits.team?BattleText.t("擒王成功！收编敌军 +"+fl+" 颗","King Captured! +"+fl):BattleText.t(Util.teamToNameString(getContext(),win)+" 擒王成功！+"+fl,Util.teamToNameString(getContext(),win)+" captured a King! +"+fl);
    kingBannerUntil=android.os.SystemClock.uptimeMillis()+3400;surface().audio().play(AudioEvents.ITEM);changed=true;
   }
   int tc=modesSnap[2],tail=20+tc*6;
   if(modesSnap.length>=tail+12&&modesSnap[tail]==TacticalModes.TELEMETRY_MAGIC){
    int fs=modesSnap[tail+1];
    if(fs>0&&fs!=lastFlankEvent){lastFlankEvent=fs;int slot=flankAt[0]<=flankAt[1]?0:1;flankX[slot]=modesSnap[tail+3];flankY[slot]=modesSnap[tail+4];flankTier[slot]=modesSnap[tail+6];flankAt[slot]=android.os.SystemClock.uptimeMillis();changed=true;}
    netDelta3s=modesSnap[tail+7];
    int rs=modesSnap[tail+8];
    if(rs>0&&rs!=lastRoutEvent){lastRoutEvent=rs;int loser=modesSnap[tail+9];kingBanner=BattleText.t(Util.teamToNameString(getContext(),loser)+" 残兵士气溃散归降！",Util.teamToNameString(getContext(),loser)+" stragglers routed!");kingBannerUntil=android.os.SystemClock.uptimeMillis()+2600;changed=true;}
   }
  }
  if(!spectator()&&!surface().garden3D()&&modesSnap.length>=2&&modesSnap[0]==TacticalModes.MAGIC&&(modesSnap[1]&TacticalModes.FLAG_FOG)!=0&&(now-lastFogPoll>=80||lastFogVer<0)){
   lastFogPoll=now;byte[] fb=NativeInterface.godotFog(lastFogVer);
   if(fb!=null&&fb.length>=4+128*80){
    lastFogVer=(fb[0]&255)|((fb[1]&255)<<8)|((fb[2]&255)<<16)|((fb[3]&255)<<24);
    if(fogGrid==null)fogGrid=new byte[128*80];
    if(fogPixels==null)fogPixels=new int[128*80];
    System.arraycopy(fb,4,fogGrid,0,128*80);
    for(int r=0;r<80;r++){int sy=79-r;for(int c0=0;c0<128;c0++){int v=fogGrid[sy*128+c0]&255;int a=v>=245?0:Math.min(234,Math.round((255-v)*0.94f));fogPixels[r*128+c0]=(a<<24)|0x000a151d;}}
    if(fogBitmap==null)fogBitmap=Bitmap.createBitmap(128,80,Bitmap.Config.ARGB_8888);
    fogBitmap.setPixels(fogPixels,0,128,0,0,128,80);changed=true;
   }
  }
  return changed;
 }
 private boolean animated(){
  if(data==null||data.length<209)return false;
  com.xenris.liquidwarsos.activities.GameActivity ga=soloActivity();
  if(ga!=null&&ga.isTacticalPaused())return true;
  long up=android.os.SystemClock.uptimeMillis();
  if(up-flankAt[0]<900||up-flankAt[1]<900)return true;
  if(modesSnap!=null&&modesSnap.length>=12&&modesSnap[0]==TacticalModes.MAGIC&&modesSnap[6]>0)return true;
  if(slots.holeUntil>visualTime||com.xenris.liquidwarsos.cloud.SnapshotItems.count(data)>0||data[207]>0)return true;
  for(int team=0;team<6;team++)for(int kind=0;kind<20;kind++)if(data[25+team*20+kind]>0)return true;
  for(int k=0;k<data[208];k++){int at=209+k*9;if(at+8>=data.length)break;int age=visualTime-data[at+6];if(age>=0&&age<=2200)return true;}
  return false;
 }
 public ItemOverlay(Context c,AttributeSet a){super(c,a);slots=new ActiveSlots(c);blackHole=new BlackHoleVisual(c);dp=getResources().getDisplayMetrics().density;zh="zh".equals(getResources().getConfiguration().getLocales().get(0).getLanguage());names=Arrays.copyOf(getResources().getStringArray(R.array.item_names),24);names[21]=zh?"时序净化":"Cleanse";names[20]=zh?"时间冻结":"Time freeze";names[22]=BattleText.t("黑洞","Black hole");names[23]=BattleText.t("半数蒸发","Half Evaporate");descriptions=Arrays.copyOf(getResources().getStringArray(R.array.item_descriptions),24);descriptions[20]=BattleText.t("最多存10个。冻结所有敌军5秒，冷却30秒。重复冻结不延长，解冻后免冻5秒。","Stacks to 10. Freezes all enemies for 5 seconds. Recasting cannot extend a freeze. Thawed units are immune for 5 seconds. Cooldown 30 seconds.");
 descriptions[21]=BattleText.t("冻结时也能用。全军解冻并免冻5秒，冷却8秒。也可提前预防或摆脱本次黑洞的吸引。","Usable while frozen. Thaws your army, grants 5 seconds of freeze immunity and frees your units from the current black hole. Cooldown 8 seconds.");
 descriptions[22]=BattleText.t(BuildConfig.SHOALS?
 "点黑洞后在战场拖动选点，松手释放。点取消或返回不消耗。":
 "点击在地图中心释放。", BuildConfig.SHOALS?
 "Tap Black Hole, then drag on the field and release to cast. Cancel or go back to keep the charge. ":
 "Tap to cast at the map center. ")+BattleText.t(
 "持续5秒，含1.5秒预警。敌我都会被吸入，越靠近吸力越强。障碍会挡住粒子，进入核心即消失，净化可以脱离。最多存10个。",
 "Lasts 5 seconds including a 1.5-second warning. Both armies are pulled in, faster near the core. Walls block particles. The core destroys them. Cleanse frees your army. Stacks to 10.");
 descriptions[23]=BattleText.t("拾取入右下角主动槽，最多10个。一键释放立即削减场上所有非无敌敌军一半数量（50%，保留王核，替命符可挡一次），冷却45秒。经典模式与3D远征同样生效。","Stacks to 10 in the active bar. Tap to instantly evaporate 50% of every non-invincible enemy army (preserves Kings; Death Ward blocks once), 45s cooldown. Works identically in Classic and 3D.");font=Typeface.createFromAsset(c.getAssets(),"fonts/NotoSansSC-Intro.ttf");p.setTypeface(font);fx.p.setTypeface(font);fx.zh=zh;fx.symbols=icons;p.setFontVariationSettings("'wght' 500");int[] ids={R.drawable.item_00,R.drawable.item_01,R.drawable.item_02,R.drawable.item_03,R.drawable.item_04,R.drawable.item_05,R.drawable.item_06,R.drawable.item_07,R.drawable.item_08,R.drawable.item_09,R.drawable.item_10,R.drawable.item_11,R.drawable.item_12,R.drawable.item_13,R.drawable.item_14,R.drawable.item_15,R.drawable.item_16,R.drawable.item_17,R.drawable.item_18,R.drawable.item_19};for(int i=0;i<20;i++)icons[i]=c.getDrawable(ids[i]);icons[20]=c.getDrawable(R.drawable.item_02);icons[21]=c.getDrawable(R.drawable.item_11);if(slots.blackHoleIcon()!=null){android.graphics.drawable.BitmapDrawable icon=new android.graphics.drawable.BitmapDrawable(getResources(),slots.blackHoleIcon());icon.setFilterBitmap(false);icons[22]=icon;}icons[23]=c.getDrawable(R.drawable.item_07);setContentDescription(zh?"触屏移动、道具与目标选择":"Touch movement and item targeting");}
 @Override protected void onAttachedToWindow(){super.onAttachedToWindow();attached=true;lastSnapshot=0;}
 @Override protected void onDetachedFromWindow(){cancelHole();releasePointerGesture();attached=false;super.onDetachedFromWindow();}
 private MyGLSurfaceView surface(){return ((View)getParent()).findViewById(R.id.mySurfaceView);}
 int[] facts(){return data;}
 int[] minimapFacts(){return minimap;}
 int pendingNonce(){return nonce();}
 String itemName(int kind){return kind>=0&&kind<names.length?names[kind]:"道具";}
 void chooseMapTeleport(int x,int y,int token){if(teleportReady()&&nonce()==token)choose(x,y);}
 boolean blocksTactical(float x,float y){if(GardenSession.expeditionSeats>0)return ((ExpeditionOverlay)((View)getParent()).findViewById(R.id.expedition_overlay)).blocks(x,y);WorldCamera c=surface().camera;if(c.large()&&((ExpeditionOverlay)((View)getParent()).findViewById(R.id.expedition_overlay)).blocks(x,y))return true;return (!c.large()&&isSandboxRespawn(x,y))||(!c.large()&&hitActiveSlot(x,y)>=0)||topControl(x,y)>=0||aiming||(!c.large()&&(teleportReady()||c.classicZoomed())&&miniLayout().contains(x,y))||(teleportReady()&&y>getHeight()-80*dp)||(data!=null&&data.length>208&&data[147+StaticBits.team*10]>0&&y>getHeight()-68*dp&&Math.abs(x-getWidth()/2f)<controlCardWidth()/2);}
 private boolean isSandboxMode(){return modesSnap!=null&&modesSnap.length>=20&&modesSnap[0]==TacticalModes.MAGIC&&(modesSnap[1]&TacticalModes.FLAG_SANDBOX)!=0&&modesSnap[19]>=0;}
 private boolean isNoItemsMode(){return modesSnap!=null&&modesSnap.length>=2&&modesSnap[0]==TacticalModes.MAGIC&&(modesSnap[1]&TacticalModes.FLAG_NO_ITEMS)!=0;}
 private boolean isSandboxRespawn(float x,float y){if(!isSandboxMode()||sandboxR<=sandboxL)return false;float xd=x/dp,yd=y/dp;return yd>=TOP_Y&&yd<=TOP_Y+TOP_H&&xd>=sandboxL&&xd<=sandboxR;}
 float topRowClearLeftDp(){return topLeftEndDp;}
 float topRowClearRightDp(){return topRightStartDp;}
 private float hudAlpha(){View parent=(View)getParent();boolean touching=(parent instanceof BattleTouchLayout&&((BattleTouchLayout)parent).isBattleTouching());if(!touching&&parent!=null){TacticalOverlay to=parent.findViewById(R.id.tactical_overlay);if(to!=null&&to.isBattleActive())touching=true;}return (touching&&BattleVisualPrefs.isHudAutoFade(getContext()))?0.26f:1f;}
 boolean isAiming(){return aiming||holePick;}
 int hitActiveSlot(float x,float y){
  if(spectator()||getWidth()<=0||getHeight()<=0)return -1;
  MyGLSurfaceView v=surface();if(v==null)return -1;
  if(GardenSession.expeditionSeats>0||v.camera.large()){
   ExpeditionOverlay exp=((View)getParent()).findViewById(R.id.expedition_overlay);
   return exp==null?-1:exp.hitUsableActiveSlot(x,y);
  }
  if(isNoItemsMode()&&!slots.hasAnyStockOrStatus())return -1;
  return slots.hitUsable(x/dp,y/dp,getWidth()/dp,getHeight()/dp);
 }
 boolean isHudControl(float x,float y){
  if(GardenSession.expeditionSeats>0)return false;
  MyGLSurfaceView v=surface();if(v==null)return false;
  WorldCamera c=v.camera;
  return (!c.large()&&isSandboxRespawn(x,y))||topControl(x,y)>=0||aiming||(!c.large()&&(teleportReady()||c.classicZoomed())&&miniLayout().contains(x,y))||(teleportReady()&&y>getHeight()-80*dp)||(data!=null&&data.length>208&&data[147+StaticBits.team*10]>0&&y>getHeight()-68*dp&&Math.abs(x-getWidth()/2f)<controlCardWidth()/2);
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
 public void resetControl(){cancelHole();followCursor.clear();releasePointerGesture();surface().camera.clearTarget();lastSight=0;aiming=false;miniTouch=false;miniPointer=-1;targetReady=false;Arrays.fill(visibleX,(short)-1);Arrays.fill(visibleY,(short)-1);invalidate();}
 public void noteTargets(short[] x,short[] y){if(x[0]<0||y[0]<0){resetControl();return;}followCursor.bounds(surface().camera.width,surface().camera.height);followCursor.target(x[0],y[0]);targetReady=true;targetX=x[0];targetY=y[0];System.arraycopy(x,0,visibleX,0,5);System.arraycopy(y,0,visibleY,0,5);surface().camera.touchTarget(targetX,targetY);invalidate();}
 void keepPrimaryTarget(){Arrays.fill(visibleX,1,5,(short)-1);Arrays.fill(visibleY,1,5,(short)-1);}
 void noteJoystickTarget(int x,int y){
  // Shared with noteTargets; do not round the cursor's sub-cell accumulator here.
  keepPrimaryTarget();visibleX[0]=(short)x;visibleY[0]=(short)y;targetReady=true;targetX=x;targetY=y;
  surface().camera.touchTarget(x,y);invalidate();
 }
 void drawFollowTargets(Canvas c){
  if(spectator())return;MyGLSurfaceView v=surface();
  TacticalOverlay to=((View)getParent()).findViewById(R.id.tactical_overlay);
  if(to!=null&&to.hasFlags())return;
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
 private void card(Canvas c,float x,float y,float w,float h){hudCard(c,x,y,w,h,1f);}
 private void hudCard(Canvas c,float x,float y,float w,float h,float ha){cardStyled(c,x,y,w,h,BattleHudLayout.scaleAlpha(0x3a0b1820,ha),BattleHudLayout.scaleAlpha(0x3e326070,ha),TOP_R*dp);}
 private void hudText(Canvas c,String s,float x,float y,float size,int color,float ha){p.setShadowLayer(0.9f*dp,0,0.5f*dp,BattleHudLayout.scaleAlpha(0x88000000,ha));text(c,s,x,y,size,BattleHudLayout.scaleAlpha(color,ha));p.clearShadowLayer();}
 private void cardStyled(Canvas c,float x,float y,float w,float h,int fill,int stroke,float r){p.setShader(null);p.setStyle(Paint.Style.FILL);p.setColor(fill);c.drawRoundRect(x,y,x+w,y+h,r,r,p);if(stroke!=0){p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(Math.max(0.8f,0.8f*dp));p.setColor(stroke);c.drawRoundRect(x,y,x+w,y+h,r,r,p);p.setStyle(Paint.Style.FILL);}}
 private void icon(Canvas c,int k,float x,float y,float radius){Drawable d=icons[k];if(d==null)return;d.setBounds(Math.round(x-radius),Math.round(y-radius),Math.round(x+radius),Math.round(y+radius));d.draw(c);}
 private com.xenris.liquidwarsos.activities.GameActivity soloActivity(){
  android.app.Activity a=DisplayFrameRate.activity(getContext());
  return (a instanceof com.xenris.liquidwarsos.activities.GameActivity)?(com.xenris.liquidwarsos.activities.GameActivity)a:null;
 }
 private boolean fogEnabledForViewer(){
  return !spectator()&&!surface().garden3D()&&data!=null&&data.length>19&&data[13+StaticBits.team]>0
          &&modesSnap!=null&&modesSnap.length>=2&&modesSnap[0]==TacticalModes.MAGIC
          &&(modesSnap[1]&TacticalModes.FLAG_FOG)!=0;
 }
 private boolean fogVisibleAt(int wx,int wy,WorldCamera cam){
  if(!fogEnabledForViewer()||fogGrid==null||cam.width<=0||cam.height<=0)return true;
  int gx=Math.max(0,Math.min(127,wx*128/cam.width));
  int gy=Math.max(0,Math.min(79,wy*80/cam.height));
  return (fogGrid[gy*128+gx]&255)>=180;
 }
 private static int itemCategoryColor(int k){
  if(k==2||k==12||k==13||k==14||k==20)return 0xff62d8ff;
  if(k==7||k==15||k==23)return 0xffff6b74;
  if(k==22||k==3||k==4||k==5)return 0xffc68cff;
  if(k==0||k==1||k==8)return 0xff66eb9c;
  return 0xffffde73;
 }
 /** Single source of truth for top-right interactive pill bounds (in dp). Returns leftmost edge (dp). */
 private float topRightLayout(int queryId,float wDp,float[] out){
  float cur=wDp-TOP_PAD;
  MyGLSurfaceView v=surface();boolean g3d=v!=null&&v.garden3D();boolean solo=soloActivity()!=null;boolean spec=spectator();
  int[] ids={2,1,0,6,7,8};
  float[] ws={zh?46f:50f,zh?40f:44f,24f,35f,29f,25f};
  for(int i=0;i<ids.length;i++){
   int id=ids[i];
   if(id==6&&(g3d||spec))continue;
   if((id==7||id==8)&&(g3d||!solo))continue;
   float r=cur,l=r-ws[i];
   if(out!=null&&id==queryId){out[0]=l;out[1]=r;}
   cur=l-TOP_GAP;
  }
  return cur+TOP_GAP;
 }
 int topControl(float x,float y){
  MyGLSurfaceView v=surface();if(v==null||v.camera.large())return -1;
  float xd=x/dp,yd=y/dp,w=getWidth()/dp;
  if(yd<TOP_Y||yd>TOP_Y+TOP_H)return -1;
  int[] ids={2,1,0,6,7,8};
  for(int id:ids){topBox[0]=topBox[1]=-1f;topRightLayout(id,w,topBox);if(topBox[1]>topBox[0]&&xd>=topBox[0]&&xd<=topBox[1])return id;}
  // Top-left status pills are display-only and pass touches straight through to the battlefield.
  return -1;
 }
 private void audioButton(Canvas c,float leftDp,float wDp,float ha){
  float cx=(leftDp+wDp*0.5f)*dp,cy=(TOP_Y+TOP_H*0.5f)*dp;
  hudCard(c,leftDp*dp,TOP_Y*dp,wDp*dp,TOP_H*dp,ha);
  p.setShader(null);p.setColor(BattleHudLayout.scaleAlpha(surface().audio().enabled()?0xd0b6dfcc:0xb08a999b,ha));p.setStyle(Paint.Style.FILL);
  Path speaker=new Path();speaker.moveTo(cx-7.5f*dp,cy-2.4f*dp);speaker.lineTo(cx-4.2f*dp,cy-2.4f*dp);speaker.lineTo(cx-0.4f*dp,cy-5.8f*dp);speaker.lineTo(cx-0.4f*dp,cy+5.8f*dp);speaker.lineTo(cx-4.2f*dp,cy+2.4f*dp);speaker.lineTo(cx-7.5f*dp,cy+2.4f*dp);speaker.close();c.drawPath(speaker,p);
  p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.3f*dp);
  if(surface().audio().enabled()){c.drawArc(cx-2.6f*dp,cy-4.2f*dp,cx+4.8f*dp,cy+4.2f*dp,-60,120,false,p);c.drawArc(cx-3.8f*dp,cy-7.0f*dp,cx+8.2f*dp,cy+7.0f*dp,-55,110,false,p);}
  else{c.drawLine(cx+2.2f*dp,cy-3.2f*dp,cx+7.4f*dp,cy+3.2f*dp,p);c.drawLine(cx+2.2f*dp,cy+3.2f*dp,cx+7.4f*dp,cy-3.2f*dp,p);}
  p.setStyle(Paint.Style.FILL);
 }
 @Override protected void onDraw(Canvas c){super.onDraw(c);if(GardenSession.expeditionSeats>0)return;if(data==null||data.length<209)return;View surface=surface();if(surface==null)return;left=surface.getLeft();top=surface.getTop();sw=surface.getWidth();sh=surface.getHeight();View intro=((View)getParent()).findViewById(R.id.match_intro);if(intro!=null&&intro.getVisibility()==VISIBLE)return;
  WorldCamera cam=surface().camera;fx.viewer=StaticBits.team;fx.all=spectator();fx.worldWidth=cam.width;fx.worldHeight=cam.height;fx.space(left-cam.left/cam.viewWidth*sw,top+(cam.bottom+cam.viewHeight-cam.height)/cam.viewHeight*sh,sw*cam.width/cam.viewWidth,sh*cam.height/cam.viewHeight,dp,visualTime);fx.viewportLeft=left;fx.viewportTop=top;fx.viewportWidth=sw;fx.viewportHeight=sh;c.save();c.clipRect(left,top,left+sw,top+sh);fx.draw(c,data);if(slots.holeUntil>visualTime&&holeOrigin>=0)blackHole.drawAt(c,cam,left,top,sw,sh,dp,visualTime,slots.holeStart,slots.holeUntil,slots.holeAbsorbed,slots.lastHoleAbsorb,holeOrigin>>>16,holeOrigin&65535);
  boolean fogOn=fogEnabledForViewer();
  for(int k=0;k<com.xenris.liquidwarsos.cloud.SnapshotItems.slots(data);k++){int at=com.xenris.liquidwarsos.cloud.SnapshotItems.offset(data,k),kind=data[at];if(kind<0||kind>=icons.length)continue;if(fogOn&&!fogVisibleAt(data[at+1],data[at+2],cam))continue;float x=xx(data[at+1]),y=yy(data[at+2]);int hp=com.xenris.liquidwarsos.cloud.SnapshotItems.hp(data,k),maxHp=com.xenris.liquidwarsos.cloud.SnapshotItems.maxHp(data,k),body=pickupRadius(hp);float rx=body*sw/cam.viewWidth,ry=body*sh/cam.viewHeight,radius=Math.min(rx,ry);float visR=Math.max(12*dp,Math.min(28*dp,radius*1.28f));if(x<left-visR-12*dp||x>left+sw+visR+12*dp||y<top-visR-12*dp||y>top+sh+visR+12*dp)continue;int catCol=itemCategoryColor(kind);p.setStyle(Paint.Style.FILL);p.setColor(0xd20d1a22);c.drawCircle(x,y,visR,p);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(2.0f*dp);p.setColor(catCol);c.drawCircle(x,y,visR,p);if(kind!=BlackHoleVisual.CLASSIC_PICKUP)fx.pickup(c,kind,x,y,visR);icon(c,kind,x,y,Math.max(dp,visR-2.5f*dp));fx.devour(c,kind,x,y,rx,ry,hp,maxHp,com.xenris.liquidwarsos.cloud.SnapshotItems.leader(data,k),com.xenris.liquidwarsos.cloud.SnapshotItems.devouring(data,k),data);drawHealth(c,k,x,y-visR-9*dp);String lbl=kind<SHORT_ZH.length?(zh?SHORT_ZH[kind]:SHORT_EN[kind]):"";if(!lbl.isEmpty()){p.setTextSize(8.5f*dp);float lw=p.measureText(lbl)+8*dp;p.setStyle(Paint.Style.FILL);p.setColor(0xdc0b161e);c.drawRoundRect(x-lw/2,y+visR+1.5f*dp,x+lw/2,y+visR+13*dp,4*dp,4*dp,p);text(c,lbl,x,y+visR+10.5f*dp,8.5f,catCol);}}
  drawClassicKings(c);
  if(fogOn&&fogBitmap!=null&&cam.width>0&&cam.height>0){
   int sl=Math.max(0,Math.min(127,(int)Math.floor(cam.left*128f/cam.width)));
   int sr=Math.max(sl+1,Math.min(128,(int)Math.ceil((cam.left+cam.viewWidth)*128f/cam.width)));
   int st=Math.max(0,Math.min(79,(int)Math.floor((cam.height-cam.bottom-cam.viewHeight)*80f/cam.height)));
   int sb=Math.max(st+1,Math.min(80,(int)Math.ceil((cam.height-cam.bottom)*80f/cam.height)));
   c.drawBitmap(fogBitmap,new Rect(sl,st,sr,sb),new RectF(left,top,left+sw,top+sh),fogPaint);
  }
  drawStormAndStragglers(c,cam,fogOn);
  drawFlankTags(c);

  c.restore();
  if(holePick){drawHoleSelection(c);return;}
  float ha=hudAlpha();float wDp=getWidth()/dp;
  float topMidY=(TOP_Y+TOP_H*0.5f+2.8f)*dp;
  boolean hasGeneChip=false;
  if(!cam.large()){
   topRightStartDp=topRightLayout(-1,wDp,null);
   boolean sandbox=isSandboxMode();
   boolean noItems=isNoItemsMode()||data[1]==Integer.MAX_VALUE;
   String leftText=sandbox?(BattleText.t("沙盒 · ","Sandbox · ")+itemName(modesSnap[19])):(surface().garden3D()?"3D · "+data[13+StaticBits.team]+(zh?"颗":" units"):noItems?(zh?"无道具 · ":"Pure · ")+data[3]:(com.xenris.liquidwarsos.cloud.SnapshotItems.count(data)>0?(zh?"余 ":"Left ")+com.xenris.liquidwarsos.cloud.SnapshotItems.count(data)+(zh?"件":""):(data[2]==0?(zh?"首波 ":"Wave ")+Math.max(0,(data[1]-data[0]+999)/1000)+"s":(zh?"下波就绪":"Wave ready")))+" · "+data[3]);
   p.setTextSize(8.0f*dp);float leftW=Math.min(136f,Math.max(66f,p.measureText(leftText)/dp+11f));
   hudCard(c,TOP_PAD*dp,TOP_Y*dp,leftW*dp,TOP_H*dp,ha);
   hudText(c,leftText,(TOP_PAD+leftW*0.5f)*dp,topMidY,8.0f,0xc8dce6e1,ha);
   float extraX=TOP_PAD+leftW+TOP_GAP;
   if(!sandbox&&!spectator()&&Math.abs(netDelta3s)>=3){
    String dt=(zh?"3秒 ":"3s ")+(netDelta3s>0?"+":"")+netDelta3s;
    p.setTextSize(7.8f*dp);float dw=p.measureText(dt)/dp+10f;
    if(extraX+dw<topRightStartDp-8f){
     hudCard(c,extraX*dp,TOP_Y*dp,dw*dp,TOP_H*dp,ha);
     hudText(c,dt,(extraX+dw*0.5f)*dp,topMidY,7.8f,netDelta3s>0?0xd079f0a8:0xd0ff8a7a,ha);
     extraX+=dw+TOP_GAP;
    }
   }
   if(!sandbox&&modesSnap!=null&&modesSnap.length>=12&&modesSnap[0]==TacticalModes.MAGIC&&(modesSnap[1]&TacticalModes.FLAG_TERRAIN_STORM)!=0&&modesSnap[6]>0){
    String st=modesSnap[6]==1?((zh?"风暴 ":"Storm ")+((modesSnap[11]+999)/1000)+"s"):(zh?"风暴收缩":"Storm!");
    p.setTextSize(7.8f*dp);float stw=p.measureText(st)/dp+10f;
    if(extraX+stw<topRightStartDp-8f){
     boolean shrinking=modesSnap[6]==2;
     cardStyled(c,extraX*dp,TOP_Y*dp,stw*dp,TOP_H*dp,BattleHudLayout.scaleAlpha(shrinking?0x504a1e1e:0x3e382a10,ha),BattleHudLayout.scaleAlpha(shrinking?0x98e86f68:0x88f5c45e,ha),TOP_R*dp);
     hudText(c,st,(extraX+stw*0.5f)*dp,topMidY,7.8f,shrinking?0xdcffb8b0:0xdcf5c45e,ha);
     extraX+=stw+TOP_GAP;
    }
   }
   if(sandbox){
    float sbw=52f;sandboxL=extraX;sandboxR=extraX+sbw;
    cardStyled(c,sandboxL*dp,TOP_Y*dp,sbw*dp,TOP_H*dp,BattleHudLayout.scaleAlpha(0x52153b32,ha),BattleHudLayout.scaleAlpha(0x944ce0a8,ha),TOP_R*dp);
    hudText(c,BattleText.t("再刷 1 个","Spawn +1"),(sandboxL+sbw*0.5f)*dp,topMidY,8.0f,0xdc4ce0a8,ha);
    extraX=sandboxR+TOP_GAP;
   }else{
    sandboxL=sandboxR=0f;
    if(modesSnap!=null&&modesSnap.length>=26&&modesSnap[0]==TacticalModes.MAGIC&&(modesSnap[1]&TacticalModes.FLAG_GENE)!=0){
     int ownGene=modesSnap[20+StaticBits.team*6];
     if(ownGene>0){
      String gt=BattleText.t("基因 · ","Gene · ")+TacticalModes.geneName(ownGene);
      p.setTextSize(7.5f*dp);float gw=p.measureText(gt)/dp+11f;
      hudCard(c,TOP_PAD*dp,(TOP_Y+TOP_H+3f)*dp,gw*dp,15.5f*dp,ha);
      hudText(c,gt,(TOP_PAD+gw*0.5f)*dp,(TOP_Y+TOP_H+13.4f)*dp,7.5f,(TacticalModes.geneColor(ownGene)&0xffffff)|0xcc000000,ha);
      hasGeneChip=true;
     }
    }
   }
   topLeftEndDp=extraX-TOP_GAP;
   topBox[0]=topBox[1]=-1f;topRightLayout(2,wDp,topBox);
   float gl=topBox[0],gw=topBox[1]-topBox[0];
   hudCard(c,gl*dp,TOP_Y*dp,gw*dp,TOP_H*dp,ha);
   hudText(c,surface().garden3D()?(zh?"玩法":"GUIDE"):(zh?"道具图鉴":"ITEMS"),(gl+gw*0.5f)*dp,topMidY,zh?8.0f:7.6f,0xc8ede2c7,ha);
  }else{sandboxL=sandboxR=0f;}
  TacticalOverlay toRef=((View)getParent()).findViewById(R.id.tactical_overlay);
  float conqBotDp=toRef!=null?toRef.conquestBannerBottomDp():0f;
  if(android.os.SystemClock.uptimeMillis()<kingBannerUntil&&!kingBanner.isEmpty()){
   com.xenris.liquidwarsos.activities.GameActivity gaK=soloActivity();
   boolean isTp=gaK!=null&&gaK.isTacticalPaused();
   float ky=(conqBotDp>0f?(isTp?conqBotDp+24.5f:conqBotDp+3.5f):(isTp?50f:29f))*dp;
   p.setTextSize(9.5f*dp);float bw=Math.min(getWidth()-30*dp,p.measureText(kingBanner)+22*dp);
   cardStyled(c,getWidth()/2f-bw/2,ky,bw,19*dp,BattleHudLayout.scaleAlpha(0x64241c0d,ha),BattleHudLayout.scaleAlpha(0xa8f5c45e,ha),6*dp);
   hudText(c,kingBanner,getWidth()/2f,ky+13f*dp,9.5f,0xdcf7e8b5,ha);
  }
  if(!cam.large()&&(teleportReady()||cam.classicZoomed()))drawNavigation(c,cam);
  if(data[6]>0&&data[7]>=0&&data[7]<names.length&&!fx.hidden(data,data[8])&&data[0]-data[12]<2700){int kind=data[7],team=data[8];String title=Util.teamToNameString(getContext(),team)+" · "+names[kind];if(kind==0)title+=" +"+data[11];if(kind==23&&data[11]>0)title+=(zh?" · 削减敌军 -":" · -")+data[11]+(zh?"颗":"");if((kind==7||kind==8)&&data[208]>0){int at=209+(data[208]-1)*9,target=data[at+7];if(target>=0&&target<6)title+=(kind==7?(zh?" · 蒸发 ":" · halved "):(zh?" · 停战 ":" · ceasefire "))+Util.teamToNameString(getContext(),target)+(kind==7&&data[11]>0?" -"+data[11]:"");}if(data[11]<0){boolean retry=(kind==3||kind==7||kind==8)&&data[147+team*10]==kind;title=names[kind]+(retry?(zh?" · 目标不可用，请重选":" · TARGET UNAVAILABLE"):(zh?" · 已被克制":" · COUNTERED"));}p.setTextSize(9.5f*dp);float w=Math.min(getWidth()-(cam.large()?420:260)*dp,p.measureText(title)+18*dp),x=getWidth()/2f;float py=(conqBotDp>0f?conqBotDp+3.5f:TOP_Y)*dp;cardStyled(c,x-w/2,py,w,19*dp,BattleHudLayout.scaleAlpha(0x520c1922,ha),BattleHudLayout.scaleAlpha(0x48326070,ha),6*dp);hudText(c,title,x,py+12.8f*dp,9.5f,(TeamPalette.color(team)&0xffffff)|0xdc000000,ha);}
  if(!spectator()&&!cam.large()&&(!isNoItemsMode()||slots.hasAnyStockOrStatus())){c.save();c.scale(dp,dp);slots.draw(c,wDp,getHeight()/dp,ha);c.restore();}
  if(!cam.large()){
   com.xenris.liquidwarsos.activities.GameActivity ga=soloActivity();
   if(!surface().garden3D()&&ga!=null){
    boolean tp=ga.isTacticalPaused();
    topBox[0]=topBox[1]=-1f;topRightLayout(8,wDp,topBox);
    float px=topBox[0]*dp,pw=(topBox[1]-topBox[0])*dp,pcx=px+pw*0.5f,pcy=(TOP_Y+TOP_H*0.5f)*dp;
    cardStyled(c,px,TOP_Y*dp,pw,TOP_H*dp,BattleHudLayout.scaleAlpha(tp?0x583b2c12:0x3a0b1820,ha),BattleHudLayout.scaleAlpha(tp?0xb0f5c45e:0x3e326070,ha),TOP_R*dp);
    p.setColor(BattleHudLayout.scaleAlpha(tp?0xe8f5c45e:0xc8b6dfcc,ha));
    if(tp){Path tri=new Path();tri.moveTo(pcx-3.2f*dp,pcy-4.6f*dp);tri.lineTo(pcx+4.8f*dp,pcy);tri.lineTo(pcx-3.2f*dp,pcy+4.6f*dp);tri.close();c.drawPath(tri,p);}
    else{c.drawRect(pcx-3.6f*dp,pcy-4.4f*dp,pcx-1.2f*dp,pcy+4.4f*dp,p);c.drawRect(pcx+1.2f*dp,pcy-4.4f*dp,pcx+3.6f*dp,pcy+4.4f*dp,p);}
    float sm=ga.speedMult();
    String sl=(zh?"速":"")+(Math.abs(sm-Math.round(sm))<0.05f?(Math.round(sm)+"x"):(sm+"x"));
    topBox[0]=topBox[1]=-1f;topRightLayout(7,wDp,topBox);
    hudCard(c,topBox[0]*dp,TOP_Y*dp,(topBox[1]-topBox[0])*dp,TOP_H*dp,ha);
    hudText(c,sl,(topBox[0]+topBox[1])*0.5f*dp,topMidY,7.9f,Math.abs(sm-1f)>0.05f?0xdcffdf8a:0xc4b6dfcc,ha);
    if(tp){
     String pt=zh?"战术暂停 · 可落旗布阵（点继续恢复）":"TACTICAL PAUSE · Place flags (tap play)";
     float py=(conqBotDp>0f?conqBotDp+3.5f:29f)*dp;
     p.setTextSize(8.5f*dp);float pbw=Math.min(getWidth()-30*dp,p.measureText(pt)+18*dp);
     cardStyled(c,getWidth()/2f-pbw/2,py,pbw,17.5f*dp,BattleHudLayout.scaleAlpha(0x58241c0d,ha),BattleHudLayout.scaleAlpha(0x90f5c45e,ha),6*dp);
     hudText(c,pt,getWidth()/2f,py+11.8f*dp,8.5f,0xd8f7e8b5,ha);
    }
   }
   if(!surface().garden3D()&&!spectator()){
    String zl=(zh?"镜":"Z")+(cam.classicZoom>1.55f?"1.75x":cam.classicZoom>1.15f?"1.35x":"1.0x");
    topBox[0]=topBox[1]=-1f;topRightLayout(6,wDp,topBox);
    hudCard(c,topBox[0]*dp,TOP_Y*dp,(topBox[1]-topBox[0])*dp,TOP_H*dp,ha);
    hudText(c,zl,(topBox[0]+topBox[1])*0.5f*dp,topMidY,7.9f,cam.classicZoomed()?0xdcffdf8a:0xc4b6dfcc,ha);
   }
   topBox[0]=topBox[1]=-1f;topRightLayout(0,wDp,topBox);
   audioButton(c,topBox[0],topBox[1]-topBox[0],ha);
   topBox[0]=topBox[1]=-1f;topRightLayout(1,wDp,topBox);
   hudCard(c,topBox[0]*dp,TOP_Y*dp,(topBox[1]-topBox[0])*dp,TOP_H*dp,ha);
   MyGLSurfaceView gameView=surface();String rate=(DisplayFrameRate.preference(getContext())==0?(zh?"自动 ":"AUTO "):"")+Math.round(gameView.targetHz());
   hudText(c,rate,(topBox[0]+topBox[1])*0.5f*dp,topMidY,7.8f,0xc4b6dfcc,ha);
  }
  int row=0;float buffStartY=(hasGeneChip?47f:29f);for(int team=0;team<6;team++){if(!spectator()&&team!=StaticBits.team)continue;StringBuilder line=new StringBuilder();for(int k=0;k<20;k++){int ms=data[25+team*20+k];if(ms>0){if(line.length()>0)line.append(" · ");line.append(names[k]).append(' ').append((k==16?(zh?"1次 · ":"1 charge · "):"")+((ms+999)/1000)+"s");}}if(line.length()==0)continue;String s=(spectator()?Util.teamToNameString(getContext(),team)+" · ":"")+line;p.setTextSize(8.0f*dp);float max=getWidth()-20*dp;while(p.measureText(s)>max-14*dp&&s.length()>8)s=s.substring(0,s.length()-2);float w=Math.min(max,p.measureText(s)+14*dp),y=(buffStartY+row++*18.5f)*dp;hudCard(c,TOP_PAD*dp,y,w,16*dp,ha);hudText(c,s,TOP_PAD*dp+w/2,y+11f*dp,8.0f,(TeamPalette.color(team)&0xffffff)|0xd4000000,ha);}
  if(!spectator()){int g=com.xenris.liquidwarsos.cloud.SnapshotItems.group(data,StaticBits.team);StringBuilder allies=new StringBuilder();for(int t=0;t<6;t++)if(t!=StaticBits.team&&data[13+t]>0&&com.xenris.liquidwarsos.cloud.SnapshotItems.group(data,t)==g){if(allies.length()>0)allies.append(" · ");allies.append(Util.teamToNameString(getContext(),t));}if(allies.length()>0){String label=(zh?"盟友 ":"ALLIES ")+allies;p.setTextSize(8.2f*dp);float w=p.measureText(label)+14*dp;hudCard(c,getWidth()-w-TOP_PAD*dp,29*dp,w,17*dp,ha);hudText(c,label,getWidth()-w/2-TOP_PAD*dp,40.5f*dp,8.2f,0xd09fe2bb,ha);}}
  if(data[207]>0){cardStyled(c,getWidth()/2f-92*dp,getHeight()/2f-32*dp,184*dp,64*dp,0x7c0e1f27,0x88d0beff,10*dp);hudText(c,zh?"时间回溯 · 重新集结":"REWIND · REGROUP",getWidth()/2f,getHeight()/2f-8*dp,12.5f,0xffd0beff,1f);hudText(c,""+((data[207]+999)/1000),getWidth()/2f,getHeight()/2f+19*dp,22f,0xfff2e5ff,1f);}
  if(!spectator()){int a=147+StaticBits.team*10,kind=data[a];if(lastNonce!=data[a+1]||kind==0){lastNonce=data[a+1];aiming=false;}if(kind>0){float bw=controlCardWidth(),x=getWidth()/2f;cardStyled(c,x-bw/2,getHeight()-62*dp,bw,48*dp,BattleHudLayout.scaleAlpha(0x740e1f27,ha),BattleHudLayout.scaleAlpha((BattleEffects.COLOR[kind]&0xffffff)|0x88000000,ha),9*dp);hudText(c,names[kind]+(kind==3?(zh?" · 小地图直选传送":" · TAP MINIMAP"):(zh?" · 点此选队伍":" · SELECT TEAM")),x,getHeight()-42*dp,11.5f,BattleEffects.COLOR[kind],ha);hudText(c,aiming?(zh?"点地图或小地图地面确认":"Tap floor or minimap"):(kind==3?(zh?"直接点放大的小地图；点此可选主图":"Tap enlarged minimap, or here for main map"):(zh?"道具已保留，等你使用":"Stored until you choose")),x,getHeight()-24*dp,8.8f,0xffd5e0de,ha);if(aiming){p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(2*dp);p.setColor(BattleEffects.COLOR[3]);c.drawRect(left+5*dp,top+5*dp,left+sw-5*dp,top+sh-5*dp,p);p.setStyle(Paint.Style.FILL);}}}
 }
 @Override public boolean onTouchEvent(MotionEvent e){if(GardenSession.expeditionSeats>0)return false;int action=e.getActionMasked(),index=e.getActionIndex();float x=e.getX(index),y=e.getY(index);
  if(action==MotionEvent.ACTION_DOWN&&!surface().camera.large()&&isSandboxRespawn(x,y)){sandboxTouch=true;return true;}
  if(sandboxTouch){if(action==MotionEvent.ACTION_UP){sandboxTouch=false;if(isSandboxRespawn(x,y)&&isSandboxMode()){NativeInterface.spawnSandboxItem(modesSnap[19]);surface().audio().play(AudioEvents.ORDER);invalidate();}}else if(action==MotionEvent.ACTION_CANCEL)sandboxTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN)slotTouch=surface().camera.large()?-1:hitActiveSlot(x,y);if(slotTouch>=0){if(action==MotionEvent.ACTION_UP){int k=slotTouch;slotTouch=-1;if(hitActiveSlot(x,y)==k)((TacticalOverlay)((View)getParent()).findViewById(R.id.tactical_overlay)).activeItem(k);}else if(action==MotionEvent.ACTION_CANCEL)slotTouch=-1;return true;}
  WorldCamera cam=surface().camera;
  if(action==MotionEvent.ACTION_DOWN)pauseTouch=topControl(x,y)==8;
  if(pauseTouch){if(action==MotionEvent.ACTION_UP){pauseTouch=false;if(topControl(x,y)==8){com.xenris.liquidwarsos.activities.GameActivity ga=soloActivity();if(ga!=null){performClick();ga.toggleTacticalPause();invalidate();}}}else if(action==MotionEvent.ACTION_CANCEL)pauseTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN)speedTouch=topControl(x,y)==7;
  if(speedTouch){if(action==MotionEvent.ACTION_UP){speedTouch=false;if(topControl(x,y)==7){com.xenris.liquidwarsos.activities.GameActivity ga=soloActivity();if(ga!=null){performClick();ga.cycleSpeed();invalidate();}}}else if(action==MotionEvent.ACTION_CANCEL)speedTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN)zoomTouch=topControl(x,y)==6;
  if(zoomTouch){if(action==MotionEvent.ACTION_UP){zoomTouch=false;if(topControl(x,y)==6){performClick();BattleVisualPrefs vp=new BattleVisualPrefs();vp.load(getContext().getSharedPreferences(BattleVisualPrefs.PREFS,0));vp.cycleZoom();vp.save(getContext().getSharedPreferences(BattleVisualPrefs.PREFS,0));vp.applyLive(getContext(),cam);surface().applyCamera();invalidate();}}else if(action==MotionEvent.ACTION_CANCEL)zoomTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN)audioTouch=topControl(x,y)==0;
  if(audioTouch){if(action==MotionEvent.ACTION_UP){audioTouch=false;if(topControl(x,y)==0){performClick();surface().audio().toggle();announceForAccessibility(surface().audio().enabled()?(zh?"音效已开启":"Sound on"):(zh?"音效已关闭":"Sound off"));invalidate();}}else if(action==MotionEvent.ACTION_CANCEL)audioTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN){gestureMini=miniLayout();miniTouch=!cam.large()&&(teleportReady()||cam.classicZoomed())&&gestureMini.contains(x,y);miniTeleport=teleportReady();miniNonce=nonce();miniPointer=e.getPointerId(0);cameraTouch=topControl(x,y)==3;}
  if(action==MotionEvent.ACTION_DOWN)detailTouch=topControl(x,y)==4;
  if(detailTouch){if(action==MotionEvent.ACTION_UP){detailTouch=false;cam.detailToggle();surface().applyCamera();invalidate();}else if(action==MotionEvent.ACTION_CANCEL)detailTouch=false;return true;}
  if(cameraTouch){if(action==MotionEvent.ACTION_UP){cameraTouch=false;int at=147+StaticBits.team*10;float cx=data!=null&&data[13+StaticBits.team]>0?data[at+2]:cam.left+cam.viewWidth/2,cy=data!=null&&data[13+StaticBits.team]>0?data[at+3]:cam.bottom+cam.viewHeight/2;cam.toggle(cx,cy);lastCameraRead=0;surface().applyCamera();invalidate();}else if(action==MotionEvent.ACTION_CANCEL)cameraTouch=false;return true;}
  if(miniTouch){if(action==MotionEvent.ACTION_CANCEL){miniTouch=false;miniPointer=-1;return true;}int pi=e.findPointerIndex(miniPointer);if(pi<0){miniTouch=false;return true;}float px=e.getX(pi),py=e.getY(pi);if(action==MotionEvent.ACTION_DOWN||action==MotionEvent.ACTION_MOVE||action==MotionEvent.ACTION_UP){int mx=gestureMini.x(px),my=gestureMini.y(py);if(miniTeleport){if(action==MotionEvent.ACTION_UP&&gestureMini.contains(px,py)&&teleportReady()&&miniNonce==nonce()){choose(mx,my);aiming=false;}}else{cam.pan(mx,my);surface().applyCamera();}if(action==MotionEvent.ACTION_UP){miniTouch=false;miniPointer=-1;}invalidate();}return true;}
  if(action==MotionEvent.ACTION_DOWN)frameTouch=topControl(x,y)==1;
  if(frameTouch){if(action==MotionEvent.ACTION_UP){frameTouch=false;if(topControl(x,y)==1){performClick();showFrameOptions();}}else if(action==MotionEvent.ACTION_CANCEL)frameTouch=false;return true;}
  if(action==MotionEvent.ACTION_DOWN||action==MotionEvent.ACTION_POINTER_DOWN){
   if(action==MotionEvent.ACTION_DOWN){cardTouch=false;mapTouch=false;}if(action==MotionEvent.ACTION_POINTER_DOWN)return true;guideTouch=topControl(x,y)==2;if(guideTouch)return true;if(!spectator()&&data!=null&&data.length>208){int kind=data[147+StaticBits.team*10];if(kind>0&&y>getHeight()-68*dp&&Math.abs(x-getWidth()/2f)<controlCardWidth()/2){cardTouch=true;if(kind==3){aiming=!aiming;invalidate();}else showTargets(kind);return true;}if(aiming&&kind==3){mapTouch=true;return true;}}return false;}
  if(guideTouch){if(action==MotionEvent.ACTION_UP){guideTouch=false;if(topControl(x,y)==2){performClick();showGuide();}}else if(action==MotionEvent.ACTION_CANCEL)guideTouch=false;return true;}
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
  for(int k=0;k<com.xenris.liquidwarsos.cloud.SnapshotItems.slots(data);k++){int at=com.xenris.liquidwarsos.cloud.SnapshotItems.offset(data,k);if(data[at]<0)continue;if(fogEnabledForViewer()&&!fogVisibleAt(data[at+1],data[at+2],cam))continue;float px=x+data[at+1]*w/cam.width,py=y+(cam.height-1-data[at+2])*h/cam.height,r=3.2f*dp;p.setStyle(Paint.Style.FILL);p.setColor(0xf0101820);c.drawCircle(px,py,r+1.3f*dp,p);p.setColor(0xffffd46a);c.drawRect(px-r*.7f,py-r*.7f,px+r*.7f,py+r*.7f,p);p.setColor(0xfffff5cb);c.drawCircle(px,py,.85f*dp,p);}
  if(teleportReady()){text(c,zh?"点小地图传送 · 墙内不会消耗":"TAP MINIMAP TO TELEPORT · walls keep item",x+w/2,y-12*dp,11,0xffd7c0ff);if(data[208]>0){int e=209+(data[208]-1)*9;if(e+8<data.length&&data[e+1]==3&&data[e+2]==StaticBits.team&&data[e+8]==3&&data[0]-data[e+6]<2700){text(c,zh?"该位置不可用，请重选":"Unavailable — choose another floor point",x+w/2,y+h+18*dp,11,0xffffd093);}}}
  p.setStyle(Paint.Style.STROKE);p.setColor(0xffd2e9df);p.setStrokeWidth(1.2f*dp);c.drawRect(x+cam.left*w/cam.width,y+(cam.height-cam.bottom-cam.viewHeight)*h/cam.height,x+(cam.left+cam.viewWidth)*w/cam.width,y+(cam.height-cam.bottom)*h/cam.height,p);p.setStyle(Paint.Style.FILL);
 }
 private void drawStormAndStragglers(Canvas c,WorldCamera cam,boolean fogOn){
  if(modesSnap!=null&&modesSnap.length>=12&&modesSnap[0]==TacticalModes.MAGIC&&(modesSnap[1]&TacticalModes.FLAG_TERRAIN_STORM)!=0&&modesSnap[6]>0){
   float sx=xx(modesSnap[7]),sy=yy(modesSnap[8]),sr=modesSnap[9]*sw/Math.max(1f,cam.viewWidth);
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(2.4f*dp);p.setColor(modesSnap[6]==2?0xe0ff6454:0xb8ffb85c);
   c.drawCircle(sx,sy,sr,p);
   if(modesSnap[6]==2){
    float tr=modesSnap[10]*sw/Math.max(1f,cam.viewWidth);
    p.setStrokeWidth(1.2f*dp);p.setColor(0x88ffe8a6);p.setPathEffect(new DashPathEffect(new float[]{6*dp,5*dp},0));
    c.drawCircle(sx,sy,tr,p);p.setPathEffect(null);
   }
  }
  int total=data[3];if(total<120)return;
  int myGrp=com.xenris.liquidwarsos.cloud.SnapshotItems.group(data,StaticBits.team);
  float pulse=1f+0.25f*(float)Math.sin(android.os.SystemClock.uptimeMillis()*0.009);
  for(int t=0;t<6;t++){
   int sc=data[13+t];if(sc<=0)continue;
   if(!spectator()&&com.xenris.liquidwarsos.cloud.SnapshotItems.group(data,t)==myGrp)continue;
   if(!(sc<=30||sc*100<total*3))continue;
   if(fx.hidden(data,t))continue;
   int at=147+t*10;if(at+3>=data.length)continue;
   if(fogOn&&!fogVisibleAt(data[at+2],data[at+3],cam))continue;
   float rx=xx(data[at+2]),ry=yy(data[at+3]);
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.8f*dp);p.setColor(0xe8ff7866);
   p.setPathEffect(new DashPathEffect(new float[]{5*dp,3*dp},0));
   c.drawCircle(rx,ry,16*dp*pulse,p);p.setPathEffect(null);
   text(c,(zh?"残兵 ":"")+sc,rx,ry-19*dp,9,0xffffb4a2);
  }
 }
 private void drawFlankTags(Canvas c){
  long now=android.os.SystemClock.uptimeMillis();
  for(int i=0;i<2;i++){
   long age=now-flankAt[i];if(flankAt[i]<=0||age<0||age>=850)continue;
   float frac=age/850f;int alpha=Math.round((1f-frac)*255f);
   float x=xx(Math.round(flankX[i])),y=yy(Math.round(flankY[i]))-14*dp-frac*22*dp;
   String tag=flankTier[i]>=2?(zh?"围杀!":"CRUSH!"):(zh?"夹击!":"FLANK!");
   p.setShadowLayer(2*dp,0,dp,(alpha<<24));
   text(c,tag,x,y,flankTier[i]>=2?12.5f:11f,(alpha<<24)|(flankTier[i]>=2?0x00ffe066:0x00aef2d8));
   p.clearShadowLayer();
  }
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
  dialog.show();dialog.getButton(-2).setTypeface(font);dialog.getButton(-2).setTextColor(0xff4ce0a8);
 }
    public void showGuide(){
        if(surface().garden3D()){
            TextView info=new TextView(getContext());info.setTypeface(Typeface.createFromAsset(getContext().getAssets(),"fonts/NotoSansSC-Lobby400.ttf"));info.setTextSize(16);info.setPadding((int)(24*dp),(int)(20*dp),(int)(24*dp),(int)(20*dp));
            info.setText(zh?"3D 花园试玩 · 十倍新大陆\n\n新大陆面积为原图10倍。每局随机位置聚团出生，开局跟随己方。\n青绿为你的队伍，珊瑚橙为电脑。双方各1000颗。\n点选目的地，或长按拖动跟随；松手继续。左下切换画线，可指定绕行路线。分兵后分别选A、B、C下令。\n左上“跟随”拉近镜头，“全图”看整个战场；点击小地图查看其它位置；“近景/远景”切换观察尺度，不改变军团命令。\n圈内驻留约4秒占领，争夺时暂停收益。每2秒固定产兵，人口上限为初始的2倍；控点达到180分或歼灭对手获胜。\n本场景暂不刷随机道具。按返回键可暂停或退出，结算后可再来一局。":"3D MAINLAND · 10x AREA\n\nEach army starts as a compact cluster at a random clear location. Starts in follow view; OVERVIEW shows the mainland.\nJade is yours; coral is the computer. 1000 particles each.\nTap, hold and drag, or switch to DRAW. Orders continue after release. SPLIT enables separate A/B/C orders.\nFOLLOW zooms in; OVERVIEW shows the map. Tap the minimap to inspect. CLOSE/WIDE switches viewing scale without changing army orders.\nHold a site for 4 seconds; contests pause income. Production every 2 seconds, capped at twice the initial army. Win by 180 control points or elimination.\nRandom items are disabled. Back pauses or exits. Replay is available after the result.");
            info.setTextColor(0xffe4efe9);ScrollView sc=new ScrollView(getContext());sc.setScrollbarFadingEnabled(false);sc.addView(info);AlertDialog gd=new AlertDialog.Builder(getContext()).setView(sc).setPositiveButton(zh?"返回":"Return",null).create();gd.show();if(gd.getButton(-1)!=null){gd.getButton(-1).setTypeface(font);gd.getButton(-1).setTextColor(0xff4ce0a8);}return;
        }
        ScrollView scroll=new ScrollView(getContext());scroll.setScrollbarFadingEnabled(false);LinearLayout list=new LinearLayout(getContext());list.setOrientation(LinearLayout.VERTICAL);list.setPadding((int)(16*dp),(int)(8*dp),(int)(16*dp),(int)(12*dp));scroll.addView(list);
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
            Button tryBtn=new Button(getContext());tryBtn.setAllCaps(false);tryBtn.setTypeface(font);tryBtn.setFontVariationSettings("'wght' 600");tryBtn.setTextSize(12);tryBtn.setTextColor(0xff4ce0a8);tryBtn.setText(BattleText.t("试用","Try"));android.graphics.drawable.GradientDrawable tbg=new android.graphics.drawable.GradientDrawable();tbg.setColor(0x284ce0a8);tbg.setCornerRadius(8*dp);tbg.setStroke(Math.max(1,(int)dp),0xff4ce0a8);tryBtn.setBackground(tbg);tryBtn.setStateListAnimator(null);tryBtn.setPadding((int)(12*dp),(int)(4*dp),(int)(12*dp),(int)(4*dp));
            tryBtn.setOnClickListener(v->{if(guideHolder[0]!=null)guideHolder[0].dismiss();TacticalModes.launchSandbox(getContext(),itemKind);});
            row.addView(tryBtn,new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,(int)(34*dp)));
            list.addView(row);
        }
        TextView title=new TextView(getContext());title.setTypeface(font);title.setFontVariationSettings("'wght' 600");title.setTextSize(19);title.setPadding((int)(20*dp),(int)(16*dp),0,(int)(8*dp));title.setTextColor(0xfff0e5d0);title.setText(zh?"战场道具图鉴 · 支持沙盒试用":"Battlefield item guide · Sandbox try");
        AlertDialog d=new AlertDialog.Builder(getContext()).setCustomTitle(title).setView(scroll).setPositiveButton(zh?"返回对局":"Return",null).create();guideHolder[0]=d;d.show();d.getButton(AlertDialog.BUTTON_POSITIVE).setTextColor(0xff4ce0a8);d.getButton(AlertDialog.BUTTON_POSITIVE).setTypeface(font);d.getButton(AlertDialog.BUTTON_POSITIVE).setFontVariationSettings("'wght' 600");
    }
}
