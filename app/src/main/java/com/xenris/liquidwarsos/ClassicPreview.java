// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import android.app.Activity;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PathMeasure;
import android.graphics.RectF;
import android.os.SystemClock;
import android.util.TypedValue;
import android.view.View;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import com.xenris.liquidwarsos.ui.MenuSkin;

import static com.xenris.liquidwarsos.BattleText.t;

/** Only the preview is annotated. Scenarios never set a player's initial
 * position, input, or camera. The selected orientation follows the map ID. */
final class ClassicPreview {
    private final Activity host;
    private final MenuSkin skin;
    private final ImageView art;
    private final Diagram diagram;
    private final Button preview,original;
    private final TextView tactic,description;
    private int id,flip;

    ClassicPreview(Activity a,LinearLayout form){
        host=a;
        skin=new MenuSkin(a);
        art=a.findViewById(R.id.map_imageview);
        FrameLayout card=a.findViewById(R.id.map_preview_card);
        diagram=new Diagram(art);
        diagram.setId(R.id.classic_overlay);
        diagram.setVisibility(View.GONE);
        diagram.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        card.addView(diagram,1,new FrameLayout.LayoutParams(-1,-1));
        LinearLayout hint=skin.column();
        hint.setBackground(skin.surface(0xff102730,10,0xff2d505b));
        hint.setPadding(skin.dp(10),skin.dp(6),skin.dp(10),skin.dp(8));
        LinearLayout headline=skin.row();
        tactic=skin.text("",13f,0xffffdc9a,true);
        tactic.setSingleLine();
        tactic.setAutoSizeTextTypeUniformWithConfiguration(9,14,1,TypedValue.COMPLEX_UNIT_SP);
        headline.addView(tactic,new LinearLayout.LayoutParams(0,-1,1));
        preview=small("",R.id.classic_routes,this::toggle);
        headline.addView(preview,new LinearLayout.LayoutParams(skin.dp(104),-1));
        hint.addView(headline,new LinearLayout.LayoutParams(-1,skin.dp(32)));
        description=skin.text("",11.5f,0xffc7dee1,false);
        description.setLineSpacing(skin.dp(2),1);
        description.setPadding(0,skin.dp(3),0,0);
        hint.addView(description,new LinearLayout.LayoutParams(-1,-2));
        LinearLayout.LayoutParams row=new LinearLayout.LayoutParams(-1,-2);
        row.topMargin=skin.dp(7);
        form.addView(hint,row);

        LinearLayout facing=skin.row();
        original=small(t("视频朝向","Video view"),R.id.classic_original,()->apply(ClassicPair.original(id)));
        facing.addView(original,new LinearLayout.LayoutParams(0,-1,1));
        for(int axis=1;axis<=2;++axis){
            final int bit=axis;
            Button b=small(axis==1?t("左右翻转","Flip left/right"):t("上下翻转","Flip up/down"),
                    axis==1?R.id.classic_flip_x:R.id.classic_flip_y,()->apply(flip^bit));
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);
            lp.leftMargin=skin.dp(6);
            facing.addView(b,lp);
        }
        LinearLayout.LayoutParams footer=new LinearLayout.LayoutParams(-1,skin.dp(32));
        footer.topMargin=skin.dp(6);
        form.addView(facing,footer);
        art.setOnClickListener(v->toggle());
    }
    private Button small(String label,int tag,Runnable action){
        Button b=skin.button(label,action);
        b.setId(tag);
        b.setMinHeight(0);
        b.setMinimumHeight(0);
        b.setSingleLine();
        b.setTextColor(0xffb7d8dc);
        b.setPadding(skin.dp(3),0,skin.dp(3),0);
        b.setTextSize(12);
        b.setAutoSizeTextTypeUniformWithConfiguration(8,12,1,TypedValue.COMPLEX_UNIT_SP);
        return b;
    }
    private void toggle(){
        boolean show=diagram.getVisibility()!=View.VISIBLE;
        diagram.setVisibility(show?View.VISIBLE:View.GONE);
        diagram.start=SystemClock.uptimeMillis();
        setLabel();
    }
    private void setLabel(){
        boolean show=diagram.getVisibility()==View.VISIBLE;
        preview.setText(show?t("收起示意","Hide routes"):t("分路示意","Show routes"));
        preview.setSelected(show);
        preview.setTextColor(show?0xff0a302a:MenuSkin.ACCENT);
        preview.setBackground(skin.surface(show?MenuSkin.ACCENT:0xff163735,9,0xff3f9076));
    }
    void showMap(int selection){
        if(id!=selection){
            id=selection;
            boolean reef=id==ClassicPair.REEF;
            tactic.setText(reef?t("双岔突围","Break out"):t("绕岛夹击","Pincer move"));
            description.setText(reef?
                    t("A、B 两队沿各自的珊瑚岔道撤出，到湾口合兵，别在盲湾里恋战。",
                      "Take A and B out of separate channels. Regroup at the mouth before engaging."):
                    t("A 队走短线堵住窄口，B 队绕过小晶岛夹击。出生位置每局不同。",
                      "Hold the gap with A. Send B around the crystal to flank. Spawns vary."));
            setLabel();
        }
        display(ClassicPair.orientation(host,id));
    }
    private void apply(int next){
        SetupPreferences.store(host).edit().putInt("featured.flip."+id,next).apply();
        display(next);
    }
    private void display(int next){
        flip=next;
        art.setScaleX((next&1)==0?1:-1);
        art.setScaleY((next&2)==0?1:-1);
        boolean defaultFacing=next==ClassicPair.original(id);
        original.setSelected(defaultFacing);
        original.setTextColor(defaultFacing?0xffffda89:0xffd6e7e9);
        original.setBackground(skin.surface(defaultFacing?0xff392f21:0xff132d38,9,defaultFacing?0xff946f38:0xff3b6171));
        diagram.set(id,next);
    }

    /** Waypoints use the old 800 x 480 collision grid, viewed at flip 3.
     * Every segment is tested for wall clearance by ClassicPairTest. */
    static final int[][] CRYSTAL={
        {400,132, 440,192, 500,212, 548,180},
        {400,132, 472,56, 552,32, 612,84, 608,112, 584,152, 564,164, 548,180}
    };
    static final int[][] CORAL={
        {212,268, 320,196, 472,204, 532,260},
        {252,364, 332,320, 392,344, 420,344, 532,260}
    };
    private static final class Diagram extends View {
        private final ImageView art;
        private final Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF bounds=new RectF(),last=new RectF();
        private final Path[] paths={new Path(),new Path()};
        private final PathMeasure[] metrics={new PathMeasure(),new PathMeasure()};
        private final float[] at=new float[2];
        private final int[] ink={0xff7affc1,0xffffd983};
        private int id,flip;
        private long start;
        Diagram(ImageView image){
            super(image.getContext());
            art=image;
            pen.setStrokeCap(Paint.Cap.ROUND);
            pen.setStrokeJoin(Paint.Join.ROUND);
            pen.setTextAlign(Paint.Align.CENTER);
            pen.setFakeBoldText(true);
        }
        void set(int next,int bits){
            if(id==next&&flip==bits)return;
            id=next;
            flip=bits;
            start=SystemClock.uptimeMillis();
            last.setEmpty();
            invalidate();
        }
        private void refresh(){
            last.set(bounds);
            int[][] courses=id==ClassicPair.REEF?CORAL:CRYSTAL;
            for(int i=0;i<2;i++){
                Path path=paths[i];
                path.reset();
                int[] points=courses[i];
                for(int j=0;j<points.length;j+=2){
                    float x=points[j]/800f,y=points[j+1]/480f;
                    x=bounds.left+bounds.width()*((flip&1)==0?1-x:x);
                    y=bounds.top+bounds.height()*((flip&2)==0?1-y:y);
                    if(j==0)path.moveTo(x,y);else path.lineTo(x,y);
                }
                metrics[i].setPath(path,false);
            }
        }
        @Override protected void onDraw(Canvas c){
            if(art.getDrawable()==null)return;
            bounds.set(art.getDrawable().getBounds());
            art.getImageMatrix().mapRect(bounds);
            if(bounds.isEmpty())return;
            if(!last.equals(bounds))refresh();
            float u=Math.min(bounds.width()/480f,bounds.height()/218f);
            float cycle=((SystemClock.uptimeMillis()-start)%3000)/3000f;
            for(int i=0;i<2;i++){
                pen.setStyle(Paint.Style.STROKE);
                pen.setColor(0xde001822);pen.setStrokeWidth(5.2f*u);
                c.drawPath(paths[i],pen);
                pen.setColor(ink[i]);pen.setStrokeWidth(2.7f*u);
                c.drawPath(paths[i],pen);
                float length=metrics[i].getLength();
                pen.setStyle(Paint.Style.FILL);
                for(int k=0;k<3;k++){
                    float f=Math.min(1,cycle*1.28f-k*.036f);
                    if(f<=0||f>=1)continue;
                    metrics[i].getPosTan(f*length,at,null);
                    pen.setColor(0xff052132);
                    c.drawCircle(at[0],at[1],u*(4.6f-k*.6f),pen);
                    pen.setColor(ink[i]);
                    c.drawCircle(at[0],at[1],u*(3.3f-k*.6f),pen);
                }
                metrics[i].getPosTan(length*(id==ClassicPair.REEF?.05f:.21f),at,null);
                pen.setColor(0xff082435);c.drawCircle(at[0],at[1],11*u,pen);
                pen.setColor(ink[i]);c.drawCircle(at[0],at[1],9.3f*u,pen);
                pen.setColor(0xff092336);pen.setTextSize(12*u);
                c.drawText(i==0?"A":"B",at[0],at[1]+4*u,pen);
            }
            metrics[0].getPosTan(metrics[0].getLength(),at,null);
            pen.setColor(0xff14202c);
            c.drawCircle(at[0],at[1],7.3f*u,pen);
            pen.setColor(0xffffffff);pen.setStyle(Paint.Style.STROKE);pen.setStrokeWidth(2.3f*u);
            c.drawCircle(at[0],at[1],5*u,pen);
            if(isShown()&&hasWindowFocus()&&android.animation.ValueAnimator.areAnimatorsEnabled())
                postInvalidateDelayed(32);
        }
        @Override public void onWindowFocusChanged(boolean hasFocus){
            super.onWindowFocusChanged(hasFocus);
            if(hasFocus)invalidate();
        }
    }
}
