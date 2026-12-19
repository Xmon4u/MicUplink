package studio.cleartake.mic;
import android.app.*;
import android.os.Bundle;
import android.hardware.Camera;
import android.view.*;
import android.widget.*;
import android.util.Base64;
import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import com.google.zxing.qrcode.QRCodeReader;
import java.net.*;
import javax.crypto.*;
import javax.crypto.spec.*;

public class Scan extends Activity implements SurfaceHolder.Callback {
 Camera camera;
 SurfaceView preview;
 TextView hint;
 boolean resumed,busy;
 int w,h;
 protected void onCreate(Bundle b){
  super.onCreate(b);
  LinearLayout layout=new LinearLayout(this);
  layout.setOrientation(1);layout.setBackgroundColor(0xff191a1c);
  hint=new TextView(this);hint.setText("Scan the QR on your PC");hint.setGravity(17);
  hint.setTextSize(19);hint.setTextColor(-1);
  layout.addView(hint,new LinearLayout.LayoutParams(-1,0,1));
  preview=new SurfaceView(this);
  FrameLayout frame=new FrameLayout(this);
  layout.addView(frame,new LinearLayout.LayoutParams(-1,0,5));
  frame.addView(preview,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));
  frame.addOnLayoutChangeListener((v,l,t,r,bottom,ol,ot,or,ob)->fit());
  preview.getHolder().addCallback(this);
  Button back=new Button(this);back.setText("Cancel");back.setAllCaps(false);
  back.setBackgroundColor(0xff191a1c);back.setTextColor(0xffff805e);back.setOnClickListener(v->finish());
  layout.addView(back,new LinearLayout.LayoutParams(-1,0,1));setContentView(layout);
  if(checkSelfPermission(android.Manifest.permission.CAMERA)!=0)requestPermissions(new String[]{android.Manifest.permission.CAMERA},1);
 }
 public void onRequestPermissionsResult(int r,String[] p,int[] g){
  super.onRequestPermissionsResult(r,p,g);
  if(g.length==0||g[0]!=0){Toast.makeText(this,"Camera unavailable. Use Manual.",1).show();finish();}
  else open();
 }
 protected void onResume(){super.onResume();resumed=true;open();}
 protected void onPause(){resumed=false;release();super.onPause();}
 public void surfaceCreated(SurfaceHolder s){open();}
 public void surfaceChanged(SurfaceHolder s,int f,int x,int y){}
 public void surfaceDestroyed(SurfaceHolder s){release();}
 void release(){if(camera!=null){camera.setPreviewCallback(null);camera.release();camera=null;}}
 void fit(){
  View frame=(View)preview.getParent();
  if(w==0||frame.getWidth()==0||frame.getHeight()==0)return;
  float scale=Math.min(frame.getWidth()/(float)h,frame.getHeight()/(float)w);
  int x=Math.round(h*scale),y=Math.round(w*scale);
  if(preview.getLayoutParams().width!=x||preview.getLayoutParams().height!=y)
   preview.setLayoutParams(new FrameLayout.LayoutParams(x,y,Gravity.CENTER));
 }
 void open(){
  if(!resumed||busy||camera!=null||!preview.getHolder().getSurface().isValid()||checkSelfPermission(android.Manifest.permission.CAMERA)!=0)return;
  try{
   camera=Camera.open();camera.setDisplayOrientation(90);
   Camera.Parameters p=camera.getParameters();
   Camera.Size best=java.util.Collections.min(p.getSupportedPreviewSizes(),(a,b)->Integer.compare(Math.abs(a.width-1280),Math.abs(b.width-1280)));
   w=best.width;h=best.height;fit();p.setPreviewSize(w,h);
   if(p.getSupportedFocusModes().contains("continuous-picture"))p.setFocusMode("continuous-picture");
   camera.setParameters(p);camera.setPreviewDisplay(preview.getHolder());camera.startPreview();next();
  }catch(Exception e){release();hint.setText("Camera unavailable · Use Manual");}
 }
 void next(){if(camera!=null)camera.setOneShotPreviewCallback((data,c)->new Thread(()->{
  try{
   String value=new QRCodeReader().decode(new BinaryBitmap(new HybridBinarizer(new PlanarYUVLuminanceSource(data,w,h,0,0,w,h,false)))).getText();
   String[] a=value.split("\\|",-1);
   if(a.length!=4||!a[0].equals("MU1")||!a[1].matches("[0-9.]{7,15}")||!a[3].matches("[A-Za-z0-9_-]{43}"))throw new Exception();
   InetAddress host=InetAddress.getByName(a[1]);int port=Integer.parseInt(a[2]);
   if(!host.isSiteLocalAddress()||port<1024||port>65535)throw new Exception();
   runOnUiThread(()->{
    if(camera!=c||!resumed)return;
    busy=true;release();
    new AlertDialog.Builder(this).setTitle("Pair & start microphone?").setMessage("Share your pairing key with "+host.getHostAddress()+" only if this is your PC.")
     .setNegativeButton("Cancel",(d,i)->finish()).setOnCancelListener(d->finish())
     .setPositiveButton("Pair & start",(d,i)->send(host,port,a[3])).show();
   });
  }catch(Exception e){preview.postDelayed(()->{if(camera==c)next();},120);}
 }).start());}
 void send(InetAddress host,int port,String token){
  hint.setText("Pairing…");
  new Thread(()->{
   try(Socket s=new Socket()){
    s.connect(new InetSocketAddress(host,port),4000);s.setSoTimeout(3000);
    byte[] iv=new byte[12];Main.rand.nextBytes(iv);
    Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
    cipher.init(Cipher.ENCRYPT_MODE,new SecretKeySpec(Base64.decode(token,Base64.URL_SAFE),"AES"),new GCMParameterSpec(128,iv));
    s.getOutputStream().write(iv);s.getOutputStream().write(cipher.doFinal(getSharedPreferences("private",0).getString("key","").getBytes("US-ASCII")));
    if(s.getInputStream().read()!=1)throw new Exception();
    runOnUiThread(()->{if(resumed)setResult(RESULT_OK);finish();});
   }catch(Exception e){runOnUiThread(()->{Toast.makeText(this,"Check Wi-Fi or try Manual",1).show();finish();});}
  }).start();
 }
}
