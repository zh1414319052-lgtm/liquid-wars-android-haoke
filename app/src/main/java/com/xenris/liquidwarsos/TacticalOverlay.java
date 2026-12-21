// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;
import android.app.*;import android.content.*;import android.graphics.*;import android.util.AttributeSet;import android.view.*;import android.widget.*;import java.util.*;
/** Touch planning and presentation only. Authoritative routes/economy come from native snapshots. */
public final class TacticalOverlay extends View {
 private final Paint p=new Paint(3);private final float dp;private final boolean zh;private final OrderProtocol codec=new OrderProtocol();
 private OperationsSnapshot snap;private long readAt;private int epoch=-1,orderGeneration=-1,selected=3,input=2,button=-1; // 0 tap, 1 draw, 2 follow, 3 stick, 4 flag
 private final int[] flagX={-1,-1,-1,-1,-1},flagY={-1,-1,-1,-1,-1};private int flagCount,draggingFlag=-1;private boolean flagMoved;
 private final int[] lastBorn=new int[5],production=new int[5];
 private final ArrayList<int[]> draft=new ArrayList<>();private boolean drawing,wasFollowing,splitRequested;private int pointer=-1;private float mapLeft,mapBottom,mapW,mapH;
 private boolean tracking;private float downX,downY,fingerX,fingerY;private long sentAt;private int sentX=-1,sentY=-1;
 private final Runnable hold=()->{if(drawing&&input==0&&hasWindowFocus())startTracking();};
 private final int[] accents={0xff91e3d1,0xffffd582,0xffc3b0ff};private String hint="";private long hintUntil;
 public TacticalOverlay(Context c,AttributeSet a){super(c,a);input=c.getSharedPreferences("battle-controls",0).getInt("command-mode",2);if(input<0||input>4)input=2;dp=getResources().getDisplayMetrics().density;zh="zh".equals(getResources().getConfiguration().getLocales().get(0).getLanguage());p.setTypeface(Typeface.createFromAsset(c.getAssets(),"fonts/NotoSansSC-Intro.ttf"));p.setFontVariationSettings("'wght' 600");setContentDescription(zh?"单指路线、插旗与分队指挥":"Route, flag and squad commands");}
 private MyGLSurfaceView surface(){return ((View)getParent()).findViewById(R.id.mySurfaceView);}
 private ItemOverlay items(){return ((View)getParent()).findViewById(R.id.item_overlay);}
 OperationsSnapshot facts(){return snap;}
 private boolean spectator(){Activity a=DisplayFrameRate.activity(getContext());return a!=null&&a.getIntent().getBooleanExtra("spectator",false);}
 private void births(int[] data){int count=Math.min(5,data[5]);for(int i=0;i<count;i++){int born=data[(data[0]==0x4c574f32?7+data[4]:13)+i*8+6];if(data[3]!=epoch){production[i]=0;}else if(born>lastBorn[i])production[i]=born-lastBorn[i];lastBorn[i]=born;}}
 void frame(long nanos){long now=nanos/1000000;if(now-readAt>=70){readAt=now;int[] data=NativeInterface.operationsSnapshot(StaticBits.team,spectator());if(data!=null){births(data);snap=new OperationsSnapshot(data);if(epoch>=0&&epoch!=snap.epoch()){cancelDraft();clearFlags(false);splitRequested=false;selected=3;}epoch=snap.epoch();if(orderGeneration>=0&&orderGeneration!=snap.generation(StaticBits.team)){cancelDraft();splitRequested=false;selected=3;}orderGeneration=snap.generation(StaticBits.team);}}if(snap!=null){if(tracking){int total=0;for(int g=0;g<3;g++)total+=snap.raw[snap.group(StaticBits.team,g)];if(total==0)cancelDraft();else updateTracking(false);}invalidate();}}
 private void note(String s){hint=s;hintUntil=android.os.SystemClock.uptimeMillis()+3500;invalidate();}
 private static final float BTN_H_DP=22f,BTN_GAP_DP=2f,DOCK_LEFT_DP=6f;
 private float lastConquestBottomDp;
 private float baseline(){ItemOverlay io=items();int[] d=io!=null?io.facts():null;boolean card=d!=null&&d.length>208&&d[147+StaticBits.team*10]>0;return getHeight()-(card?92:27)*dp;}
 private float buttonWidth(){float maxW=(zh?29f:34f)*dp;return Math.max(20*dp,Math.min(maxW,(getWidth()-(ActiveSlots.WIDTH+16)*dp)/11f));}
 RectF settingsBounds(){float w=buttonWidth(),y=baseline();return new RectF(DOCK_LEFT_DP*dp+10*w,y,DOCK_LEFT_DP*dp+11*w-BTN_GAP_DP*dp,y+BTN_H_DP*dp);}
 private int buttonAt(float x,float y){float w=buttonWidth(),by=baseline(),left=x-DOCK_LEFT_DP*dp;int n=(int)Math.floor(left/w);return y>=by&&y<=by+BTN_H_DP*dp&&n>=0&&n<11&&left-n*w<w-BTN_GAP_DP*dp?n:-1;}
 private void invalidateSiblings(){View parent=(View)getParent();if(parent==null)return;ItemOverlay io=items();if(io!=null)io.invalidate();View exp=parent.findViewById(R.id.expedition_overlay);if(exp!=null)exp.invalidate();}
 boolean isBattleActive(){return drawing||draggingFlag>=0;}
 float conquestBannerBottomDp(){if(!hasConquestBanner())return 0f;return lastConquestBottomDp>0f?lastConquestBottomDp:(getWidth()>=560*dp?25f:47f);}
 private float hudFade(boolean isBg){boolean battleTouch=(getParent() instanceof BattleTouchLayout&&((BattleTouchLayout)getParent()).isBattleTouching())||drawing||draggingFlag>=0;if(!(battleTouch&&BattleVisualPrefs.isHudAutoFade(getContext())))return 1f;return isBg?0.22f:0.28f;}
 private void label(Canvas c,String s,float x,float y,float size,int color){p.setStyle(Paint.Style.FILL);p.setShader(null);p.setColor(color);p.setTextSize(size*dp);p.setTextAlign(Paint.Align.CENTER);c.drawText(s,x,y,p);}
 private float xx(int x){MyGLSurfaceView v=surface();return v.getLeft()+v.camera.screenX(x,v.getWidth());}
 private float yy(int y){MyGLSurfaceView v=surface();return v.getTop()+v.camera.screenY(y,v.getHeight());}
 private void panel(Canvas c,float x,float y,float w,float h,int color){panel(c,x,y,w,h,color,6*dp);}
 private void panel(Canvas c,float x,float y,float w,float h,int color,float r){p.setStyle(Paint.Style.FILL);p.setColor(color);c.drawRoundRect(x,y,x+w,y+h,r,r,p);}
 @Override protected void onDraw(Canvas c){super.onDraw(c);if(snap==null||items()!=null&&items().placingHole())return;int t=StaticBits.team;int[] d=snap.raw;WorldCamera cam=surface().camera;
  c.save();c.clipRect(surface().getLeft(),surface().getTop(),surface().getRight(),surface().getBottom());
  boolean compact=cam.overview&&cam.large();
  float safeTop=(compact?32:30)*dp,safeBottom=baseline()-6*dp,badgeH=(compact?12.5f:15.5f)*dp;
  for(int i=0;i<snap.sites();i++){int a=snap.site(i),owner=d[a+2],claim=d[a+3];float x=xx(d[a]),y=yy(d[a+1]),r=OperationsRadius()*surface().getWidth()/cam.viewWidth;int col=owner<0?0xffd2c49e:TeamPalette.color(owner);
   p.setStyle(Paint.Style.FILL);p.setColor((col&0xffffff)|0x16000000);c.drawCircle(x,y,r,p);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.5f*dp);p.setColor((col&0xffffff)|(surface().garden3D()?0x40000000:0xc0000000));c.drawCircle(x,y,r,p);
   if(d[a+4]>0){p.setColor(TeamPalette.color(Math.max(0,claim)));p.setStrokeWidth(4*dp);c.drawArc(x-r,y-r,x+r,y+r,-90,360*d[a+4]/4000f,false,p);}
   float badgeTop=y+r+3*dp;
   if(badgeTop+badgeH>safeBottom){float above=y-r-badgeH-3*dp;badgeTop=above>=safeTop?above:Math.max(safeTop,safeBottom-badgeH);}
   else if(badgeTop<safeTop)badgeTop=safeTop;
   boolean siteVisible=x+r>=0&&x-r<=getWidth()&&y+r>=0&&y-r<=getHeight();
   float pulse=(d[2]-d[a+7])/850f;if(pulse>=0&&pulse<1){p.setColor((col&0xffffff)|((int)((1-pulse)*170)<<24));p.setStrokeWidth(2*dp);c.drawCircle(x,y,10*dp+r*pulse,p);for(int k=0;k<6;k++){double angle=k*Math.PI/3;float radius=(1-pulse)*r*.65f;p.setStyle(Paint.Style.FILL);c.drawCircle(x+(float)Math.cos(angle)*radius,y+(float)Math.sin(angle)*radius,2.3f*dp,p);}if(siteVisible&&production[i]>0){float pw=(compact?22:28)*dp,ph=(compact?13:16)*dp;float px=Math.max(pw/2+6*dp,Math.min(getWidth()-pw/2-6*dp,x));float py=badgeTop+badgeH+2*dp+ph<=safeBottom?badgeTop+badgeH+2*dp:Math.max(safeTop,badgeTop-ph-2*dp);panel(c,px-pw/2,py,pw,ph,0x6e102028,4.5f*dp);label(c,"+"+production[i],px,py+(compact?9.5f:11.5f)*dp,compact?8f:9.5f,col);}}
   if(!surface().garden3D()){panel(c,x-10.5f*dp,y-8.5f*dp,21*dp,17*dp,0x58102028,5*dp);p.setShadowLayer(dp,0,0.5f*dp,0x88000000);label(c,""+(i+1),x,y+3.8f*dp,10.5f,col);p.clearShadowLayer();}
   if(!siteVisible||(surface().garden3D()&&d[a+5]==0&&claim<0))continue;
   String text=compact?(d[a+5]!=0?(zh?"争夺中":"CONTEST"):claim>=0?(owner>=0?(zh?"中立化":"NEUTRAL"):(zh?"占领中":"CAPTURE")):owner<0?(zh?"待占领":"OPEN"):(zh?"产液":"PROD"))
     :(d[a+5]!=0?(zh?"争夺 · 暂停收益":"CONTESTED"):claim>=0?(owner>=0?(zh?"正在中立化":"NEUTRALIZING"):(zh?"正在占领":"CAPTURING")):owner<0?(zh?"驻留4秒占领":"HOLD 4s TO CAPTURE"):(zh?"产液 · 控点":"PRODUCTION · CONTROL"));
   float ts=compact?7.5f:8.5f;p.setTextSize(ts*dp);float tw=p.measureText(text)+(compact?8:12)*dp;float bx=Math.max(tw/2+6*dp,Math.min(getWidth()-tw/2-6*dp,x));panel(c,bx-tw/2,badgeTop,tw,badgeH,0x52102028,5*dp);p.setShadowLayer(dp,0,0.5f*dp,0x80000000);label(c,text,bx,badgeTop+(compact?9.2f:11.2f)*dp,ts,0xd8f0eee2);p.clearShadowLayer();
  }
  if(!spectator()){
   float[] gx=new float[3],gy=new float[3],lx=new float[3],ly=new float[3];boolean[] alive=new boolean[3];
   for(int g=0;g<3;g++){int a=snap.group(t,g);alive[g]=d[a]>0;if(alive[g]){gx[g]=xx(d[a+1]);gy[g]=yy(d[a+2]);lx[g]=gx[g];ly[g]=Math.max(safeTop,Math.min(safeBottom-22*dp,gy[g]-30*dp));}}
   if(snap.split(t))for(int pass=0;pass<3;pass++)for(int g=0;g<3;g++)if(alive[g])for(int h=g+1;h<3;h++)if(alive[h]){
    float dx=lx[h]-lx[g],dy=ly[h]-ly[g];
    if(Math.abs(dx)<28*dp&&Math.abs(dy)<24*dp){
     float push=(28*dp-Math.abs(dx))*0.52f;
     float dir=dx==0?(h>g?1f:-1f):(dx>0?1f:-1f);
     lx[g]-=dir*push;lx[h]+=dir*push;
    }
   }
   for(int g=0;g<3;g++){if(!alive[g])continue;int a=snap.group(t,g);int color=accents[g];
    if(snap.split(t)&&gx[g]>=-40*dp&&gx[g]<=getWidth()+40*dp&&gy[g]>=-40*dp&&gy[g]<=getHeight()+40*dp){
     float px=Math.max(14*dp,Math.min(getWidth()-14*dp,lx[g]));
     panel(c,px-10*dp,ly[g],20*dp,16*dp,0x6a10232b,4.5f*dp);label(c,""+(char)('A'+g),px,ly[g]+11.5f*dp,9.5f,color);
    }
    if(d[a+3]==0||d[a+4]!=0||(input==3&&(selected==3||selected==g)))continue;p.setStyle(Paint.Style.STROKE);p.setStrokeWidth((selected==g||selected==3?1.6f:.8f)*dp);p.setColor((color&0xffffff)|(d[a+5]==2?0x45000000:0xb0000000));p.setPathEffect(new DashPathEffect(new float[]{7*dp,5*dp},0));Path path=new Path();float endX=gx[g],endY=gy[g];path.moveTo(endX,endY);for(int k=d[a+6];k<d[a+7];k++){endX=xx(d[a+8+k*2]);endY=yy(d[a+9+k*2]);path.lineTo(endX,endY);c.drawCircle(endX,endY,3*dp,p);}c.drawPath(path,p);p.setPathEffect(null);c.drawCircle(endX,endY,8*dp,p);
   }
  }
  if(drawing&&!tracking&&!draft.isEmpty()){p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(2.5f*dp);p.setColor(0xfff9e8af);Path path=new Path();for(int i=0;i<draft.size();i++){int[] v=draft.get(i);if(i==0)path.moveTo(xx(v[0]),yy(v[1]));else path.lineTo(xx(v[0]),yy(v[1]));}c.drawPath(path,p);}
  if(!spectator()&&flagCount>0){drawFlags(c,t);}
  c.restore();
  float bgMul=hudFade(true),fgMul=hudFade(false);
  float prevConq=lastConquestBottomDp;
  if(snap.mode()==1&&!(cam.large()&&GardenSession.expeditionSeats==0)){
   StringBuilder score=new StringBuilder(zh?"控点 ":"CONTROL ");int headLen=score.length();for(int i=0;i<6;i++)if(d[7+i]>0||i==t){if(score.length()>headLen)score.append(" · ");score.append(i==t?(zh?"我方":"YOU"):(surface().garden3D()?(zh?"敌方":"FOE"):(i+1)+(zh?"队":"P"))).append(d[7+i]);}score.append(" / ").append(d[4]);
   p.setTextSize(8.5f*dp);float w=Math.max(116*dp,Math.min(340*dp,Math.min(getWidth()-20*dp,p.measureText(score.toString())+18*dp)));
   ItemOverlay io=items();boolean inline=false;
   if(!cam.large()&&GardenSession.expeditionSeats==0&&io!=null){float cx=getWidth()/2f;inline=(cx-w/2f)>(io.topRowClearLeftDp()+6f)*dp&&(cx+w/2f)<(io.topRowClearRightDp()-6f)*dp;}
   float cyDp=inline?5f:29f,chDp=inline?20f:18f;
   lastConquestBottomDp=cyDp+chDp;
   panel(c,getWidth()/2f-w/2,cyDp*dp,w,chDp*dp,BattleHudLayout.scaleAlpha(0x3e0b1820,bgMul),6*dp);
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(Math.max(0.8f,0.8f*dp));p.setColor(BattleHudLayout.scaleAlpha(0x40356878,bgMul));
   c.drawRoundRect(getWidth()/2f-w/2,cyDp*dp,getWidth()/2f+w/2,(cyDp+chDp)*dp,6*dp,6*dp,p);
   p.setStyle(Paint.Style.FILL);p.setShadowLayer(0.9f*dp,0,0.5f*dp,BattleHudLayout.scaleAlpha(0x84000000,fgMul));
   label(c,score.toString(),getWidth()/2f,(cyDp+chDp*0.5f+3.0f)*dp,8.5f,BattleHudLayout.scaleAlpha(0xcff4f7f5,fgMul));
   p.clearShadowLayer();
  }else{lastConquestBottomDp=0f;}
  if(Math.abs(prevConq-lastConquestBottomDp)>0.5f){ItemOverlay io=items();if(io!=null)io.invalidate();}
  if(spectator())return;
  ExpeditionOverlay exp=((View)getParent()).findViewById(R.id.expedition_overlay);
  if(exp!=null&&exp.modalOpen())return;
  float y=baseline(),w=buttonWidth(),bh=BTN_H_DP*dp,gap=BTN_GAP_DP*dp,leftX=DOCK_LEFT_DP*dp;
  String[] names=zh?new String[]{input==0?"点选":input==1?"画线":input==2?"跟随":input==3?"摇杆":"插旗","全队","A","B","C",snap.split(t)?"重分":"分兵","合流","阵型","停止","帮助","设置"}:new String[]{input==0?"TAP":input==1?"DRAW":input==2?"FLW":input==3?"STICK":"FLAG","ALL","A","B","C","SPLIT","MERGE","FORM","STOP","HELP","SET"};
  float dockL=leftX-2f*dp,dockT=y-1.5f*dp,dockR=leftX+names.length*w-gap+2f*dp,dockB=y+bh+1.5f*dp;
  panel(c,dockL,dockT,dockR-dockL,dockB-dockT,BattleHudLayout.scaleAlpha(0x320b1820,bgMul),8*dp);
  p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(Math.max(0.8f,0.8f*dp));p.setColor(BattleHudLayout.scaleAlpha(0x342e5a68,bgMul));
  c.drawRoundRect(dockL,dockT,dockR,dockB,8*dp,8*dp,p);
  p.setStyle(Paint.Style.FILL);
  float baseTs=zh?8.1f:7.0f;
  for(int i=0;i<names.length;i++){
   boolean isMode=i==0;boolean isFormOn=(i==7&&flagCount>=2);boolean isStop=i==8;
   boolean chosen=(selected<3&&i==selected+2)||(i==1&&selected==3);
   int bgColor=isMode?0x58165440:isFormOn?0x3a1e5446:isStop?0x344a2020:chosen?0x481d3d48:0x1a142832;
   int bdColor=isMode?0xa84ce0a8:isFormOn?0x844ce0a8:isStop?0x7ee86f68:chosen?0x784ce0a8:0x242a4f5c;
   int fgColor=isMode?0xe2b8ffe3:isFormOn?0xd078ebb8:isStop?0xd0ffb0a6:chosen?0xd8f4f7f5:0xaec9dcd6;
   float bx=leftX+i*w,bw=w-gap;
   panel(c,bx,y,bw,bh,BattleHudLayout.scaleAlpha(bgColor,bgMul),5.5f*dp);
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(Math.max(0.8f,0.8f*dp));p.setColor(BattleHudLayout.scaleAlpha(bdColor,bgMul));
   c.drawRoundRect(bx,y,bx+bw,y+bh,5.5f*dp,5.5f*dp,p);
   p.setStyle(Paint.Style.FILL);
   float ts=baseTs;p.setTextSize(ts*dp);float tw=p.measureText(names[i]);
   if(tw>bw-3*dp&&tw>0f)ts=Math.max(5.8f,ts*(bw-3*dp)/tw);
   p.setShadowLayer(0.9f*dp,0,0.5f*dp,BattleHudLayout.scaleAlpha(0x88000000,fgMul));
   label(c,names[i],bx+bw*0.5f,y+bh*0.5f+ts*0.35f*dp,ts,BattleHudLayout.scaleAlpha(fgColor,fgMul));
   p.clearShadowLayer();
  }
  String status=input==4?(zh?"插旗模式：轻点落旗/再点移除，拖动微调（最多5面）":"Flag mode: tap to place/remove, drag to move (up to 5)"):input==2?(zh?"按住跟随 · 支持五指，松手追点":"Hold to guide · five fingers supported"):(input==1?(zh?"划线后松手执行 · 再次下令替换路线":"Draw and release · new order replaces route"):(zh?"点选目的地 · 长按拖动跟随 · 松手继续":"Tap destination · hold/drag to follow · release to keep"));
  if(selected<3){int a=snap.group(t,selected);String[] states=zh?new String[]{"待命","执行中","已到达","道路受阻","目标无效"}:new String[]{"IDLE","MOVING","ARRIVED","BLOCKED","INVALID"};status=(char)('A'+selected)+" · "+d[a]+(zh?"颗 · ":" units · ")+states[Math.max(0,Math.min(4,d[a+5]))]+(d[a+7]>1?" · "+(d[a+6]+1)+"/"+d[a+7]:"")+(d[a+4]!=0?(zh?" · 已停止":" · STOPPED"):"");}
  if(selected==3){boolean blocked=false,holding=false;for(int g=0;g<3;g++){int a=snap.group(t,g);if(d[a]>0&&d[a+3]!=0){blocked|=d[a+5]==3;holding|=d[a+4]!=0;}}if(blocked)status=zh?"道路受阻 · 点选新目标，或切换跟随":"BLOCKED · Set a new target or switch to FOLLOW";else if(holding)status=zh?"全队 · 已停止":"ALL · STOPPED";}
  if(snap.feedback(t)>=3)status=zh?"路线不可达或目标在墙内 · 已保留上一条命令":"Unreachable route · previous order retained";
  if(android.os.SystemClock.uptimeMillis()<hintUntil)status=hint;if(tracking)status=zh?"正在跟随手指 · 松手保留目标":"Following finger · release keeps target";
  if(tracking||snap.feedback(t)>=3||android.os.SystemClock.uptimeMillis()<hintUntil)drawStatus(c,status,leftX+names.length*w*0.5f,y,names.length*w,bgMul,fgMul);
 }
 private void drawFlags(Canvas c,int team){
  int col=TeamPalette.color(team);
  if(flagCount>=2){
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.2f*dp);p.setColor((col&0xffffff)|0x78000000);
   p.setPathEffect(new DashPathEffect(new float[]{6*dp,4*dp},0));
   for(int i=0;i<flagCount;i++){int j=(i+1)%flagCount;c.drawLine(xx(flagX[i]),yy(flagY[i]),xx(flagX[j]),yy(flagY[j]),p);}
   p.setPathEffect(null);
  }
  for(int i=0;i<flagCount;i++){
   float fx=xx(flagX[i]),fy=yy(flagY[i]);
   p.setStyle(Paint.Style.FILL);p.setColor(0xa0102028);c.drawCircle(fx,fy,8.5f*dp,p);
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.5f*dp);p.setColor(0xdcffe27a);c.drawCircle(fx,fy,8.5f*dp,p);
   p.setColor(0xe6f5f8f5);p.setStrokeWidth(1.5f*dp);c.drawLine(fx,fy-8.5f*dp,fx,fy-18*dp,p);
   Path pen=new Path();pen.moveTo(fx,fy-18*dp);pen.lineTo(fx+9.5f*dp,fy-14.2f*dp);pen.lineTo(fx,fy-10.5f*dp);pen.close();
   p.setStyle(Paint.Style.FILL);p.setColor((col&0xffffff)|0xdc000000);c.drawPath(pen,p);
   label(c,String.valueOf(i+1),fx,fy+3.1f*dp,8.5f,0xfffff6d6);
  }
 }
 private int hitFlag(float sx,float sy){
  float best=26*dp;int idx=-1;
  for(int i=0;i<flagCount;i++){float d=(float)Math.hypot(sx-xx(flagX[i]),sy-yy(flagY[i]));if(d<=best){best=d;idx=i;}}
  return idx;
 }
 private void commitFlags(){
  MyGLSurfaceView v=surface();if(v==null)return;
  short[] xs=new short[5],ys=new short[5];Arrays.fill(xs,(short)-1);Arrays.fill(ys,(short)-1);
  for(int i=0;i<flagCount;i++){xs[i]=(short)flagX[i];ys[i]=(short)flagY[i];}
  v.controls(xs,ys);
  ItemOverlay io=items();if(io!=null)io.noteTargets(xs,ys);
  invalidate();
 }
 private void clearFlags(boolean submit){
  flagCount=0;draggingFlag=-1;Arrays.fill(flagX,-1);Arrays.fill(flagY,-1);
  if(submit){ItemOverlay io=items();if(io!=null)io.resetControl();}
 }
 private void showFormationDialog(){
  String[] opts=zh?new String[]{"合兵突击（1旗）","两翼钳形（2旗）","半月凹阵（3旗）","清除全部旗帜"}:new String[]{"Merge (1 flag)","Pincer (2 flags)","Concave Arc (3 flags)","Clear flags"};
  int pad=(int)(14*dp),gap=(int)(8*dp);
  LinearLayout grid=new LinearLayout(getContext());grid.setOrientation(LinearLayout.VERTICAL);grid.setPadding(pad,pad/2,pad,pad/2);
  AlertDialog[] holder=new AlertDialog[1];
  for(int r=0;r<2;r++){
   LinearLayout row=new LinearLayout(getContext());row.setOrientation(LinearLayout.HORIZONTAL);
   for(int col=0;col<2;col++){
    final int choice=r*2+col;
    Button b=new Button(getContext());b.setAllCaps(false);b.setTypeface(p.getTypeface());b.setText(opts[choice]);b.setTextSize(14);
    b.setTextColor(choice==3?0xffffb8aa:0xffeaf4ee);b.setMinHeight((int)(46*dp));b.setMinimumHeight((int)(46*dp));
    b.setPadding((int)(10*dp),(int)(8*dp),(int)(10*dp),(int)(8*dp));b.setStateListAnimator(null);b.setBackgroundTintList(null);
    android.graphics.drawable.GradientDrawable bg=new android.graphics.drawable.GradientDrawable();
    bg.setColor(choice==3?0x48452020:0xdc182e38);bg.setCornerRadius(10*dp);bg.setStroke(Math.max(1,(int)dp),choice==3?0xffe86f68:0xff2e5a68);
    b.setBackground(bg);
    b.setOnClickListener(v->{if(holder[0]!=null)holder[0].dismiss();applyFormation(choice);});
    LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,LinearLayout.LayoutParams.WRAP_CONTENT,1f);
    if(col==1)lp.leftMargin=gap;
    row.addView(b,lp);
   }
   LinearLayout.LayoutParams rlp=new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT,LinearLayout.LayoutParams.WRAP_CONTENT);
   if(r==1)rlp.topMargin=gap;
   grid.addView(row,rlp);
  }
  ScrollView scroll=new ScrollView(getContext());scroll.setScrollbarFadingEnabled(false);scroll.addView(grid);
  TextView title=new TextView(getContext());title.setTypeface(p.getTypeface());title.setTextSize(16);title.setTextColor(0xfff5e6ba);title.setPadding(pad,pad,pad,pad/2);title.setText(zh?"单手预设阵型（可暂停时布阵）":"Preset formations (works while paused)");
  AlertDialog d=new AlertDialog.Builder(getContext()).setCustomTitle(title).setView(scroll).setNegativeButton(zh?"取消":"Cancel",null).create();
  holder[0]=d;d.show();if(d.getButton(-2)!=null){d.getButton(-2).setTypeface(p.getTypeface());d.getButton(-2).setTextColor(0xff9bb5ae);}
 }
 private void applyFormation(int choice){
  if(choice==3){clearFlags(true);note(zh?"已清除全部旗帜":"All flags cleared");return;}
  MyGLSurfaceView v=surface();ItemOverlay io=items();if(v==null||io==null)return;
  int[] d=io.facts();int W=v.camera.width,H=v.camera.height;
  float ox=W*0.5f,oy=H*0.5f,tx=W*0.5f,ty=H*0.5f;
  if(d!=null&&d.length>=207){
   int own=147+StaticBits.team*10;if(d[own+9]>0){ox=d[own+2];oy=d[own+3];}
   int bestDist=Integer.MAX_VALUE;int myGrp=d[own+8];
   for(int t=0;t<6;t++){int at=147+t*10;if(t==StaticBits.team||d[at+9]<=0||d[at+8]==myGrp)continue;int dx=d[at+2]-Math.round(ox),dy=d[at+3]-Math.round(oy);int dd=dx*dx+dy*dy;if(dd<bestDist){bestDist=dd;tx=d[at+2];ty=d[at+3];}}
  }
  if(flagCount>0){tx=flagX[0];ty=flagY[0];}
  float dx=tx-ox,dy=ty-oy,len=(float)Math.hypot(dx,dy);
  float fx=len>1f?dx/len:1f,fy=len>1f?dy/len:0f,px=-fy,py=fx;
  float spread=Math.max(52f,Math.min(W,H)*0.18f);
  clearFlags(false);
  if(choice==0){addFlagClamped(tx,ty,W,H);note(zh?"已部署合兵突击（1旗）":"Merge formation (1 flag)");}
  else if(choice==1){addFlagClamped(tx+px*spread,ty+py*spread,W,H);addFlagClamped(tx-px*spread,ty-py*spread,W,H);note(zh?"已部署两翼钳形（2旗）":"Pincer formation (2 flags)");}
  else{addFlagClamped(tx-fx*spread*0.55f+px*spread*1.05f,ty-fy*spread*0.55f+py*spread*1.05f,W,H);addFlagClamped(tx-fx*spread*0.85f,ty-fy*spread*0.85f,W,H);addFlagClamped(tx-fx*spread*0.55f-px*spread*1.05f,ty-fy*spread*0.55f-py*spread*1.05f,W,H);note(zh?"已部署半月凹阵（3旗）":"Concave arc (3 flags)");}
  input=4;getContext().getSharedPreferences("battle-controls",0).edit().putInt("command-mode",4).apply();
  ((JoystickOverlay)((View)getParent()).findViewById(R.id.joystick_overlay)).modeChanged();
  commitFlags();
 }
 private void addFlagClamped(float x,float y,int W,int H){
  if(flagCount>=5)return;
  flagX[flagCount]=Math.max(12,Math.min(W-13,Math.round(x)));
  flagY[flagCount]=Math.max(12,Math.min(H-13,Math.round(y)));
  flagCount++;
 }
 private void drawStatus(Canvas c,String status,float center,float bottom,float maxWidth,float bgMul,float fgMul){
  float padding=7*dp;
  p.setTextSize(8.5f*dp);
  if(maxWidth<=2*padding)return;
  if(p.measureText(status)>maxWidth-2*padding){
   // Fit the longest feedback to narrow screens without extending over the map.
   int end=p.breakText(status,true,Math.max(0,maxWidth-2*padding-p.measureText("…")),null);
   status=status.substring(0,end)+"…";
  }
  float width=Math.min(maxWidth,p.measureText(status)+2*padding);
  panel(c,center-width/2,bottom-18.5f*dp,width,15.5f*dp,BattleHudLayout.scaleAlpha(0x420e1c24,bgMul),5*dp);
  p.setShadowLayer(0.9f*dp,0,0.5f*dp,BattleHudLayout.scaleAlpha(0x88000000,fgMul));
  label(c,status,center,bottom-7.8f*dp,8.5f,BattleHudLayout.scaleAlpha(0xcceef2ed,fgMul));
  p.clearShadowLayer();
 }
 private float OperationsRadius(){return 38;}
 private void startTracking(){if(tracking||!drawing)return;tracking=true;removeCallbacks(hold);items().resetControl();surface().camera.endTouch();surface().camera.following=true;sentAt=0;sentX=sentY=-1;surface().audio().play(AudioEvents.ORDER);updateTracking(true);}
 private void updateTracking(boolean force){
  if(!tracking||snap==null)return;long now=android.os.SystemClock.uptimeMillis();if(!force&&now-sentAt<50)return;
  MyGLSurfaceView v=surface();float adjY=TouchTargets.applyVerticalOffset(fingerY-v.getTop(),v.getHeight());int x=v.camera.mapX(fingerX-v.getLeft(),v.getWidth()),y=v.camera.mapY(adjY,v.getHeight());
  if(x==sentX&&y==sentY)return;sentAt=now;sentX=x;sentY=y;
  short[][] packet=codec.packet(OrderProtocol.FOLLOW,selected,snap.generation(StaticBits.team),Collections.singletonList(new int[]{x,y}),0);
  v.controls(packet[0],packet[1]);v.camera.touchTarget(x,y);invalidate();
 }
 private void send(short[][] packet){clearFlags(false);items().resetControl();surface().camera.endTouch();surface().controls(packet[0],packet[1]);}
 void placeHole(int x,int y){
  if(snap==null)return;
  short[][] packet=codec.placeHole(snap.generation(StaticBits.team),x,y);
  surface().controls(packet[0],packet[1]);
 }
 void activeItem(int kind){if(snap==null)return;
  if(kind==ActiveSlots.BLACK_HOLE&&BuildConfig.SHOALS){
   items().beginHole();return;
  }
  short[][] packet=codec.packet(OrderProtocol.ACTIVE,3,snap.generation(StaticBits.team),Collections.singletonList(new int[]{kind,0}),0);surface().controls(packet[0],packet[1]);}
 private void command(int op){if(snap==null)return;send(codec.packet(op,selected,snap.generation(StaticBits.team),null,0));}
 private void chooseButton(int n){
  int[] current=NativeInterface.operationsSnapshot(StaticBits.team,spectator());if(current!=null)snap=new OperationsSnapshot(current);
  if(n==0){input=(input+1)%5;if(input!=4&&flagCount>0){clearFlags(false);ItemOverlay io=items();if(io!=null){io.keepPrimaryTarget();io.invalidate();}}getContext().getSharedPreferences("battle-controls",0).edit().putInt("command-mode",input).apply();cancelDraft();((JoystickOverlay)((View)getParent()).findViewById(R.id.joystick_overlay)).modeChanged();surface().camera.endTouch();note(input==4?(zh?"插旗模式：轻点落旗/再点移除，拖动微调，最多5面均分兵力":"Flag mode: tap to place/remove, drag to move (up to 5)"):input==3?(zh?"左右摇杆移动跟随触点 · 帮助右侧设置可调大小、位置、灵敏度":"Either stick moves the follow point · Settings for size, position and sensitivity"):input==2?(zh?"跟随模式：按住或五指指挥":"Follow: hold or use multiple fingers"):(zh?"单指下令，松手后继续":"One-finger orders continue after release"));}
  else if(n==1)selected=3;else if(n>=2&&n<=4){if(!snap.split(StaticBits.team)&&!splitRequested){note(zh?"先点“分兵”，分为主力与两支小队":"Tap SPLIT to create three persistent squads");return;}selected=n-2;}
  else if(n==5){command(OrderProtocol.SPLIT);splitRequested=true;selected=0;note(zh?"A约一半，B/C各约四分之一；分别选队下令":"A half; B/C quarter each. Select a squad to order.");}
  else if(n==6){clearFlags(false);command(OrderProtocol.MERGE);splitRequested=false;selected=3;note(zh?"各队向A主力合流":"Regrouping on the main force");}
  else if(n==7){showFormationDialog();}
  else if(n==8){cancelDraft();clearFlags(true);((JoystickOverlay)((View)getParent()).findViewById(R.id.joystick_overlay)).clear();command(OrderProtocol.STOP);note(zh?"已停止所选队伍，敌人仍可攻击":"Selected force stopped; enemies can still attack");}
  else if(n==9)help();else if(n==10)((JoystickOverlay)((View)getParent()).findViewById(R.id.joystick_overlay)).startEdit();invalidate();
 }
 int[] selectedPosition(){if(snap==null||selected>=3)return null;int a=snap.group(StaticBits.team,selected);return snap.raw[a]>0?new int[]{snap.raw[a+1],snap.raw[a+2]}:null;}
 int selectedGroup(){return selected;}
 boolean joystickEnabled(){return input==3;}
 boolean followEnabled(){return input==2;}
 boolean flagEnabled(){return input==4;}
 boolean hasFlags(){return flagCount>0;}
 boolean hasConquestBanner(){MyGLSurfaceView v=surface();return snap!=null&&snap.mode()==1&&!(v!=null&&v.camera.large()&&GardenSession.expeditionSeats==0);}
 boolean isHudButton(float x,float y){return !spectator()&&snap!=null&&buttonAt(x,y)>=0;}
 void onMultiTouchTakeover(){cancelDraft();clearFlags(false);button=-1;selected=3;invalidate();}
 float controlsTop(){return baseline();}
 void joystickAt(int x,int y){
  if(snap==null)return;if(flagCount>0)clearFlags(false);surface().camera.endTouch();
  if(selected==3){short[] xs=new short[5],ys=new short[5];Arrays.fill(xs,(short)-1);Arrays.fill(ys,(short)-1);xs[0]=(short)x;ys[0]=(short)y;surface().controls(xs,ys);}
  else {short[][] packet=codec.packet(OrderProtocol.FOLLOW,selected,snap.generation(StaticBits.team),Collections.singletonList(new int[]{x,y}),0);surface().controls(packet[0],packet[1]);}
  items().noteJoystickTarget(x,y);
 }
 void cancelForModal(){if(getParent() instanceof BattleTouchLayout)((BattleTouchLayout)getParent()).cancelMultiTouch();cancelDraft();((JoystickOverlay)((View)getParent()).findViewById(R.id.joystick_overlay)).cancelForModal();surface().camera.endTouch();}
 void orderAt(int x,int y){if(joystickEnabled()){note(zh?"摇杆模式请用摇杆移动触点":"Use a stick to move the follow point");return;}if(snap==null)return;for(short[][] packet:codec.route(selected,snap.generation(StaticBits.team),Collections.singletonList(new int[]{x,y})))send(packet);}
 private void help(){if(GardenSession.expeditionSeats>0){((ExpeditionOverlay)((View)getParent()).findViewById(R.id.expedition_overlay)).guide();return;}TextView text=new TextView(getContext());text.setPadding((int)(22*dp),(int)(18*dp),(int)(22*dp),(int)(18*dp));text.setTypeface(p.getTypeface());text.setTextSize(15);text.setText(zh?"【核心吞噬规则 · 非 1:1 互换】\n每接触敌方 4 次造成 3 点伤害，血量归零即转化为己方（带一半初始血量）；同时后排贴近友军的液滴会持续为前排伤兵缓慢回血（每步约 4% 概率）。因此「宽弧面 / 多面包抄」远胜直冲硬碰，少打多也能靠凹阵翻盘！\n\n【单手插旗与预设阵型（v2.16）】\n• 插旗：左下切至「插旗」，轻点地图落旗（最多 5 面持久驻守、按功率图实时均分兵力），拖动可微调，轻点已有旗帜可移除。\n• 阵型：点底栏「阵型」一键部署合兵（1旗）、两翼钳形（2旗）、半月凹阵（3旗）或清旗。\n• 倍速与战术暂停（单机 2D）：顶栏支持 0.5x / 1x / 1.5x / 2x 调速与暂停键；暂停期间仍可落旗布阵，联机房锁定 1x。\n\n【多指平均分兵与残局优化】\n• 任意模式下按下 2–5 指即按 1/N 均等分流，松手保留落点。\n• 残局防偷大招：单机对局中兵力低于全场 5% 的极小残兵无法抢夺冻结/蒸发/黑洞/回溯/无敌；低于 1.5% 且 ≤40 颗持续 10 秒无增长将自动士气溃散归降。\n\n【据点、迷雾与风暴】\n• 据点：驻留约 4 秒占领，每 2 秒产兵（上限初始 2 倍），180 控点分或歼灭获胜。\n• 2D 开局可选「战争迷雾」「风暴收缩圈」及三档道具模式（标准 / 平衡竞技 / 无道具纯净）。":"[CAPTURE RULE · NOT 1:1 TRADE]\nEvery 4 hostile contacts deal 3 HP; at 0 HP a droplet converts with half HP. Trailing allies adjacent to damaged teammates continuously heal them (~4% per step). A wider concave arc or multi-side flank beats raw straight-line numbers!\n\n[ONE-HAND FLAGS & FORMATIONS (v2.16)]\n• FLAG mode: tap to drop up to 5 persistent balanced-split flags, drag to move, tap an existing flag to remove.\n• FORM: one-tap Merge (1), Pincer (2), Concave Arc (3), or Clear.\n• SPEED & TACTICAL PAUSE (solo 2D): 0.5x / 1x / 1.5x / 2x plus pause; you can place flags while paused. LAN stays locked at 1x.\n\n[MULTI-FINGER & ENDGAME]\n• Pressing 2–5 fingers divides evenly (1/N) in any mode.\n• Tiny stragglers (<5% in solo) cannot steal high-swing ultimates; <1.5% & <=40 dots sustained 10s without growth automatically rout.\n\n[CONQUEST, FOG & STORM]\n• Hold a site ~4s to capture (+troops every 2s, 180 points wins).\n• 2D setup supports optional Fog of War, Storm Ring, and 3 item modes (Standard / Balanced / No Items).");ScrollView scroll=new ScrollView(getContext());scroll.setScrollbarFadingEnabled(false);text.setTextColor(0xffe4efe9);scroll.addView(text);AlertDialog dialog=new AlertDialog.Builder(getContext()).setView(scroll).setPositiveButton(zh?"返回战场":"Return",null).create();dialog.show();if(dialog.getButton(-1)!=null){dialog.getButton(-1).setTypeface(p.getTypeface());dialog.getButton(-1).setTextColor(0xff4ce0a8);}}
 private int[] point(float x,float y){MyGLSurfaceView v=surface();float adjY=TouchTargets.applyVerticalOffset(y-v.getTop(),v.getHeight());int wx=Math.round(mapLeft+(x-v.getLeft())/v.getWidth()*mapW),wy=Math.round(mapBottom+(1-adjY/v.getHeight())*mapH);return new int[]{Math.max(0,Math.min(v.camera.width-1,wx)),Math.max(0,Math.min(v.camera.height-1,wy))};}
 private void cancelDraft(){boolean was=drawing;removeCallbacks(hold);if(drawing&&!tracking){surface().camera.following=wasFollowing;surface().camera.resetSmoothing();}drawing=tracking=false;pointer=-1;draft.clear();if(was)invalidateSiblings();}
 @Override public void onWindowFocusChanged(boolean focus){super.onWindowFocusChanged(focus);if(!focus){boolean wasFlag=draggingFlag>=0;cancelDraft();button=-1;draggingFlag=-1;if(wasFlag)invalidateSiblings();}}
 @Override protected void onDetachedFromWindow(){cancelDraft();super.onDetachedFromWindow();}
 @Override public boolean onTouchEvent(MotionEvent e){if(spectator()||snap==null)return false;int action=e.getActionMasked();float x=e.getX(),y=e.getY();
  if(action==MotionEvent.ACTION_DOWN){button=buttonAt(x,y);if(button>=0)return true;
   if(input==2||input==3||items().blocksTactical(x,y))return false;
   MyGLSurfaceView v=surface();if(x<v.getLeft()||x>=v.getRight()||y<v.getTop()||y>=v.getBottom())return false;int total=0;for(int g=0;g<3;g++)total+=snap.raw[snap.group(StaticBits.team,g)];if(total==0)return false;
   if(input==4){
    mapLeft=v.camera.left;mapBottom=v.camera.bottom;mapW=v.camera.viewWidth;mapH=v.camera.viewHeight;
    pointer=e.getPointerId(0);downX=x;downY=y;
    int hit=hitFlag(x,y);
    if(hit>=0){draggingFlag=hit;flagMoved=false;}
    else{
     int[] pt=point(x,y);
     if(flagCount<5){flagX[flagCount]=pt[0];flagY[flagCount]=pt[1];draggingFlag=flagCount++;}
     else{int near=0;float bd=Float.MAX_VALUE;for(int i=0;i<flagCount;i++){float dd=(float)Math.hypot(x-xx(flagX[i]),y-yy(flagY[i]));if(dd<bd){bd=dd;near=i;}}flagX[near]=pt[0];flagY[near]=pt[1];draggingFlag=near;}
     flagMoved=true;commitFlags();
    }
    invalidate();invalidateSiblings();return true;
   }
   v.camera.endTouch();wasFollowing=v.camera.following;v.camera.following=false;mapLeft=v.camera.left;mapBottom=v.camera.bottom;mapW=v.camera.viewWidth;mapH=v.camera.viewHeight;drawing=true;pointer=e.getPointerId(0);draft.clear();draft.add(point(x,y));downX=fingerX=x;downY=fingerY=y;if(input==0)postDelayed(hold,180);invalidate();invalidateSiblings();return true;
  }
  if(button>=0){if(action==MotionEvent.ACTION_UP){int b=button;button=-1;if(buttonAt(x,y)==b){performClick();chooseButton(b);}}else if(action==MotionEvent.ACTION_CANCEL)button=-1;return true;}
  if(draggingFlag>=0){
   if(action==MotionEvent.ACTION_CANCEL||action==MotionEvent.ACTION_POINTER_DOWN){draggingFlag=-1;pointer=-1;invalidate();invalidateSiblings();return true;}
   int idx=e.findPointerIndex(pointer);if(idx<0){draggingFlag=-1;pointer=-1;invalidate();invalidateSiblings();return true;}
   float fx=e.getX(idx),fy=e.getY(idx);
   if(action==MotionEvent.ACTION_MOVE&&(flagMoved||Math.hypot(fx-downX,fy-downY)>8*dp)){
    flagMoved=true;int[] pt=point(fx,fy);flagX[draggingFlag]=pt[0];flagY[draggingFlag]=pt[1];commitFlags();
   }else if(action==MotionEvent.ACTION_UP){
    if(!flagMoved&&draggingFlag<flagCount){for(int i=draggingFlag;i<flagCount-1;i++){flagX[i]=flagX[i+1];flagY[i]=flagY[i+1];}flagCount--;flagX[flagCount]=-1;flagY[flagCount]=-1;commitFlags();}
    draggingFlag=-1;pointer=-1;invalidateSiblings();
   }
   invalidate();return true;
  }
  if(!drawing)return false;
  if(action==MotionEvent.ACTION_CANCEL||action==MotionEvent.ACTION_POINTER_DOWN){cancelDraft();return true;}
  int index=e.findPointerIndex(pointer);if(index<0){cancelDraft();return true;}fingerX=e.getX(index);fingerY=e.getY(index);int[] next=point(fingerX,fingerY);
  if(input==0&&action==MotionEvent.ACTION_MOVE&&Math.hypot(fingerX-downX,fingerY-downY)>8*dp)startTracking();
  if(tracking){updateTracking(action==MotionEvent.ACTION_UP);if(action==MotionEvent.ACTION_UP){cancelDraft();note(zh?"松手继续追点 · 点选或拖动可替换":"Released · keeps the last target");}invalidate();return true;}
  if(input==1&&(action==MotionEvent.ACTION_MOVE||action==MotionEvent.ACTION_UP)){int[] last=draft.get(draft.size()-1);if(Math.hypot(last[0]-next[0],last[1]-next[1])>=5||action==MotionEvent.ACTION_UP){draft.add(next);if(draft.size()>384){ArrayList<int[]> reduced=new ArrayList<>();for(int i=0;i<draft.size();i+=2)reduced.add(draft.get(i));draft.clear();draft.addAll(reduced);}}}
  if(action==MotionEvent.ACTION_UP){if(input==0){draft.clear();draft.add(next);}for(short[][] packet:codec.route(selected,snap.generation(StaticBits.team),draft))send(packet);cancelDraft();note(zh?"命令已提交 · 松手继续执行":"Order submitted · continues after release");}
  invalidate();return true;
 }
 @Override public boolean performClick(){super.performClick();return true;}
}
