import socket,hmac,threading,time,wave,sys,os,queue,re,ipaddress
from pathlib import Path
from audiofx import Monitor, LowCut, outputs
import json
import numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import tkinter as tk
from tkinter import messagebox
from vault import store,load,folder
def receive(sock,n):
 b=bytearray()
 while len(b)<n:
  chunk=sock.recv(n-len(b))
  if not chunk:raise EOFError('Phone stopped')
  b.extend(chunk)
 return bytes(b)
def frames(sock,key):
 nonce=receive(sock,32)
 def mac(i):return hmac.digest(key.encode('ascii'),bytes([i])+nonce,'sha256')
 sock.sendall(mac(1))
 aes=AESGCM(mac(2));i=0
 while True:
  yield aes.decrypt(i.to_bytes(12,'big'),receive(sock,1936),None)
  i+=1
class Gain:
 def __init__(self):self.g=1.
 def apply(self,data,db,cut=None,enabled=False):
  x=np.frombuffer(data,dtype='<i2').astype(np.float32)
  if cut is not None:x=cut.process(x,enabled)
  p=max(float(np.abs(x).max()),1.)
  goal=min(10**(db/20),27700/p)
  self.g=min(goal,self.g*1.025)
  return (x*self.g).astype('<i2').tobytes(),20*np.log10(p*self.g/32768),self.g<10**(db/20)*.98
def latest_take(directory):
 files=(f for pattern in ('Take-*.wav','MicUplink Record *.wav') for f in directory.glob(pattern) if f.is_file())
 return max(files,key=lambda f:f.stat().st_mtime_ns,default=None)

def new_take(directory):
 numbers=(int(m[1]) for path in directory.glob('MicUplink Record *.wav')
          if (m:=re.fullmatch(r'MicUplink Record ([0-9]{1,12})\.wav',path.name,re.I)))
 n=max(numbers,default=0)+1
 while True:
  path=directory/f'MicUplink Record {n:03d}.wav'
  try:path.touch(exist_ok=False)
  except FileExistsError:
   n+=1
   continue
  writer=wave.open(str(path),'wb')
  writer.setparams((1,2,48000,0,'NONE','not compressed'))
  return path,writer

if __name__=='__main__':
 import winsound
 recordings=Path.home()/'Music'/'MicUplink'
 recordings.mkdir(parents=True,exist_ok=True)
 events=queue.Queue();lock=threading.Lock();stop=threading.Event();stop.set()
 live=False;writer=None;last=None;peak=-90;db=0;limited=False;start=0;count=0;part=0
 monitor=Monitor();bridge=Monitor()
 paused=False
 prefs=folder/'settings.json'
 try:
  options=json.loads(prefs.read_text())
  if not isinstance(options,dict):options={}
 except (OSError,ValueError):options={}
 lowcut=bool(options.get('lowcut',False))
 def finish():
  global writer,paused
  with lock:
   paused=False
   if writer:writer.close();writer=None
 def begin():
  global last,writer,count
  last,writer=new_take(recordings);count=0
 def worker(ip,key):
  global live,peak,limited,count
  while not stop.is_set():
   try:
    events.put("Connecting")
    with socket.create_connection((ip,38462),timeout=4) as sock:
     sock.settimeout(4);gain=Gain();cut=LowCut()
     for data in frames(sock,key):
      if stop.is_set():break
      if not live:
       store(ip,key);events.put("Live");live=True
      block,p,limit=gain.apply(data,db,cut,lowcut)
      bridge.push(block)
      if not playing:monitor.push(block)
      peak=max(peak-1.4,p);limited=limit
      with lock:
       if writer and not paused:
        if count>=1800000:writer.close();begin()
        writer.writeframes(block);count+=1
   except OSError as err:
    if getattr(err, 'errno', None)==28:events.put('Disk full');stop.set()
    else:events.put('Retrying')
   except Exception as err:
    events.put('Retrying')
   finally:
    live=False;peak=-90;finish()
   stop.wait(2)
  events.put('idle')

 from PIL import Image, ImageTk, ImageDraw
 import ctypes
 ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("XMON4U.MicUplink")
 ctypes.windll.user32.SetProcessDPIAware()
 root=tk.Tk();root.title("MicUplink")
 assets=Path(__file__).resolve().parent
 root.iconbitmap(str(assets/'MicUplink.ico'))
 scale=max(0.85,min(root.winfo_fpixels('1i')/96,(root.winfo_screenheight()-100)/546))
 def u(n):return round(n*scale)
 paper='#F6F5F1';ink='#191A1C';dim='#666664';accent='#FF572F';silver='#E7E6E1';grey='#BABCC0'
 root.configure(bg=paper);root.resizable(False,False)
 cv=tk.Canvas(root,width=u(462),height=u(546),bg=paper,highlightthickness=0)
 cv.pack()
 def font(n,strong=False):return ('Segoe UI Semibold' if strong else 'Segoe UI',-u(n))
 def txt(x,y,t,size=14,col=ink,anchor='w',bold=False):
  return cv.create_text(u(x),u(y),text=t,font=font(size,bold),fill=col,anchor=anchor)
 pics={}
 def photo(img):
  out=ImageTk.PhotoImage(img);pics[id(out)]=out;return out
 def panel(w,h,r,c):
  im=Image.new('RGBA',(u(w)*3,u(h)*3))
  ImageDraw.Draw(im).rounded_rectangle((0,0,im.width-1,im.height-1),radius=u(r)*3,fill=c)
  return photo(im.resize((u(w),u(h)),Image.Resampling.LANCZOS))
 def place(x,y,im):return cv.create_image(u(x),u(y),image=im,anchor='nw')
 place(20,17,photo(Image.open(assets/'mark.png').resize((u(43),u(43)),Image.Resampling.LANCZOS)))
 txt(68,38,'MicUplink',23,ink,'w',True)
 place(26,79,panel(410,202,24,ink))
 dot=cv.create_oval(u(49),u(104),u(57),u(112),fill=grey,width=0)
 status=txt(66,107,'OFFLINE',12,grey,'w',True)
 route=txt(412,107,'Recorder',13,grey,'e')
 def route_mic(enabled):
  bridge.close()
  if not enabled:
   cv.itemconfig(route,text='Recorder',fill=grey);return
  try:
   targets=[idx for name,idx in outputs().items() if 'micuplink' in name.lower()]
   if len(targets)!=1:raise RuntimeError('MicUplink driver required')
   bridge.start(targets[0],40,100)
   cv.itemconfig(route,text='Virtual mic on',fill='#7EE4B6')
  except Exception:
   cv.itemconfig(route,text='Mic unavailable',fill='#FFBA71')
 route_mic(options.get('virtualMic',True))
 clock=txt(231,156,'00:00.0',40,'#FFFFFF','center',True)
 bars=[cv.create_line(u(52+i*5.6),u(217),u(52+i*5.6),u(218),width=max(2,u(3)),fill=grey,capstyle='round') for i in range(65)]
 meter=txt(231,254,'— dBFS',12,grey,'center',True)
 txt(31,309,'Input gain',15,ink,'w',True)
 gaintext=txt(430,309,'0 dB',15,ink,'e',True)
 cv.create_line(u(36),u(339),u(426),u(339),width=u(4),fill='#DCDCD6',capstyle='round')
 active=cv.create_line(u(36),u(339),u(84),u(339),width=u(4),fill=accent,capstyle='round')
 knob=cv.create_oval(0,0,1,1,fill=ink,outline=paper,width=u(2))
 def change(n):
  global db
  db=max(-6,min(42,round(n)));x=u(36+390*(db+6)/48)
  cv.coords(active,u(36),u(339),x,u(339));cv.coords(knob,x-u(10),u(329),x+u(10),u(349))
  cv.itemconfig(gaintext,text=(('%+d'%db) if db else '0')+' dB')
 change(options.get("gain",0))
 sliding=False
 def slide(e):
  global sliding
  sliding=u(319)<e.y<u(361)
  if sliding:change(48*(e.x/scale-36)/390-6)
 cv.bind('<Button-1>',slide)
 cv.bind('<B1-Motion>',lambda e:change(48*(e.x/scale-36)/390-6) if sliding else None)
 root.bind('<Left>',lambda e:change(db-1));root.bind('<Right>',lambda e:change(db+1))
 ip,key=load();dialog=None;pending=False;playing=0;elapsed=0
 last=latest_take(recordings)
 def action(x,y,w,h,t,fn,colors,size=15):
  ims=[panel(w,h,h//2,c) for c in colors]
  a=place(x,y,ims[0]);b=txt(x+w/2,y+h/2-1,t,size,ink,'center',True)
  def update(t,i=0,col=ink):
   cv.itemconfig(a,image=ims[i]);cv.itemconfig(b,text=t,fill=col)
  for item in (a,b):
   cv.tag_bind(item,'<ButtonRelease-1>',lambda e:fn() if not sliding else None)
   cv.tag_bind(item,'<Enter>',lambda e:cv.configure(cursor='hand2'))
   cv.tag_bind(item,'<Leave>',lambda e:cv.configure(cursor=''))
  return update
 def connect():
  if not stop.is_set():return
  stop.clear();threading.Thread(target=worker,args=(ip,key),daemon=True).start()
 def pair():
  global dialog
  if dialog and dialog.winfo_exists():dialog.lift();return
  d=dialog=tk.Toplevel(root);d.title('Pair phone');d.transient(root);d.configure(bg=paper,padx=u(22),pady=u(20));d.resizable(False,False)
  d.iconbitmap(str(assets/'MicUplink.ico'))
  def line(t,n=14):tk.Label(d,text=t,bg=paper,fg=ink,font=font(n,True)).pack(anchor='w',pady=5)
  line('Pair phone',22);line('On your phone, tap Pair → Manual.',13)
  def field(title,value,hide=False):
   line(title);entry=tk.Entry(d,font=font(16),width=30,relief='flat',show='•' if hide else '',bg='white',fg=ink)
   entry.insert(0,value);entry.pack(ipady=7,pady=(0,10));return entry
  host=field('Phone IPv4',ip);secret=field('Pairing key',key,True)
  def submit(*e):
   global ip,key,pending
   try:addr=str(ipaddress.IPv4Address(host.get().strip()))
   except ValueError:return messagebox.showinfo('MicUplink','Enter the phone IPv4 address.',parent=d)
   token=''.join(secret.get().upper().split())
   if len(token)!=16 or not token.isascii():return messagebox.showinfo('MicUplink','Enter all 16 characters.',parent=d)
   ip,key=addr,token;d.destroy()
   if not stop.is_set():pending=True;stop.set()
   else:connect()
  def button(t,fn,color):tk.Button(d,text=t,bg=color,fg=ink,font=font(15,True),bd=0,pady=9,command=fn).pack(fill='x',pady=4)
  def showqr():
   from pairing import interfaces,Invite
   try:hosts=interfaces(ip)
   except OSError:hosts=[]
   if not hosts:return messagebox.showinfo('MicUplink','Connect to a local network or use Manual.',parent=d)
   q=tk.Toplevel(d);q.transient(d);q.title('Scan to pair');q.configure(bg=paper,padx=u(22),pady=u(16));q.resizable(False,False)
   tk.Label(q,text='Pair → Scan PC QR code',font=font(19,True),bg=paper,fg=ink).pack()
   pic=tk.Label(q,bg=paper);pic.pack(pady=u(10))
   note=tk.Label(q,font=font(13),bg=paper,fg=dim);note.pack()
   choice=tk.StringVar(q,value=hosts[0])
   current=None
   def cancel():
    if current:current.done.set()
   def generate(*args):
    nonlocal current
    cancel()
    try:invite=current=Invite(choice.get())
    except OSError:
     pic.configure(image='');note.configure(text='Unavailable · Try Manual');return
    pic.image=ImageTk.PhotoImage(invite.image(u(270)));pic.configure(image=pic.image)
    def poll():
     if invite.done.is_set():return
     if not invite.result.empty():
      addr,token=invite.result.get()
      host.delete(0,'end');host.insert(0,addr);secret.delete(0,'end');secret.insert(0,token)
      submit();return
     left=int(invite.end-time.monotonic()+.99)
     if left<=0:
      cancel();pic.configure(image='');note.configure(text='Expired · Refresh code');return
     note.configure(text=f'Same network  ·  {left//60}:{left%60:02d} remaining')
     q.after(200,poll)
    poll()
   if len(hosts)>1:tk.OptionMenu(q,choice,*hosts,command=generate).pack(pady=4)
   for label,fn in [('Refresh code',generate),('Manual',q.destroy)]:
    tk.Button(q,text=label,font=font(14,True),bg=silver,fg=ink,bd=0,pady=u(7),command=fn).pack(fill='x',pady=3)
   q.bind('<Destroy>',lambda e: (cancel(),d.grab_set()) if e.widget==q and d.winfo_exists() else None)
   q.bind('<Escape>',lambda e:q.destroy());q.grab_set();generate()
  button('Connect',submit,accent)
  button('Show QR code',showqr,silver)
  if not stop.is_set():button('Disconnect',lambda:(stop.set(),d.destroy()),silver)
  d.bind('<Return>',submit);d.grab_set();host.focus_set()
 def pause():
  global paused
  with lock:
   if writer:paused=not paused
 def saveprefs():
  options.update(gain=db,lowcut=lowcut)
  prefs.write_text(json.dumps(options))
 def settings():
  global dialog
  if dialog and dialog.winfo_exists():dialog.lift();return
  from tkinter import ttk
  d=dialog=tk.Toplevel(root);d.title('Audio settings');d.transient(root)
  d.configure(bg=paper,padx=u(23),pady=u(18));d.resizable(False,False)
  d.iconbitmap(str(assets/'MicUplink.ico'))
  d.geometry('+%d+%d'%(root.winfo_rootx()+u(25),root.winfo_rooty()+u(42)))
  def line(t,size=13,pad=3,color=dim):
   tk.Label(d,text=t,bg=paper,fg=color,font=font(size,size>14)).pack(anchor='w',pady=u(pad))
  def switch(t,var):
   tk.Checkbutton(d,text=t,variable=var,font=font(15,True),bg=paper,fg=ink,activebackground=paper,selectcolor='white',bd=0,cursor='hand2').pack(anchor='w',pady=u(4))
  line('Audio settings',21,4,ink)
  hp=tk.BooleanVar(value=lowcut);mon=tk.BooleanVar(value=monitor.stream is not None)
  vm=tk.BooleanVar(value=options.get('virtualMic',True))
  switch('MicUplink virtual microphone',vm)
  line('Send live audio even when Record is off.')
  switch('Low cut  ·  80 Hz',hp)
  line('Reduce low rumble in your recording.')
  tk.Frame(d,bg='#DCDCD6',height=1).pack(fill='x',pady=u(10))
  switch('Live monitoring',mon)
  line('Use headphones to prevent feedback.')
  try:devices={k:v for k,v in outputs().items() if 'micuplink' not in k.lower()}
  except Exception:devices={}
  device=tk.StringVar(value=options.get('device',''))
  if device.get() not in devices:device.set(next((n for n in devices if 'headphone' in n.lower() or 'realtek(r)' in n.lower()),next(iter(devices),'')))
  box=ttk.Combobox(d,width=36,state='readonly',textvariable=device,values=list(devices),font=font(13));box.pack(fill='x',pady=u(8),ipady=u(4))
  row=tk.Frame(d,bg=paper);row.pack(fill='x')
  tk.Label(row,text='Monitor buffer',bg=paper,fg=ink,font=font(14)).pack(side='left')
  delay=tk.StringVar(value=str(options.get('delay',80))+' ms')
  ttk.Combobox(row,textvariable=delay,state='readonly',values=['40 ms','80 ms','160 ms','240 ms'],width=9,font=font(13)).pack(side='right',ipady=u(3))
  vol=tk.Scale(d,label='Monitor volume (%)',from_=0,to=100,orient='horizontal',font=font(13),bg=paper,fg=ink,troughcolor=silver,highlightthickness=0,activebackground=accent)
  vol.set(options.get('vol',15));vol.pack(fill='x',pady=u(6))
  def apply():
   global lowcut
   try:
    ms=int(delay.get().split()[0])
    if mon.get():
     if device.get() not in devices:raise RuntimeError('Select a connected playback device.')
     monitor.start(devices[device.get()],ms,vol.get())
    else:monitor.close()
    lowcut=hp.get()
    options['virtualMic']=vm.get()
    if vm.get()!=(bridge.stream is not None):route_mic(vm.get())
    options.update(device=device.get(),delay=ms,vol=vol.get())
    saveprefs()
    d.destroy()
   except Exception as err:messagebox.showerror('MicUplink',str(err),parent=d)
  tk.Button(d,text='Apply',command=apply,bg=accent,bd=0,fg=ink,font=font(15,True),cursor='hand2',pady=u(9)).pack(fill='x',pady=u(4))
  d.grab_set()
 def stopplay():
  global playing
  winsound.PlaySound(None,0);playing=0
 def record():
  if writer:finish();return
  if not live:
   if stop.is_set() and ip and key:connect()
   else:pair()
   return
  stopplay()
  try:
   with lock:
    if live:begin()
  except Exception as err:messagebox.showerror('MicUplink',str(err))
 def play():
  global playing
  if playing:stopplay();return
  if writer or not last:return
  try:
   with wave.open(str(last)) as f:duration=f.getnframes()/f.getframerate()
   winsound.PlaySound(str(last),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
   playing=time.monotonic()+duration
  except Exception as err:messagebox.showerror('MicUplink',str(err))
 settingsbtn=action(239,20,107,38,'Settings',settings,[silver],14)
 pairbtn=action(356,20,80,38,'Pair',lambda:pair() if not writer else None,[silver],14)
 rec=action(26,375,410,56,'Connect',record,[accent,ink],17)
 listen=action(26,444,198,44,'Play last',lambda:pause() if writer else play(),[silver,'#FFD5C9'])
 action(238,444,198,44,'Recordings',lambda:os.startfile(recordings),[silver])
 credit=txt(231,518,'by XMON4U',13,dim,'center',True)
 cv.tag_bind(credit,'<Button-1>',lambda e:messagebox.showinfo('MicUplink  1.1 dev','Developed by XMON4U\n48 kHz · 16-bit PCM · Mono\n\nP  —  Pause / Resume\nSpace  —  Record / Stop\n←   →  —  Input gain\n\n'+str(recordings)))
 root.bind('<space>',lambda e:record() if e.widget==root else None)
 root.bind('<Key-p>',lambda e:pause() if e.widget==root else None)
 history=[0]*65;state='Offline'
 def tick():
  global state,pending,playing
  while not events.empty():
   state=events.get()
   if state=='idle':
    state='Offline'
    if pending:pending=False;connect()
   if state=='Disk full':messagebox.showerror('MicUplink','Recording stopped. Check free disk space.')
  if playing and time.monotonic()>=playing:playing=0
  color='#FFBA71' if paused else accent if writer else '#7EE4B6' if live else grey
  cv.itemconfig(status,text='PAUSED' if paused else 'RECORDING' if writer else state.upper(),fill=color);cv.itemconfig(dot,fill=color)
  seconds=count//50
  cv.itemconfig(clock,text='%02d:%02d.%d'%(seconds//60,seconds%60,(count//5)%10))
  history.pop(0);history.append(min(1,max(0,(60+peak)/60)) if live else 0)
  for i,(item,a) in enumerate(zip(bars,history)):
   x=u(52+i*5.6);half=u(max(.6,22*a**1.6))
   cv.coords(item,x,u(217)-half,x,u(217)+half)
   cv.itemconfig(item,fill=('#FFB36B' if a>.94 else accent) if a else '#595B5F')
  cv.itemconfig(meter,text=('%.1f dBFS'%peak if live and peak>-89 else '— dBFS'))
  pairbtn('Pair',0,dim if writer else ink)
  if writer:rec('Stop',1,'white')
  elif live:rec('Record')
  else:rec('Connect' if stop.is_set() and key else 'Pair phone' if not key else 'Check connection')
  if writer:listen('Resume' if paused else 'Pause',1 if paused else 0,ink)
  else:listen('Stop playback' if playing else 'Play last',0,ink if last else '#70706F')
  settingsbtn('Settings  •' if lowcut or monitor.stream else 'Settings')
  root.after(65,tick)
 def close():
  stop.set();finish();stopplay()
  try:bridge.close();monitor.close();saveprefs()
  finally:root.destroy()
 root.protocol('WM_DELETE_WINDOW',close);tick()
 if ip and key:root.after(350,connect)
 root.mainloop()
