// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.Drawable;
import android.view.View;
import android.view.animation.LinearInterpolator;
import com.xenris.liquidwarsos.R;

/** Android lobby graphics using the same cuts, particle badges and palette as shoals/hud.gd. */
final class AtlasArt {
    static final int INK=0xfff6fbff, MUTED=0xffb8d1df, SKY=0xff7cdbff, GOLD=0xffffca6b,
        NAVY=0xff062333, BLUE=0xff52d5ff, EDGE=0xff3f608a, PINK=0xffff739d, DANGER=0xffffa263;
    static final int[] TEAM={0xff69c7ff,0xffff5685,0xffffbd4c,0xff48e9bc,0xffbf88ff,0xffb9ee56};
    static final int BACK=1,WIFI=2,BT=3,HALL=4,ADD=5,REFRESH=6,JOIN=7,CHECK=8,PLAY=9,FLAG=10,
        ARROW=11,SEARCH=12,GEAR=13,SHIELD=14,TEAM_ICON=15,MAP=16,STAR=17,BOOK=18,EYE=19,LAB=20,ANCHOR=21;
    static final int BASE=0,ACTIVE=1,PRIMARY=2,AMBER=3,PLAIN=4,ROUND=5;
    private AtlasArt(){}
    private static final int AA=Paint.ANTI_ALIAS_FLAG;
    static void cut(Path p,float l,float t,float r,float b,float k){
        p.rewind();p.moveTo(l+k,t);p.lineTo(r,t);p.lineTo(r,b-k);p.lineTo(r-k,b);p.lineTo(l,b);p.lineTo(l,t+k);p.close();
    }
    static void chip(Canvas c,Path p,Paint a,float x,float y,float r,int color){
        float h=.865f*r;
        p.rewind();p.moveTo(x-r,y);p.lineTo(x-r*.5f,y-h);p.lineTo(x+r*.5f,y-h);
        p.lineTo(x+r,y);p.lineTo(x+r*.5f,y+h);p.lineTo(x-r*.5f,y+h);p.close();
        a.setStyle(Paint.Style.FILL);a.setColor(color&0xffffff|0x91000000);c.drawPath(p,a);
        a.setStyle(Paint.Style.STROKE);a.setStrokeWidth(r*.11f);a.setColor(color);c.drawPath(p,a);
        a.setStyle(Paint.Style.FILL);a.setColor(0xffedfaff);c.drawCircle(x,y,r*.36f,a);
    }
    static abstract class Art extends Drawable {
        final Paint p=new Paint(AA|Paint.FILTER_BITMAP_FLAG);
        final Path path=new Path();
        @Override public int getOpacity(){return PixelFormat.TRANSLUCENT;}
        @Override public void setAlpha(int alpha){p.setAlpha(alpha);}
        @Override public void setColorFilter(ColorFilter filter){p.setColorFilter(filter);}
    }
    static final class Plate extends Art {
        final float unit;
        final int style;
        Plate(float unit,int style){this.unit=unit;this.style=style;}
        @Override public boolean isStateful(){return true;}
        @Override protected boolean onStateChange(int[] s){invalidateSelf();return true;}
        @Override public void draw(Canvas c){
            Rect b=getBounds();
            boolean pressed=false,enabled=false;
            for(int v:getState()){
                if(v==android.R.attr.state_pressed||v==android.R.attr.state_focused)pressed=true;
                if(v==android.R.attr.state_enabled)enabled=true;
            }
            int bg=0xe70b203c,edge=0xd96182aa;
            if(style==PRIMARY){bg=enabled?(pressed?0xff36adea:BLUE):0xff1e3c60;edge=enabled?0xffbafaff:0xff43658b;}
            else if(style==ACTIVE){bg=0xf015417c;edge=0xff7cdeff;}
            else if(style==AMBER){edge=0xccffca6b;bg=0xe90b1d34;}
            else if(style==PLAIN&&!pressed)return;
            if(pressed&&style!=PRIMARY)bg=0xff214d77;
            float d=Math.max(1,unit*1.05f);
            p.setStyle(Paint.Style.FILL);
            if(style==ROUND){
                float r=Math.min(b.width(),b.height())*.408f;
                p.setColor(bg);c.drawCircle(b.exactCenterX(),b.exactCenterY(),r,p);
                p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(d*1.7f);p.setColor(edge);
                c.drawCircle(b.exactCenterX(),b.exactCenterY(),r,p);return;
            }
            float offset=style==PRIMARY&&enabled?unit*5:0;
            float k=Math.min(b.height()*.22f,unit*(style==PRIMARY?18:12));
            if(offset>0){
                cut(path,b.left+d,b.top+d+offset,b.right-d,b.bottom-d,k);
                p.setColor(0xff2168c4);c.drawPath(path,p);
            }
            cut(path,b.left+d,b.top+d+(pressed?offset*.6f:0),b.right-d,b.bottom-d-(pressed?offset*.4f:offset),k);
            p.setColor(bg);c.drawPath(path,p);
            p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(d*(style==PRIMARY?2:1.55f));p.setColor(edge);c.drawPath(path,p);
        }
    }
    static final class Glyph extends Art {
        final int kind,color,size;
        Glyph(int kind,int color,int size){this.kind=kind;this.color=color;this.size=size;setBounds(0,0,size,size);}
        @Override public int getIntrinsicHeight(){return size;}
        @Override public int getIntrinsicWidth(){return size;}
        @Override public void draw(Canvas c){
            Rect b=getBounds();int depth=c.save();
            c.translate(b.exactCenterX(),b.exactCenterY());c.scale(b.width()/32f,b.height()/32f);
            symbol(c,p,path,kind,color);c.restoreToCount(depth);
        }
    }
    static void symbol(Canvas c,Paint p,Path v,int kind,int color){
        p.setStrokeCap(Paint.Cap.ROUND);p.setStrokeJoin(Paint.Join.ROUND);p.setStrokeWidth(2.25f);
        p.setStyle(Paint.Style.STROKE);p.setColor(color);v.rewind();
        switch(kind){
            case BACK:case ARROW:
                if(kind==ARROW)c.rotate(180);
                v.moveTo(-1,-10);v.lineTo(-11,0);v.lineTo(-1,10);v.moveTo(-10,0);v.lineTo(11,0);break;
            case WIFI:
                for(int r=8;r<=24;r+=7)c.drawArc(-r,10-r,r,10+r,226,88,false,p);
                p.setStyle(Paint.Style.FILL);c.drawCircle(0,10,2.45f,p);return;
            case BT:
                v.moveTo(-9,-8);v.lineTo(8,7);v.lineTo(0,14);v.lineTo(0,-14);v.lineTo(8,-7);v.lineTo(-9,8);break;
            case HALL:
                for(int i=0;i<4;i++){int x=(i%2)*14-12,y=(i/2)*14-12;c.drawRect(x,y,x+10,y+10,p);}return;
            case ADD:v.moveTo(-10,0);v.lineTo(10,0);v.moveTo(0,-10);v.lineTo(0,10);p.setStrokeWidth(3);break;
            case REFRESH:
                c.drawArc(-11,-11,11,11,-40,302,false,p);v.moveTo(1,-7);v.lineTo(9,-7);v.lineTo(9,-14);break;
            case JOIN:
                v.moveTo(-3,-12);v.lineTo(11,-12);v.lineTo(11,12);v.lineTo(-3,12);
                v.moveTo(-13,0);v.lineTo(4,0);v.moveTo(-2,-6);v.lineTo(4,0);v.lineTo(-2,6);break;
            case CHECK:v.moveTo(-11,0);v.lineTo(-3,8);v.lineTo(11,-8);p.setStrokeWidth(3);break;
            case PLAY:v.moveTo(-8,-12);v.lineTo(12,0);v.lineTo(-8,12);v.close();p.setStyle(Paint.Style.FILL);break;
            case FLAG:v.moveTo(-9,13);v.lineTo(-9,-11);v.lineTo(12,-11);v.lineTo(6,-4);v.lineTo(12,3);v.lineTo(-9,3);break;
            case SEARCH:c.drawCircle(-3,-3,9,p);v.moveTo(4,4);v.lineTo(12,12);break;
            case GEAR:
                c.drawCircle(0,0,9,p);c.drawCircle(0,0,3,p);
                for(int i=0;i<8;i++){c.drawLine(0,-10,0,-13,p);c.rotate(45);}return;
            case SHIELD:v.moveTo(0,-13);v.lineTo(11,-8);v.lineTo(10,5);v.lineTo(0,13);v.lineTo(-10,5);v.lineTo(-11,-8);v.close();
                v.moveTo(-5,0);v.lineTo(-1,4);v.lineTo(5,-3);break;
            case TEAM_ICON:c.drawCircle(-4,-6,5,p);c.drawArc(-14,2,6,20,180,180,false,p);
                c.drawArc(4,-10,12,-2,-90,180,false,p);c.drawArc(-2,1,14,18,-86,86,false,p);return;
            case MAP:v.moveTo(-13,-8);v.lineTo(-4,-12);v.lineTo(4,-8);v.lineTo(13,-12);v.lineTo(13,8);
                v.lineTo(4,12);v.lineTo(-4,8);v.lineTo(-13,12);v.close();v.moveTo(-4,-12);v.lineTo(-4,8);v.moveTo(4,-8);v.lineTo(4,12);break;
            case STAR:v.moveTo(0,-14);v.lineTo(4,-4);v.lineTo(14,0);v.lineTo(4,4);v.lineTo(0,14);
                v.lineTo(-4,4);v.lineTo(-14,0);v.lineTo(-4,-4);v.close();break;
            case BOOK:c.drawRoundRect(-11,-13,11,13,2,2,p);v.moveTo(-5,-13);v.lineTo(-5,13);v.moveTo(0,-6);v.lineTo(6,-6);break;
            case EYE:v.moveTo(-14,0);v.quadTo(0,-19,14,0);v.quadTo(0,19,-14,0);c.drawCircle(0,0,4,p);break;
            case LAB:v.moveTo(-5,-13);v.lineTo(5,-13);v.moveTo(3,-13);v.lineTo(3,-4);v.lineTo(12,11);
                v.lineTo(-12,11);v.lineTo(-3,-4);v.lineTo(-3,-13);c.drawLine(-5,2,5,2,p);break;
            case ANCHOR:c.drawCircle(0,-9,4,p);v.moveTo(0,-5);v.lineTo(0,12);v.moveTo(-7,-2);v.lineTo(7,-2);
                v.moveTo(-13,1);v.quadTo(-11,12,0,12);v.quadTo(11,12,13,1);break;
            default:return;
        }
        c.drawPath(v,p);
    }
    private static Bitmap backdrop;
    static Bitmap backdrop(Context context){
        if(backdrop==null){
            BitmapFactory.Options o=new BitmapFactory.Options();
            o.inSampleSize=2;o.inScaled=false;
            backdrop=BitmapFactory.decodeResource(context.getResources(),R.drawable.fjord_hero,o);
        }
        return backdrop;
    }
    static void cover(Canvas c,Paint p,Bitmap image,float w,float h){
        if(image==null)return;
        float scale=Math.max(w/image.getWidth(),h/image.getHeight());
        float left=(w-image.getWidth()*scale)*.5f,top=(h-image.getHeight()*scale)*.5f;
        int checkpoint=c.save();
        c.translate(left,top);c.scale(scale,scale);c.drawBitmap(image,0,0,p);
        c.restoreToCount(checkpoint);
    }
    static final class Backdrop extends Art {
        final Bitmap image;
        Backdrop(Context ctx){image=backdrop(ctx);}
        private Shader veil;
        @Override protected void onBoundsChange(Rect b){
            if(b.width()>0)veil=new LinearGradient(0,0,b.width(),b.height(),
                    new int[]{0xf0031026,0xe7081d3b,0xd904112a,0xe30c1432},null,Shader.TileMode.CLAMP);
        }
        @Override public void draw(Canvas c){
            int w=getBounds().width(),h=getBounds().height();
            c.drawColor(0xff031128);cover(c,p,image,w,h);
            p.setShader(veil);c.drawRect(0,0,w,h,p);p.setShader(null);
        }
    }
    /** Cropped top view from the selected battlefield, with dark fades only behind type. */
    static final class Preview extends View {
        final Paint a=new Paint(AA|Paint.FILTER_BITMAP_FLAG);
        final Path mask=new Path();
        final float unit;
        private Bitmap image;
        private Shader gradients;
        Preview(Context ctx,float scale){super(ctx);unit=scale;}
        void arena(int id){
            image=null;
            if(id>0)try(java.io.InputStream in=getContext().getAssets().open(
                    String.format(java.util.Locale.ROOT,"room-cards/%02d.webp",id))){
                image=BitmapFactory.decodeStream(in);
            }catch(java.io.IOException ignored){}
            if(image==null)image=backdrop(getContext());
            invalidate();
        }
        @Override protected void onSizeChanged(int w,int h,int oldW,int oldH){
            if(w==0||h==0)return;
            cut(mask,unit,unit,w-unit,h-unit,Math.min(h*.16f,unit*27));
            gradients=new LinearGradient(0,0,0,h,new int[]{0x84000e2a,0x19020f24,0x07031227,0xef031329,0xfc06152a},
                    new float[]{0,.2f,.41f,.85f,1},Shader.TileMode.CLAMP);
        }
        @Override protected void onDraw(Canvas c){
            int w=getWidth(),h=getHeight(),s=c.save();
            c.clipPath(mask);c.drawColor(0xff0c2846);
            a.setStyle(Paint.Style.FILL);cover(c,a,image,w,h);
            a.setShader(gradients);c.drawRect(0,0,w,h,a);a.setShader(null);
            c.restoreToCount(s);
            a.setColor(0xc971ace6);a.setStrokeWidth(unit*1.6f);a.setStyle(Paint.Style.STROKE);c.drawPath(mask,a);
            a.setStrokeWidth(unit*3);a.setColor(SKY);
            c.drawLine(unit*32,unit*1.5f,unit*137,unit*1.5f,a);
            c.drawLine(w-unit*136,h-unit*1.5f,w-unit*32,h-unit*1.5f,a);
        }
    }
    /** A sweep is decorative; only the actual discovery adapter inserts peer rows. */
    static final class Signal extends View {
        final Paint a=new Paint(AA);
        final Path shape=new Path();
        final int kind;
        final RadialGradient glow=new RadialGradient(0,0,118,new int[]{0x80247ef3,0x38135fd1,0x000251ca},null,Shader.TileMode.CLAMP);
        final SweepGradient sweep=new SweepGradient(0,0,new int[]{0,0,0x0745cfff,0x535addff,0},new float[]{0,.7f,.82f,.998f,1});
        private long start;
        Signal(Context context,int kind){super(context);this.kind=kind;setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);}
        @Override protected void onAttachedToWindow(){super.onAttachedToWindow();start=android.os.SystemClock.uptimeMillis();}
        @Override protected void onDraw(Canvas c){
            float s=Math.min(Math.min(getWidth(),getHeight())/236f,getResources().getDisplayMetrics().heightPixels/800f);
            boolean animate=isShown()&&getWindowVisibility()==VISIBLE&&ValueAnimator.areAnimatorsEnabled();
            float angle=animate?((android.os.SystemClock.uptimeMillis()-start)%3750)*.096f:320;
            int d=c.save();c.translate(getWidth()/2f,getHeight()/2f);c.scale(s,s);
            a.setStyle(Paint.Style.FILL);a.setShader(glow);c.drawCircle(0,0,118,a);a.setShader(null);
            a.setStyle(Paint.Style.STROKE);a.setColor(0x4d619ad7);a.setStrokeWidth(1.2f);
            for(int i=0;i<3;i++)c.drawCircle(0,0,52+22*i,a);
            for(int i=0;i<48;i++){
                a.setColor(i%6==0?0x9952d5ff:0x5d5b97d7);
                c.drawLine(0,101,0,i%6==0?109:104,a);c.rotate(7.5f);
            }
            int r=c.save();c.rotate(angle);a.setStyle(Paint.Style.FILL);a.setShader(sweep);c.drawCircle(0,0,96,a);
            a.setShader(null);a.setColor(0xb974eaff);a.setStrokeWidth(1.4f);c.drawLine(38,0,96,0,a);c.restoreToCount(r);
            a.setStyle(Paint.Style.STROKE);a.setColor(SKY);a.setStrokeWidth(2.2f);
            c.drawArc(-96,-96,96,96,196,38,false,a);c.drawArc(-96,-96,96,96,16,38,false,a);
            a.setColor(0xff0d3260);a.setStyle(Paint.Style.FILL);c.drawCircle(0,0,39,a);
            a.setStyle(Paint.Style.STROKE);a.setColor(SKY);c.drawCircle(0,0,39,a);
            c.scale(1.45f,1.45f);symbol(c,a,shape,kind,INK);c.restoreToCount(d);
            if(animate)postInvalidateDelayed(42);
        }
    }
    static final class TeamDot extends View {
        final Paint a=new Paint(AA);
        final Path shape=new Path();
        final int team;
        TeamDot(Context context,int team){super(context);this.team=team;}
        @Override protected void onDraw(Canvas c){
            float x=getWidth()/2f,y=getHeight()/2f,r=Math.min(x,y)*.78f;
            chip(c,shape,a,x,y,r,TEAM[team]);
        }
    }
}
