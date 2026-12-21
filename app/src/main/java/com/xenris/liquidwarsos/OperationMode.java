// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;
import android.app.Activity;import android.graphics.Typeface;import android.view.View;import android.view.ViewGroup;import android.widget.*;
/** Shared setup and tie-breaker; classic mode retains its existing winner rules. */
public final class OperationMode {
 public static int compare(int a,int b){if(StaticBits.operationsMode==1){int alive=Integer.compare(AllianceRules.score(a)>0?1:0,AllianceRules.score(b)>0?1:0);if(alive!=0)return alive;int d=Integer.compare(NativeInterface.operationScore(a),NativeInterface.operationScore(b));if(d!=0)return d;}return Integer.compare(AllianceRules.score(a),AllianceRules.score(b));}
 public static boolean wins(int t){return NativeInterface.operationWinner()==t||(NativeInterface.totalParticles()>0&&AllianceRules.score(t)==NativeInterface.totalParticles());}
 public static void bind(Activity a,boolean editable,Runnable changed){
  android.content.SharedPreferences preferences=SetupPreferences.store(a);String setting=SetupPreferences.scope(a)+".mode";
  int preset=a.getIntent()!=null?a.getIntent().getIntExtra("presetOperationsMode",-1):-1;
  if(editable)StaticBits.operationsMode=preset>=0?Math.max(0,Math.min(1,preset)):Math.max(0,Math.min(1,preferences.getInt(setting,0)));
  View sibling=a.findViewById(R.id.teamsize_spinner);if(sibling==null)return;
  boolean inline="inline".equals(sibling.getTag());
  ViewGroup parent=(ViewGroup)sibling.getParent();
  // Walk up to the nearest vertical LinearLayout or TableLayout so inline horizontal field rows stay intact.
  while(parent!=null&&!(parent instanceof android.widget.TableLayout)&&!(parent instanceof LinearLayout&&((LinearLayout)parent).getOrientation()==LinearLayout.VERTICAL)){if(!(parent.getParent() instanceof ViewGroup))break;parent=(ViewGroup)parent.getParent();}
  if(parent==null)return;
  boolean zh="zh".equals(a.getResources().getConfiguration().getLocales().get(0).getLanguage());
  float dp=a.getResources().getDisplayMetrics().density;
  Spinner pick=new androidx.appcompat.widget.AppCompatSpinner(a,Spinner.MODE_DIALOG);
  pick.setContentDescription(zh?"玩法模式":"Game mode");
  pick.setPrompt(zh?"玩法模式":"Game mode");
  ArrayAdapter<String> adapter=new ArrayAdapter<>(a,inline?R.layout.ui_spinner_item_right:R.layout.ui_spinner_item,zh?new String[]{"经典吞噬","据点争夺"}:new String[]{"Classic","Conquest"});
  adapter.setDropDownViewResource(R.layout.ui_spinner_dropdown_item);
  pick.setAdapter(adapter);pick.setSelection(StaticBits.operationsMode);pick.setEnabled(editable);
  if(inline){
   LinearLayout row=new LinearLayout(a);row.setOrientation(LinearLayout.HORIZONTAL);row.setGravity(android.view.Gravity.CENTER_VERTICAL);
   row.setBackgroundResource(R.drawable.ui_field);row.setPadding(Math.round(11*dp),0,0,0);
   TextView label=new TextView(a);label.setTextColor(0xff9bb5ae);label.setText(zh?"玩法：":"Mode:");label.setTextSize(11.5f);row.addView(label);
   row.addView(new Space(a),new LinearLayout.LayoutParams(0,1,1f));
   pick.setBackgroundResource(R.drawable.ui_spinner_inline_bg);
   pick.setGravity(android.view.Gravity.END|android.view.Gravity.CENTER_VERTICAL);
   pick.setMinimumWidth(Math.round(68*dp));
   row.addView(pick,new LinearLayout.LayoutParams(-2,-1));
   LinearLayout.LayoutParams rlp=new LinearLayout.LayoutParams(-1,Math.round(30*dp));rlp.bottomMargin=Math.round(3*dp);
   parent.addView(row,rlp);
  }else{
   LinearLayout row=new LinearLayout(a);row.setOrientation(LinearLayout.VERTICAL);row.setPadding(0,Math.round(4*dp),0,Math.round(6*dp));
   TextView label=new TextView(a);label.setTextColor(0xff9bb5ae);label.setText(zh?"玩法 · 据点产兵，180 控点获胜":"Mode · Capture & reach 180 pts");label.setTextSize(12);row.addView(label);
   pick.setBackgroundResource(R.drawable.ui_spinner_bg);
   row.addView(pick,new LinearLayout.LayoutParams(-1,Math.round(40*dp)));
   parent.addView(row);
  }
  final boolean[] skipInitial={preset>=0};
  pick.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){public void onNothingSelected(AdapterView<?> p){}public void onItemSelected(AdapterView<?> p,View v,int position,long id){StaticBits.operationsMode=position;if(skipInitial[0]){skipInitial[0]=false;return;}if(editable)preferences.edit().putInt(setting,position).apply();if(changed!=null)changed.run();}});
 }
}
