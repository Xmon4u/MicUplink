package studio.cleartake.mic;
import android.app.*;
import android.content.*;
import android.media.*;
import android.os.*;
import android.view.*;
import android.widget.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import java.net.*;
import java.io.*;
import java.util.*;
import java.security.SecureRandom;
import javax.crypto.*;
import javax.crypto.spec.*;
public class Main extends Activity {
 static volatile boolean on=false;
 static volatile String status="Ready";
 static volatile int peak=0;
 static volatile long started, lastPacket;
 boolean stalled(){return on&&status.startsWith("Live")&&SystemClock.elapsedRealtime()-lastPacket>1500;}
 static String code;
 static SecureRandom rand=new SecureRandom();
 final int paper=0xfff6f5f1,ink=0xff191a1c,muted=0xff656564,accent=0xffff572f;
 TextView state;Button toggle;Scope scope;LinearLayout stack;
 int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
 GradientDrawable shape(int c,int radius){GradientDrawable b=new GradientDrawable();b.setColor(c);b.setCornerRadius(dp(radius));return b;}
 TextView text(String title,int size,int c,boolean bold){
  TextView t=new TextView(this);t.setText(title);t.setTextSize(size);t.setTextColor(c);
  t.setTypeface(Typeface.create(bold?"sans-serif-medium":"sans-serif",0));t.setGravity(Gravity.CENTER);return t;
 }
 Button button(String s,int bg,int fg){
  Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setTextSize(17);b.setTextColor(fg);
  b.setBackground(shape(bg,30));b.setStateListAnimator(null);b.setMinimumWidth(0);b.setMinWidth(0);return b;
 }
 static String addresses(){
  StringBuilder s=new StringBuilder();
  try{for(NetworkInterface n:Collections.list(NetworkInterface.getNetworkInterfaces()))for(InetAddress a:Collections.list(n.getInetAddresses()))
  if(a instanceof Inet4Address && a.isSiteLocalAddress() && !n.getName().startsWith("rmnet"))
   s.append(n.getName()+"     "+a.getHostAddress()+"\n");}catch(Exception ignored){}
  return s.length()==0?"Connect Wi-Fi or tethering":s.toString().trim();
 }
 protected void onActivityResult(int r,int result,Intent data){
  super.onActivityResult(r,result,data);
  if(r==77&&result==RESULT_OK&&!on)toggle.performClick();
 }
 void pair(){
  new AlertDialog.Builder(this).setTitle("Pair with Windows").setItems(new String[]{"Scan PC QR code","Manual · IP and key"},(d,i)->{
   if(i==0)startActivityForResult(new Intent(this,Scan.class),77);else manual();
  }).show();
 }
 void manual(){
  AlertDialog d=new AlertDialog.Builder(this).setTitle("Pair with Windows").setMessage(addresses()+"\n\nPairing key\n"+code.replaceAll("(.{4})(?!$)","$1 ")+"\n\nEnter these details in MicUplink on your PC. Keep your key private.").setPositiveButton("Done",null).create();
  d.getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);d.show();
 }
 class Scope extends View{
  Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);float[] hist=new float[49];
  Scope(){super(Main.this);setContentDescription("Live microphone level");}
  void tick(){System.arraycopy(hist,1,hist,0,48);hist[48]=on&&!stalled()?peak:0;invalidate();}
  protected void onDraw(Canvas c){
   float w=getWidth(),h=getHeight(),m=w*.084f,step=(w-2*m)/48f;
   c.drawRoundRect(0,0,w,h,dp(25),dp(25),pColor(ink));
   p.setTypeface(Typeface.create("sans-serif-medium",0));p.setTextSize(dp(12));p.setTextAlign(Paint.Align.LEFT);
   boolean active=on&&status.startsWith("Live")&&!stalled();
   c.drawCircle(m,h*.16f,dp(4),pColor(active?0xff79e2b4:on?accent:0xff909195));
   long sec=Math.max(0,(SystemClock.elapsedRealtime()-started)/1000);
   String stamp=String.format(Locale.US,"%02d:%02d",sec/60,sec%60);
   c.drawText(active?"LIVE   "+stamp:on?"WAITING":"STANDBY",m+dp(12),h*.16f+dp(4),pColor(0xfff6f5f1));
   p.setTextAlign(Paint.Align.RIGHT);c.drawText(peak>0&&active?(peak-60)+" dBFS":"— dBFS",w-m,h*.16f+dp(4),pColor(0xffc9c9cd));
   for(int i=0;i<49;i++){
    float x=m+i*step,half=step*.28f,a=h*.52f,b=Math.max(half,h*.27f*hist[i]/60f);
    c.drawRoundRect(x-half,a-b,x+half,a+b,half,half,pColor(hist[i]>57?0xffffb36b:hist[i]>0?accent:0xff616267));
   }
   p.setTextAlign(Paint.Align.CENTER);c.drawText("48 kHz    /    16 bit    /    Mono",w/2,h*.9f,pColor(0xffc2c3c8));
  }
  Paint pColor(int col){p.setColor(col);return p;}
 }
 void add(View v,int h,int top){LinearLayout.LayoutParams l=new LinearLayout.LayoutParams(-1,dp(h));l.topMargin=dp(top);stack.addView(v,l);}
 Runnable refresh=new Runnable(){public void run(){
  boolean live=on&&status.startsWith("Live");
  String next=stalled()?"Link interrupted":live?"Streaming to PC":on?(status.startsWith("Retry")?"Reconnecting…":"Waiting for PC"):status.equals("Ready")?"Ready to connect":status;
  if(!next.contentEquals(state.getText()))state.setText(next);
  String t=on?"Stop microphone":"Start microphone";
  if(!t.contentEquals(toggle.getText())){toggle.setText(t);toggle.setBackground(shape(on?ink:accent,30));toggle.setTextColor(on?Color.WHITE:ink);}
  scope.tick();state.postDelayed(this,85);
 }};
 protected void onResume(){super.onResume();refresh.run();}
 protected void onPause(){state.removeCallbacks(refresh);super.onPause();}
 protected void onCreate(Bundle b){
  super.onCreate(b);
  SharedPreferences prefs=getSharedPreferences("private",0);code=prefs.getString("key",null);
  if(code==null){StringBuilder s=new StringBuilder();for(int i=0;i<16;i++)s.append("ABCDEFGHJKLMNPQRSTUVWXYZ23456789".charAt(rand.nextInt(32)));code=s.toString();prefs.edit().putString("key",code).apply();}
  ScrollView sc=new ScrollView(this);sc.setBackgroundColor(paper);sc.setFillViewport(true);
  sc.setOnApplyWindowInsetsListener((v,ins)->{v.setPadding(0,ins.getSystemWindowInsetTop(),0,ins.getSystemWindowInsetBottom());return ins;});
  getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
  stack=new LinearLayout(this);stack.setOrientation(1);stack.setPadding(dp(22),dp(18),dp(22),dp(16));sc.addView(stack);setContentView(sc);
  LinearLayout head=new LinearLayout(this);head.setGravity(Gravity.CENTER_VERTICAL);add(head,52,0);
  ImageView logo=new ImageView(this);logo.setImageResource(R.drawable.mark);head.addView(logo,dp(44),dp(44));
  TextView name=text("MicUplink",24,ink,true);name.setLetterSpacing(-.045f);head.addView(name);
  head.addView(new View(this),new LinearLayout.LayoutParams(0,1,1));
  Button config=button("Pair",0xffe7e6e1,ink);config.setTextSize(14);config.setOnClickListener(v->pair());head.addView(config,dp(74),dp(42));
  stack.addView(new View(this),new LinearLayout.LayoutParams(-1,dp(8),1));
  state=text("",27,ink,true);state.setLetterSpacing(-.035f);add(state,56,6);
  scope=new Scope();add(scope,218,20);
  toggle=button("",accent,ink);add(toggle,60,18);
  toggle.setOnClickListener(v->{if(on)stopService(new Intent(this,Mic.class));else if(checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)!=0)requestPermissions(new String[]{android.Manifest.permission.RECORD_AUDIO},9);else startMic();});
  stack.addView(new View(this),new LinearLayout.LayoutParams(-1,dp(16),1));
  TextView credit=text("by XMON4U",13,muted,true);credit.setOnClickListener(v->new AlertDialog.Builder(this).setTitle("MicUplink  1.0.1").setMessage("Developed by XMON4U\n\nLive timer shows streaming time. Start recording on Windows.\n\nLocal audio streaming · 48 kHz PCM\nWi-Fi, USB tethering or Bluetooth PAN").setPositiveButton("Done",null).show());add(credit,48,6);
 }
 void startMic(){startForegroundService(new Intent(this,Mic.class));}
 public void onRequestPermissionsResult(int r,String[] p,int[] g){super.onRequestPermissionsResult(r,p,g);if(r==9&&g.length>0&&g[0]==0)startMic();else status="Microphone permission needed";}
 public static class Mic extends Service {
  volatile ServerSocket server;volatile Socket client;volatile boolean live;
  PowerManager.WakeLock wake;
  android.net.wifi.WifiManager.WifiLock wifi;
  volatile long frames, audible, sessions;
  final Handler watchdog=new Handler(Looper.getMainLooper());
  final Runnable check=new Runnable(){
   public void run(){
    if(!live)return;
    Socket c=client;
    if(c!=null&&status.startsWith("Live")&&SystemClock.elapsedRealtime()-lastPacket>5500){
     try{c.close();}catch(IOException ignored){}
    }
    watchdog.postDelayed(this,1000);
   }
  };
  protected void dump(FileDescriptor fd,PrintWriter out,String[] args){
   out.println("sessions="+sessions+" frames="+frames+" nonSilent="+audible+" ageMs="+(SystemClock.elapsedRealtime()-lastPacket)+" peak="+peak+" cpu="+(wake!=null&&wake.isHeld())+" wifi="+(wifi!=null&&wifi.isHeld()));
  }
  public IBinder onBind(Intent i){return null;}
  public int onStartCommand(Intent i,int f,int id){
   if(live)return START_NOT_STICKY;
   NotificationManager nm=getSystemService(NotificationManager.class);nm.createNotificationChannel(new NotificationChannel("mic","Mic",2));
   startForeground(1,new Notification.Builder(this,"mic").setSmallIcon(android.R.drawable.ic_btn_speak_now).setContentTitle("MicUplink microphone enabled").setContentText("Open to stop streaming").setContentIntent(PendingIntent.getActivity(this,0,new Intent(this,Main.class),PendingIntent.FLAG_IMMUTABLE)).build());
   wake=getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"MicUplink:stream");wake.acquire();
   try{
    android.net.wifi.WifiManager manager=getApplicationContext().getSystemService(android.net.wifi.WifiManager.class);
    if(manager!=null){
     wifi=manager.createWifiLock(android.net.wifi.WifiManager.WIFI_MODE_FULL_HIGH_PERF,"MicUplink:network");
     wifi.acquire();
    }
   }catch(RuntimeException ignored){wifi=null;}
   live=on=true;watchdog.postDelayed(check,1000);new Thread(this::serve).start();return START_NOT_STICKY;
  }
  void serve(){
   try(ServerSocket ss=new ServerSocket()){
    server=ss;ss.setReuseAddress(true);ss.bind(new InetSocketAddress(38462));ss.setSoTimeout(1000);
    while(live){
     status="Waiting for PC";peak=0;
     try(Socket c=ss.accept()){client=c;if(!live)break;c.setSendBufferSize(48000);c.setKeepAlive(true);c.setSoTimeout(3500);c.setTcpNoDelay(true);stream(c);}
     catch(SocketTimeoutException e){}catch(Exception e){if(live){status="Retry: "+e.getClass().getSimpleName();SystemClock.sleep(800);}}
    }
   }catch(Exception e){status="Cannot open port";stopSelf();}
  }
  void stream(Socket c)throws Exception{
   DataInputStream in=new DataInputStream(c.getInputStream());OutputStream out=c.getOutputStream();
   byte[] nonce=new byte[32];rand.nextBytes(nonce);out.write(nonce);byte[] proof=new byte[32];in.readFully(proof);
   Mac mac=Mac.getInstance("HmacSHA256");mac.init(new SecretKeySpec(code.getBytes("US-ASCII"),"HmacSHA256"));mac.update((byte)1);
   if(!java.security.MessageDigest.isEqual(proof,mac.doFinal(nonce)))return;
   mac.update((byte)2);SecretKeySpec key=new SecretKeySpec(mac.doFinal(nonce),"AES");
   int size=Math.max(19200,AudioRecord.getMinBufferSize(48000,16,2)*3);
   AudioRecord rec=new AudioRecord(MediaRecorder.AudioSource.MIC,48000,16,2,size);
   try{
    if(rec.getState()!=1)throw new IOException("Mic unavailable");rec.startRecording();sessions++;started=lastPacket=SystemClock.elapsedRealtime();status="Live";
    byte[] frame=new byte[1920];byte[] iv=new byte[12];long seq=0;Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
    while(live){
     int pos=0;while(pos<frame.length){int n=rec.read(frame,pos,frame.length-pos);if(n<=0)throw new IOException();pos+=n;}
     int p=0;for(int j=0;j<frame.length;j+=2)p=Math.max(p,Math.abs((frame[j+1]<<8)|(frame[j]&255)));
     peak=Math.max(0,(int)(60+20*Math.log10((p+1)/32768.0)));
     java.nio.ByteBuffer.wrap(iv).putLong(4,seq++);cipher.init(Cipher.ENCRYPT_MODE,key,new GCMParameterSpec(128,iv));out.write(cipher.doFinal(frame));frames++;if(p>0)audible++;lastPacket=SystemClock.elapsedRealtime();
    }
   }finally{rec.release();}
  }
  public void onDestroy(){live=on=false;status="Ready";peak=0;try{if(server!=null)server.close();}catch(Exception ignored){}try{if(client!=null)client.close();}catch(Exception ignored){}watchdog.removeCallbacks(check);if(wifi!=null&&wifi.isHeld())wifi.release();if(wake!=null&&wake.isHeld())wake.release();super.onDestroy();}
 }
}

