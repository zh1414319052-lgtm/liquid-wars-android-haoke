// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.net;

import java.io.*;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Ordered input stream for a single 3D match. One copy of the same C++ world
 * runs on each device. The host orders commands and supplies the only clock.
 * Both TCP and paired RFCOMM carry this stream without any Android UI objects.
 */
public final class FleetSession implements Closeable {
    public static final int PORT=51057;
    public static final int CONNECTING=0, WAITING=1, LOADING=2, LIVE=3, CLOSED=4;
    public static final int LOST=1, VERSION=2, FULL=3, DESYNC=4, TIMEOUT=5, FAILED=6;
    private static final int HELLO=1, CONFIG=2, SEATS=3, READY=4, LAUNCH=5, LOADED=6,
            BEGIN=7, INPUT=8, FRAME=9, ALIVE=10, END=11, COMPLETE=12;
    // 02: gene deal, allied strongholds and the time-up ranking changed the
    // shared rules. Mixed builds must part at the handshake, not mid-battle.
    private static final int FORMAT=0x4c573304;
    private static final int MAX_ORDERS=48, MAX_QUEUE=180, CHECK_PERIOD=32;
    private static final int[] EMPTY=new int[0];
    public final boolean host;
    public final boolean bluetooth;
    private final GameTransport.ListenerFactory factory;
    private final GameTransport.Connector connector;
    private GameTransport.Listener listener;
    private final ArrayList<Peer> links=new ArrayList<>();
    private final Peer[] seats=new Peer[6];
    private final ArrayBlockingQueue<int[]> incoming=new ArrayBlockingQueue<>(MAX_QUEUE);
    private final int[] orders=new int[5*MAX_ORDERS];
    private final int[] received=new int[6];
    private int words, forcedPilots, accumulator, sequence;
    private int connected=1, prepared=1, loaded, initialMask;
    private int local=-1, initialDigest, error, departed;
    private long started=now(), loadingSince;
    private int phase=CONNECTING;
    private boolean completed;
    private Setup setup;

    public static final class Setup {
        public final int map,teams,level,seed,rules;
        public Setup(int map,int teams,int level,int seed,int rules) {
            if(map<1||map>50||teams<2||teams>6||level<0||level>3||seed<0||seed>0x3fffffff||
                    rules<0||rules>1023685||rules%10>=teams||rules/10%10>8||rules/100%10>6)
                throw new IllegalArgumentException("Invalid 3D room");
            this.map=map;this.teams=teams;this.level=level;this.seed=seed;this.rules=rules;
        }
        public int[] pack(){return new int[]{map,teams,level,seed,rules};}
    }
    public interface Machine {
        // Returns the simulation checkpoint when requested.
        int step(int ticks,int[] commands,boolean checkpoint);
    }
    public static FleetSession host(Setup setup,GameTransport.ListenerFactory factory,boolean bluetooth){
        FleetSession room=new FleetSession(setup,factory,null,bluetooth);
        room.start();
        return room;
    }
    public static FleetSession join(GameTransport.Connector connector,boolean bluetooth){
        FleetSession room=new FleetSession(null,null,connector,bluetooth);
        room.start();
        return room;
    }
    private FleetSession(Setup s,GameTransport.ListenerFactory f,GameTransport.Connector c,boolean bt){
        setup=s;factory=f;connector=c;bluetooth=bt;host=f!=null;
        if(host)local=0;
    }
    private static long now(){return System.nanoTime()/1000000L;}
    private static Thread launch(String name,Runnable work){
        Thread thread=new Thread(work,"Fleet-"+name);thread.setDaemon(true);thread.start();return thread;
    }
    public synchronized int phase(){return phase;}
    public synchronized int error(){return error;}
    public synchronized int player(){return local;}
    public synchronized int players(){return connected;}
    public synchronized int ready(){return prepared;}
    public synchronized Setup setup(){return setup;}
    public synchronized int frame(){return sequence;}
    public synchronized int takeDeparted(){int result=departed;departed=0;return result;}
    public synchronized int[] settings(){
        if(phase!=LOADING)return EMPTY;
        return new int[]{setup.map,setup.teams,setup.level,setup.seed,setup.rules,local,initialMask,bluetooth?1:0};
    }
    private void start(){
        launch("watch",this::watch);
        launch(host?"listen":"connect",()->{
            try {
                if(host) {
                    GameTransport.Listener next=factory.open();
                    synchronized(this){
                        if(phase==CLOSED){GameTransport.close(next);return;}
                        listener=next;phase=WAITING;
                    }
                    while(phase()==WAITING)accept(next.accept());
                } else accept(connector.connect());
            } catch(IOException|RuntimeException failure) {
                synchronized(this){if(phase<=WAITING)stop(FAILED);}
            }
        });
    }
    private synchronized void accept(GameTransport.Connection conn) {
        if((host?phase!=WAITING:phase!=CONNECTING)||links.size()>=9){
            GameTransport.close(conn);return;
        }
        Peer peer=new Peer(conn);
        links.add(peer);
        peer.send(HELLO,FORMAT,host?1:0);
        peer.writer=launch("write",peer::write);
        launch("read",peer::read);
    }
    private void watch(){
        while(phase()!=CLOSED){
            try {Thread.sleep(500);}catch(InterruptedException done){return;}
            synchronized(this){
                long n=now();
                if(phase==CONNECTING&&n-started>(host?12000:connector.timeoutMillis()+5000))stop(TIMEOUT);
                if(phase==LOADING&&n-loadingSince>45000)stop(TIMEOUT);
                for(Peer p:new ArrayList<>(links)){
                    if(n-p.lastRead>(p.welcomed?12000:7000))lost(p,TIMEOUT);
                    else if(!host&&phase==LIVE&&!completed&&n-p.lastFrame>15500)stop(TIMEOUT);
                }
            }
        }
    }

    private final class Peer {
        final GameTransport.Connection connection;
        final AtomicBoolean closed=new AtomicBoolean();
        final ArrayBlockingQueue<int[]> outgoing=new ArrayBlockingQueue<>(MAX_QUEUE);
        int seat=-1,checksum,orderCount;
        volatile long lastRead=now(),lastFrame=now();
        long window=now();
        Thread writer;
        boolean welcomed;
        Peer(GameTransport.Connection c){connection=c;}
        void send(int op,int... payload){
            int[] row=new int[payload.length+1];row[0]=op;
            System.arraycopy(payload,0,row,1,payload.length);
            if(!closed.get()&&!outgoing.offer(row))lost(this,TIMEOUT);
        }
        void disconnect(){
            if(!closed.compareAndSet(false,true))return;
            if(writer!=null)writer.interrupt();
            // Never hold up a render frame while the Bluetooth service closes.
            launch("close",()->GameTransport.close(connection));
        }
        void write(){
            try {
                DataOutputStream stream=new DataOutputStream(new BufferedOutputStream(connection.output()));
                while(!closed.get()){
                    int[] row=outgoing.poll(1300,TimeUnit.MILLISECONDS);
                    if(row==null)row=new int[]{ALIVE};
                    stream.writeByte(row[0]);stream.writeShort(row.length-1);
                    for(int j=1;j<row.length;j++)stream.writeInt(row[j]);
                    stream.flush();
                    if(row[0]==END)break;
                }
            } catch(IOException|InterruptedException|RuntimeException ignored) {
            } finally {lost(this,LOST);}
        }
        void read(){
            try {
                DataInputStream in=new DataInputStream(new BufferedInputStream(connection.input()));
                while(!closed.get()){
                    int op=in.readUnsignedByte(),n=in.readUnsignedShort();
                    if(n>4+MAX_ORDERS*5)break;
                    int[] data=n==0?EMPTY:new int[n];
                    for(int i=0;i<n;i++)data[i]=in.readInt();
                    lastRead=now();
                    if(!receive(this,op,data))return;
                }
            } catch(IOException|RuntimeException ignored) {
            } finally {lost(this,LOST);}
        }
    }

    private synchronized void lost(Peer peer,int reason){
        if(!links.remove(peer))return;
        peer.disconnect();
        if(phase==CLOSED)return;
        if(!host){
            if(!completed)stop(reason);
            return;
        }
        if(peer.seat<1)return;
        int bit=1<<peer.seat;
        seats[peer.seat]=null;connected&=~bit;prepared&=~bit;
        if(phase==WAITING)announce();
        else if(phase==LOADING||phase==LIVE){
            forcedPilots|=bit;departed|=bit;
            // A dropped player remains human in the common initial world.
            // All peers change that seat to AI on the same subsequent tick.
            if(phase==LOADING)maybeBegin();
        }
    }
    private void broadcast(int type,int... data){
        for(int i=1;i<6;i++)if(seats[i]!=null)seats[i].send(type,data);
    }
    private void announce(){broadcast(SEATS,connected,prepared);}
    private boolean reject(Peer p,int code){
        p.send(END,code);
        // Let the one pending rejection reach the peer before closing.
        return true;
    }
    private synchronized boolean receive(Peer p,int type,int[] a){
        if(phase==CLOSED||!links.contains(p))return false;
        if(type==END&&a.length==1){
            if(!host)stop(a[0]>=1&&a[0]<=6?a[0]:LOST);
            return false;
        }
        if(!p.welcomed){
            if(type!=HELLO||a.length!=2||a[0]!=FORMAT||a[1]!=(host?0:1)){
                if(!host)stop(VERSION);
                return host&&reject(p,VERSION);
            }
            p.welcomed=true;
            if(host){
                int slot=1;
                while(slot<setup.teams&&seats[slot]!=null)slot++;
                if(phase!=WAITING||slot>=setup.teams||slot>factory.clientLimit())return reject(p,FULL);
                p.seat=slot;seats[slot]=p;connected|=1<<slot;
                p.send(CONFIG,setup.map,setup.teams,setup.level,setup.seed,setup.rules,slot);
                announce();
            }else{p.seat=0;seats[0]=p;}
            return true;
        }
        if(type==ALIVE)return a.length==0;
        if(p.seat<0)return false;
        if(host){
            int bit=1<<p.seat;
            if(type==READY&&phase==WAITING&&a.length==1){
                prepared=a[0]!=0?prepared|bit:prepared&~bit;
                announce();return true;
            }
            if(type==LOADED&&phase==LOADING&&a.length==1&&(loaded&bit)==0){
                p.checksum=a[0];loaded|=bit;maybeBegin();return true;
            }
            if(type==INPUT&&phase==LIVE&&a.length==4&&valid(a[0],a[1],a[2],a[3],setup.teams)){
                long n=now();
                if(n-p.window>1000){p.window=n;p.orderCount=0;}
                if(++p.orderCount>300)return false;
                enqueue(p.seat,a[0],a[1],a[2],a[3]);return true;
            }
            return false;
        }
        switch(type){
            case CONFIG:
                if(phase!=CONNECTING||a.length!=6||a[5]<1||a[5]>=a[1])return false;
                setup=new Setup(a[0],a[1],a[2],a[3],a[4]);local=a[5];phase=WAITING;
                return true;
            case SEATS:
                if(phase!=WAITING||a.length!=2||!validMask(a[0])||(a[1]&~a[0])!=0)return false;
                connected=a[0];prepared=a[1];return true;
            case LAUNCH:
                if(phase!=WAITING||a.length!=1||!validMask(a[0])||a[0]!=connected||prepared!=connected)return false;
                phase=LOADING;initialMask=connected;loadingSince=now();return true;
            case BEGIN:
                if(phase!=LOADING||a.length!=1||loaded==0)return false;
                if(a[0]!=initialDigest){stop(DESYNC);return false;}
                p.lastFrame=now();phase=LIVE;return true;
            case FRAME:
                if(phase!=LIVE||a.length<4||(a.length-4)%5!=0||a[1]<1||a[1]>16||
                    (a[3]&~initialMask)!=0||(a[3]&1)!=0)return false;
                for(int k=4;k<a.length;k+=5){
                    int id=a[k];
                    if(id<0||id>=setup.teams||(initialMask&(1<<id))==0||
                            !valid(a[k+1],a[k+2],a[k+3],a[k+4],setup.teams))return false;
                }
                p.lastFrame=now();
                if(!incoming.offer(a)){stop(TIMEOUT);return false;}
                return true;
            case COMPLETE:
                if(phase!=LIVE||a.length!=0)return false;
                completed=true;return true;
            default:return false;
        }
    }

    private boolean validMask(int mask){
        return mask>=1&&mask<(1<<setup.teams)&&(mask&1)!=0&&(mask&(1<<local))!=0;
    }
    public synchronized void ready(boolean want){
        if(!host&&phase==WAITING&&seats[0]!=null)seats[0].send(READY,want?1:0);
    }
    public synchronized boolean launchGame(){
        if(!host||phase!=WAITING||connected==1||prepared!=connected)return false;
        phase=LOADING;loadingSince=now();initialMask=connected;
        broadcast(LAUNCH,connected);
        stopListening();
        return true;
    }
    public synchronized void loaded(int checksum){
        if(phase!=LOADING||(loaded&(1<<local))!=0)return;
        initialDigest=checksum;loaded|=1<<local;
        if(host)maybeBegin();else seats[0].send(LOADED,checksum);
    }
    private void maybeBegin(){
        if((loaded&connected)!=connected)return;
        for(int i=1;i<6;i++)if(seats[i]!=null&&seats[i].checksum!=initialDigest){
            stop(DESYNC);return;
        }
        phase=LIVE;broadcast(BEGIN,initialDigest);
    }
    // Only the game's normal player commands may cross the wire.
    // Demo controls, replenishment, arbitrary seat ids and probes stay local.
    static boolean valid(int kind,int a,int b,int c,int teams){
        // The native core clamps to the chart in play. This only bounds the wire.
        boolean position=a>=0&&a<4000&&b>=0&&b<2400;
        boolean wing=c>=0&&c<3;
        switch(kind){
            case 1:return position&&wing;                           // move
            case 2:return a>=1&&a<=3&&b>=2&&b<=8&&c==0;            // split
            case 3:return (a==0||a==1)&&b==0&&c==0;                // arena tool
            case 4:return (a==0||a==1||a==3)&&b==0&&c==0;           // active
            case 5:case 13:return position&&c==0;                   // target / black hole
            case 7:return (a==0||a==1)&&b==0&&c==0;                // auto
            case 8:return a>=0&&a<teams&&b==0&&wing;               // follow opponent
            case 9:return a==0&&b==0&&c==0;                         // cancel
            case 11:return a>=0&&a<=2&&b==0&&wing;                 // regroup / supply
            case 14:return a==0&&b==0&&c==0;                        // break-ice struggle
            case 15:return a>=1&&a<=5&&b==0&&c==0;                  // choose gene
            case 16:return position&&c>=0&&c<12;                    // waypoint / draw-guard
            case 17:return a>=0&&a<=3&&b==0&&c==0;                  // quick formation
            case 18:return c>=0&&c<32&&((c==15)||(position&&(c&15)<10)); // 10-finger simultaneous split
            default:return false;
        }
    }
    private boolean enqueue(int seat,int kind,int a,int b,int c){
        // Collapse consecutive drags for this wing or same live finger, never a split or cast.
        if(kind==1||(kind==18&&(c&16)!=0))for(int k=words-5;k>=0;k-=5){
            if(orders[k]!=seat)continue;
            if(orders[k+1]!=kind)break;
            if(orders[k+4]!=c)continue;
            orders[k+2]=a;orders[k+3]=b;return true;
        }
        if(received[seat]>=16||words>=orders.length-5*6)return false;
        orders[words++]=seat;orders[words++]=kind;orders[words++]=a;orders[words++]=b;orders[words++]=c;
        received[seat]++;return true;
    }
    public synchronized boolean issue(int kind,int a,int b,int c){
        if(phase!=LIVE||completed||!valid(kind,a,b,c,setup.teams))return false;
        if(host)return enqueue(0,kind,a,b,c);
        Peer remote=seats[0];
        if(remote==null)return false;
        remote.send(INPUT,kind,a,b,c);return phase==LIVE;
    }
    public synchronized void complete(){
        if(host&&phase==LIVE&&!completed){completed=true;broadcast(COMPLETE);}
    }
    public synchronized void advance(int ticks,Machine machine){
        if(phase!=LIVE||ticks<=0)return;
        if(host){
            if(completed)return;
            accumulator+=Math.min(ticks,16);
            if(accumulator<4)return;
            int n=Math.min(accumulator,16);accumulator-=n;
            int lost=forcedPilots;forcedPilots=0;
            for(int i=1;i<setup.teams;i++)if((lost&(1<<i))!=0){
                orders[words++]=i;orders[words++]=7;orders[words++]=1;orders[words++]=0;orders[words++]=0;
            }
            int[] inputs=words==0?EMPTY:Arrays.copyOf(orders,words);
            words=0;Arrays.fill(received,0);
            int step=++sequence;
            boolean check=step%CHECK_PERIOD==0;
            int value=machine.step(n,inputs,check);
            int[] packet=new int[inputs.length+4];
            packet[0]=step;packet[1]=n;packet[2]=check?value:0;packet[3]=lost;
            System.arraycopy(inputs,0,packet,4,inputs.length);
            broadcast(FRAME,packet);
        }else{
            // Never predict missing orders. Let a slow screen catch up without
            // asking faster devices to wait for a Bluetooth round-trip.
            for(int i=0;i<8;i++){
                int[] packet=incoming.poll();
                if(packet==null)return;
                if(packet[0]!=++sequence){stop(DESYNC);return;}
                boolean check=sequence%CHECK_PERIOD==0;
                int[] cmds=packet.length==4?EMPTY:Arrays.copyOfRange(packet,4,packet.length);
                int value=machine.step(packet[1],cmds,check);
                if(check&&value!=packet[2]){stop(DESYNC);return;}
                departed|=packet[3];connected&=~packet[3];
                if(incoming.size()<=1&&!completed)break;
            }
        }
    }
    private void stopListening(){
        GameTransport.Listener owned=listener;
        listener=null;
        if(owned!=null)launch("unlisten",()->GameTransport.close(owned));
    }
    private synchronized void stop(int reason){
        if(phase==CLOSED)return;
        phase=CLOSED;error=reason;
        stopListening();
        if(connector!=null)launch("cancel",()->GameTransport.close(connector));
        for(Peer p:links)p.disconnect();
        links.clear();Arrays.fill(seats,null);incoming.clear();
    }
    @Override public void close(){stop(0);}
}
