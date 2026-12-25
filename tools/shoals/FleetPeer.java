// SPDX-License-Identifier: GPL-3.0-or-later
// Desktop test driver. Each seat uses a separate native process and arena.
// The Bluetooth adapter here is the test double from check_bluetooth_transport.py.
import android.bluetooth.BluetoothAdapter;
import com.xenris.liquidwarsos.net.*;
import java.io.*;
import java.net.ServerSocket;
import java.util.*;
import java.util.function.BooleanSupplier;

public final class FleetPeer {
    static void check(boolean value,String label) {
        if (!value) throw new IllegalStateException(label);
    }
    static void waitFor(BooleanSupplier ready,long timeout,String label) throws Exception {
        long end=System.nanoTime()+timeout*1000000L;
        while(!ready.getAsBoolean()){
            check(System.nanoTime()<end,"Timed out "+label);
            Thread.sleep(5);
        }
    }
    static class World implements FleetSession.Machine, AutoCloseable {
        final Process game;
        final PrintWriter commands;
        final BufferedReader states;
        final int init,seat;
        int digest,groupsA,groupsB,millis,frame,autoB,seen;
        final boolean verbose;
        World(FleetSession room,boolean verbose) throws Exception {
            this.verbose=verbose;
            int[] s=room.settings();
            seat=s[5];
            game=new ProcessBuilder("build/fjord/shoals", ""+s[0],""+s[1],""+s[3],""+s[4],""+s[2],"0","peer",""+s[6],""+seat)
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
            commands=new PrintWriter(game.getOutputStream(),true);
            states=game.inputReader();
            init=Integer.parseInt(Objects.requireNonNull(states.readLine(),"native startup"));
            if(verbose)System.out.println("LOAD "+Arrays.toString(s)+" initial="+init);
            room.loaded(init);
        }
        @Override public int step(int ticks,int[] orders,boolean checkpoint){
            StringBuilder row=new StringBuilder().append(ticks).append(' ').append(orders.length);
            for(int n:orders)row.append(' ').append(n);
            commands.println(row);
            for(int k=0;k<orders.length;k+=5)seen|=1<<orders[k];
            try {
                String[] f=Objects.requireNonNull(states.readLine(),"native frame").split(" ");
                digest=Integer.parseInt(f[0]);groupsA=Integer.parseInt(f[1]);groupsB=Integer.parseInt(f[2]);
                millis=Integer.parseInt(f[3]);autoB=Integer.parseInt(f[5]);
                check(Integer.parseInt(f[4])>=0,"native rejected packet");frame++;
                if(verbose&&(checkpoint||orders.length>0||frame==1))
                    System.out.printf("frame=%d clock=%d hash=%d teams=%d/%d autoB=%d orders=%s%n",
                        frame,millis,digest,groupsA,groupsB,autoB,Arrays.toString(orders));
                return digest;
            }catch(IOException e){throw new UncheckedIOException(e);}
        }
        public void close(){
            commands.close();game.destroy();
        }
    }
    // The same rooms over in-process pipes, for a workstation that filters
    // local listeners. It skips the socket adapters and nothing else.
    static Harbour memory;
    static final class Pipe {
        private final ArrayDeque<byte[]> queue=new ArrayDeque<>();
        private byte[] head;private int at;private boolean shut;
        synchronized void close(){shut=true;notifyAll();}
        final InputStream in=new InputStream(){
            @Override public int read()throws IOException{
                byte[] one=new byte[1];return read(one,0,1)<0?-1:one[0]&255;
            }
            @Override public int read(byte[] b,int off,int len)throws IOException{
                synchronized(Pipe.this){
                    while(head==null){
                        head=queue.poll();at=0;
                        if(head!=null)break;
                        if(shut)return -1;
                        try{Pipe.this.wait();}catch(InterruptedException e){throw new InterruptedIOException();}
                    }
                    int n=Math.min(len,head.length-at);
                    System.arraycopy(head,at,b,off,n);at+=n;
                    if(at==head.length)head=null;
                    return n;
                }
            }
        };
        final OutputStream out=new OutputStream(){
            @Override public void write(int b)throws IOException{write(new byte[]{(byte)b},0,1);}
            @Override public void write(byte[] b,int off,int len)throws IOException{
                if(len==0)return;
                synchronized(Pipe.this){
                    if(shut)throw new IOException("closed");
                    queue.add(Arrays.copyOfRange(b,off,off+len));Pipe.this.notifyAll();
                }
            }
        };
    }
    static final class Harbour {
        private final java.util.concurrent.BlockingQueue<GameTransport.Connection> calls=new java.util.concurrent.LinkedBlockingQueue<>();
        private volatile boolean open;
        static GameTransport.Connection end(Pipe in,Pipe out){
            return new GameTransport.Connection(){
                public InputStream input(){return in.in;}
                public OutputStream output(){return out.out;}
                public void close(){in.close();out.close();}
            };
        }
        GameTransport.ListenerFactory listen(){
            return ()->{
                open=true;
                return new GameTransport.Listener(){
                    public GameTransport.Connection accept()throws IOException{
                        try{
                            while(open){
                                GameTransport.Connection c=calls.poll(50,java.util.concurrent.TimeUnit.MILLISECONDS);
                                if(c!=null)return c;
                            }
                        }catch(InterruptedException e){throw new InterruptedIOException();}
                        throw new IOException("closed");
                    }
                    public void close(){open=false;}
                };
            };
        }
        GameTransport.Connector dial(){
            return new GameTransport.Connector(){
                public GameTransport.Connection connect()throws IOException{
                    if(!open)throw new IOException("nobody is listening");
                    Pipe up=new Pipe(),down=new Pipe();
                    calls.add(end(up,down));return end(down,up);
                }
                public void close(){}
            };
        }
    }
    // Phones on 2.19.0 and 2.19.1 knock, and a new phone knocks on their rooms.
    static final int[] OLD_FORMATS={0x4c573301,0x4c573302};
    static void greet(GameTransport.Connection c,int format,int hosting)throws IOException{
        DataOutputStream out=new DataOutputStream(c.output());
        out.writeByte(1);out.writeShort(2);out.writeInt(format);out.writeInt(hosting);out.flush();
    }
    static void versions()throws Exception{
        for(int old:OLD_FORMATS)versions(old);
        System.out.println("PASS 2.19.0, 2.19.1 and 2.20.0 refuse each other with the version notice, both directions");
    }
    static void versions(int OLD_FORMAT)throws Exception{
        memory=new Harbour();
        FleetSession room=host(0,50,2,TACTICS,null);
        waitFor(()->at(room,FleetSession.WAITING),5000,"host");
        GameTransport.Connection old=memory.dial().connect();
        greet(old,OLD_FORMAT,0);
        DataInputStream in=new DataInputStream(old.input());
        int code=-1;
        for(int i=0;i<8&&code<0;i++){
            int op=in.readUnsignedByte(),n=in.readUnsignedShort();
            int[] data=new int[n];for(int j=0;j<n;j++)data[j]=in.readInt();
            if(op!=1&&n==1)code=data[0];
            check(op==1||n<5,"An old phone was seated");
        }
        check(code==FleetSession.VERSION&&room.players()==1,"old guest gets the version notice, got "+code);
        room.close();
        Harbour port=new Harbour();
        GameTransport.Listener desk=port.listen().open();
        FleetSession guest=FleetSession.join(port.dial(),false);
        greet(desk.accept(),OLD_FORMAT,1);
        waitFor(()->guest.phase()==FleetSession.CLOSED,5000,"new guest leaves");
        check(guest.error()==FleetSession.VERSION,"new guest names the version, got "+guest.error());
    }
    // Kings, genes, fog, storm, alliances and strongholds all at once.
    static final int TACTICS=(8|16|32|64|128|512)*1000;
    static FleetSession host(int port,int map,int sides,int rules,BluetoothAdapter b){
        return FleetSession.host(new FleetSession.Setup(map,sides,1,781344,rules),
                memory!=null?memory.listen():b==null?TcpTransport.listen(port):BluetoothTransport.listen(b,true),b!=null);
    }
    static FleetSession guest(int port,BluetoothAdapter b){
        if(memory!=null)return FleetSession.join(memory.dial(),false);
        return FleetSession.join(b==null?new TcpTransport.Connector("127.0.0.1",port):
                    new BluetoothTransport.Connector(b,"12:34:56:78:90:AB",true),b!=null);
    }
    static boolean at(FleetSession s,int phase){
        check(s.phase()!=FleetSession.CLOSED,"disconnect code="+s.error()+" frame="+s.frame());
        return s.phase()==phase;
    }
    static void play(boolean host,int port,int count,int map,int teams)throws Exception{
        try(FleetSession room=host?host(port,map,teams,0,null):guest(port,null)){
            waitFor(()->at(room,FleetSession.WAITING),8000,"room");
            if(!host)room.ready(true);
            System.out.println("WAITING seat="+room.player());
            if(host){
                waitFor(()->at(room,FleetSession.WAITING)&&room.players()>1&&room.ready()==room.players(),35000,"ready");
                check(room.launchGame(),"launch");
            }
            waitFor(()->at(room,FleetSession.LOADING),30000,"load");
            try(World w=new World(room,true)){
                waitFor(()->at(room,FleetSession.LIVE),15000,"begin");
                System.out.println("LIVE seat="+room.player());
                long initial=System.nanoTime();
                boolean split=false,move=false;
                while(w.frame<count){
                    at(room,FleetSession.LIVE);
                    if(!split&&w.frame>=9){check(room.issue(2,2,5,0),"split");split=true;}
                    if(!move&&w.frame>=18){check(room.issue(1,660,385,1),"move");move=true;}
                    room.advance(5,w);
                    check(System.nanoTime()-initial<35000000000L,"stalled");
                    if(host) {
                        long delay=(initial+w.frame*35000000L-System.nanoTime())/1000000L;
                        if(delay>0)Thread.sleep(delay);
                    } else Thread.sleep(8);
                }
                // End before time runs out to exercise abrupt departure.
                System.out.println("DONE frames="+w.frame+" mask="+room.players()+" inputs="+w.seen+" groups="+w.groupsA+"/"+w.groupsB);
                check(w.seen==3&&w.groupsA==2&&w.groupsB==2&&room.players()==3,"two players");
                Thread.sleep(220);
            }
        }
    }
    static void mesh(boolean bt,int map,int rules)throws Exception{
        int port=0;
        if(memory==null)try(ServerSocket server=new ServerSocket(0)){port=server.getLocalPort();}
        BluetoothAdapter radio=bt?new BluetoothAdapter("12:34:56:78:90:AB"):null;
        FleetSession[] r=new FleetSession[6];
        World[] w=new World[6];
        try {
            r[0]=host(port,map,6,rules,radio);
            waitFor(()->at(r[0],FleetSession.WAITING),5000,"host");
            for(int i=1;i<6;i++){
                BluetoothAdapter b=bt?new BluetoothAdapter("12:34:56:78:90:0"+i):null;
                FleetSession g=r[i]=guest(port,b);
                waitFor(()->at(g,FleetSession.WAITING)&&g.players()>1,5000,"join");
                check(g.player()==i&&g.setup().map==map&&g.setup().rules==rules,"seat, map and rules");
                if(bt)check(radio.lastUuid.equals(b.lastUuid)&&!radio.lastUuid.equals(BluetoothTransport.SERVICE_UUID),"distinct service");
                if(i==1)check(!r[0].launchGame(),"unready");
                g.ready(true);
            }
            waitFor(()->r[0].ready()==63,5000,"six ready");
            try(FleetSession extra=guest(port,bt?new BluetoothAdapter("12:34:56:78:90:08"):null)){
                waitFor(()->extra.phase()==FleetSession.CLOSED,5000,"full");
                check(extra.error()==FleetSession.FULL,"reject seventh");
            }
            check(r[0].launchGame(),"launch");
            for(int i=0;i<6;i++){
                FleetSession g=r[i];
                waitFor(()->at(g,FleetSession.LOADING),5000,"setup");
                w[i]=new World(g,false);
                check(w[i].init==w[0].init,"initial state");
            }
            for(FleetSession s:r){
                waitFor(()->at(s,FleetSession.LIVE),5000,"begin");
                check(!s.issue(12,660,385,0)&&!s.issue(10,0,0,0)&&!s.issue(1,-1,0,0),"local commands only");
                check(s.issue(2,2,5,0)&&s.issue(1,480+s.player()*24,357,1),"input");
                if(rules!=0)check(s.issue(15,1+s.player()%5,0,0),"gene");
            }
            int samples=0;
            for(int frame=1;frame<=160;frame++){
                if(frame==81){
                    r[1].close();
                    waitFor(()->r[0].players()==61,4500,"disconnect");
                }
                if(frame==98)check(r[4].issue(1,635,394,0),"still in battle");
                r[0].advance(4+frame%4,w[0]);
                for(int i=1;i<6;i++){
                    if(frame>80&&i==1)continue;
                    FleetSession peer=r[i];World remote=w[i];
                    waitFor(()->{
                        peer.advance(1,remote);
                        return at(peer,FleetSession.LIVE)&&peer.frame()==r[0].frame();
                    },3500,"catch-up");
                    check(remote.digest==w[0].digest,"different worlds frame "+frame);
                    samples++;
                }
                if(frame==80)for(World world:w)
                    check(world.groupsA==2&&world.groupsB==2&&world.seen==63,"playable seats");
                if(frame==82)for(int i=0;i<6;i++)if(i!=1)
                    check(r[i].players()==61&&r[i].takeDeparted()==2&&w[i].autoB==1,"AI takeover");
            }
            r[0].complete();r[0].close();
            waitFor(()->r[2].phase()==FleetSession.CLOSED||r[2].players()==61,2000,"end");
            System.out.printf("PASS %s map=%d rules=%d sessions=6 frames=160 comparisons=%d readiness, full room, all orders, AI takeover%n",
                      bt?"RFCOMM (Android doubles)":memory!=null?"PIPE (no sockets)":"TCP",map,rules,samples);
        }finally{
            for(FleetSession s:r)if(s!=null)s.close();
            for(World world:w)if(world!=null)world.close();
        }
    }
    public static void main(String[] args)throws Exception{
        if(args.length==0){mesh(false,50,0);mesh(true,1,0);mesh(false,2,TACTICS);return;}
        if(args[0].equals("versions")){versions();return;}
        if(args[0].equals("memory")){
            // memory <map> <rules>, one room per process
            memory=new Harbour();
            mesh(false,Integer.parseInt(args[1]),args[2].equals("tactics")?TACTICS:Integer.parseInt(args[2]));
            return;
        }
        check(args[0].equals("host")||args[0].equals("join"),"host or join");
        play(args[0].equals("host"),Integer.parseInt(args[1]),Integer.parseInt(args[2]),
            args.length>3?Integer.parseInt(args[3]):1,args.length>4?Integer.parseInt(args[4]):6);
    }
}
