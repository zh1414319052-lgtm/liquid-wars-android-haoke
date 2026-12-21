// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

/** Versioned, viewer-filtered authority facts, never a second game simulation. */
public final class ExpeditionSnapshot {
 public static final int ITEMS=4,STRIDE=63;
 static final int BLACK_HOLE_LOOT=23,EVAPORATE_LOOT=24;
 public final int[] raw;
 public final int teams,time,duration,cutoff,recon,reconRemaining,loot,obstacles,anchors,chills;
 public final int lootBase,obstacleBase,anchorBase,chillBase;
 final int holeStart,holeUntil,holeStock,holeAbsorbed,lastHoleAbsorb,evapStock,evapReady;
 final boolean holeExempt;
 public ExpeditionSnapshot(int[] d){
  if(d==null||d.length<11||d[0]!=193||d[4]<2||d[4]>10)throw new IllegalArgumentException("Expedition header");
  raw=d;time=d[1];duration=d[2];cutoff=d[3];teams=d[4];recon=d[5];reconRemaining=d[6];loot=d[7];obstacles=d[8];anchors=d[9];chills=d[10];
  if(loot<0||loot>40||obstacles<0||obstacles>40||anchors<0||anchors>10||chills<0||chills>10)throw new IllegalArgumentException("Expedition bounds");
  lootBase=11+teams*STRIDE;obstacleBase=lootBase+loot*5;anchorBase=obstacleBase+obstacles*8;chillBase=anchorBase+anchors*4;
  int tail=chillBase+chills*4;
  if(tail+9!=d.length||d[tail]!=BlackHoleVisual.FACTS)throw new IllegalArgumentException("Expedition tail");
  holeStart=d[tail+1];holeUntil=d[tail+2];holeStock=d[tail+3];holeExempt=d[tail+4]!=0;
  holeAbsorbed=d[tail+5];lastHoleAbsorb=d[tail+6];evapStock=d[tail+7];evapReady=d[tail+8];
 }
 public int seat(int t){return 11+t*STRIDE;}
 public int count(int t){return raw[seat(t)];}
 public int bag(int t,int k){return k==ActiveSlots.BLACK_HOLE?holeStock:k==ActiveSlots.EVAPORATE?evapStock:raw[seat(t)+11+k];}
 public int cooldown(int t,int k){return k==ActiveSlots.BLACK_HOLE?Math.max(0,holeUntil-time):k==ActiveSlots.EVAPORATE?Math.max(0,evapReady-time):Math.max(0,raw[seat(t)+19+k]-time);}
 public String ranking(){
  Integer[] order=new Integer[teams];for(int i=0;i<teams;i++)order[i]=i;
  java.util.Arrays.sort(order,(a,b)->Integer.compare(raw[seat(b)+1],raw[seat(a)+1]));
  StringBuilder text=new StringBuilder(com.xenris.liquidwarsos.BattleText.t("远征结束 · 按真实粒子数排名\n\n","Expedition ended · Ranked by actual particle count\n\n"));
  int rank=1,previous=-1;
  for(int i=0;i<teams;i++){
   int t=order[i],n=raw[seat(t)+1];if(n!=previous)rank=i+1;previous=n;
   text.append(rank).append(". ").append(t==StaticBits.team?com.xenris.liquidwarsos.BattleText.t("你","You"):com.xenris.liquidwarsos.BattleText.t("席位 ","Seat ")+(t+1)).append(raw[seat(t)+10]!=0?com.xenris.liquidwarsos.BattleText.t(" · 电脑"," · AI"):com.xenris.liquidwarsos.BattleText.t(" · 真人"," · Human")).append("　").append(n).append(com.xenris.liquidwarsos.BattleText.t("颗\n"," units\n"));
  }
  return text.toString();
 }
}
