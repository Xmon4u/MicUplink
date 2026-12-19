from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
orange='#FF572F';ink='#1B1C20';white='#FFFFFF'
# One geometric mark at every size: capsule, uplink and microphone cradle.
def mark(size=1024,tile=False):
 im=Image.new('RGBA',(1024,1024));d=ImageDraw.Draw(im)
 if tile:d.rounded_rectangle((0,0,1023,1023),238,orange)
 fg=white if tile else orange
 base=white if tile else ink
 d.rounded_rectangle((349,123,675,623),163,fg)
 d.arc((238,201,786,777),0,180,base,69)
 for x in (272,752): d.ellipse((x-34,456,x+34,524),base)
 d.rounded_rectangle((477,734,547,902),34,base)
 d.rounded_rectangle((368,837,656,906),34,base)
 cut=orange if tile else white
 d.line((512,288,512,499),cut,52)
 for a,b in [((438,353),(512,279)),((512,279),(586,353))]:
  d.line([a,b],cut,51)
  for x,y in (a,b,(512,497)):d.ellipse((x-25,y-25,x+25,y+25),cut)
 return im.resize((size,size),Image.Resampling.LANCZOS)
icon=mark(tile=True);icon.save('MicUplink.png')
icon.save('MicUplink.ico',sizes=[(i,i) for i in [16,24,32,48,64,128,256]])
mark(180).save('mark.png')
r=Path('res/drawable-nodpi');mark(240).save(r/'mark.png')
badge=Image.new('RGBA',(512,512),orange);badge.alpha_composite(mark(380,True),(66,66));badge.save(r/'launcher.png')
logo=Image.new('RGBA',(1540,440));logo.alpha_composite(mark(390),(0,25))
d=ImageDraw.Draw(logo);font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',215)
d.text((392,191),'MicUplink',fill=ink,font=font,anchor='lm')
logo.crop(logo.getbbox()).save('Wordmark.png')

