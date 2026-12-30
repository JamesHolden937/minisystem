"""Labelled comparison pictures from logs/lighting/ab: pairs.jpg (now against natural), looks.jpg (all four)."""
import os; from PIL import Image, ImageDraw, ImageFont
D=os.path.expanduser("~/minisystem/logs/lighting/"); F=ImageFont.truetype(next(f for f in ("/usr/share/fonts/noto/NotoSans-Bold.ttf","/usr/share/fonts/TTF/DejaVuSans-Bold.ttf","/usr/share/fonts/liberation/LiberationSans-Bold.ttf") if os.path.exists(f)),30)
R=[("bE47","Beach under bright cloud"),("peak50","Snow"),("side12","Mountains, low Sun"),("storm","Morning storm at the pad"),("needle45","Forest"),("launch","Launch"),("space140","Orbit"),("nightpad","After sunset")]; N={"vision":"Now (Vision)","natural":"Natural","filmic":"Filmic","cinematic":"Cinematic"}
def make(rows,looks,w,out):
    h=w*9//16; im=Image.new("RGB",(w*len(looks)+6*(len(looks)-1),(h+6)*len(rows)))
    d=ImageDraw.Draw(im)
    for r,(v,t) in enumerate(rows):
        for c,l in enumerate(looks):
            x,y=c*(w+6),r*(h+6); im.paste(Image.open(f"{D}ab/{v}_{l}.png").convert("RGB").resize((w,h),Image.LANCZOS),(x,y)); s=N[l]+(" - "+t if c==0 else ""); d.rectangle((x,y,x+d.textlength(s,F)+20,y+44),fill=(0,0,0)); d.text((x+10,y+3),s,font=F,fill=(255,255,255))
    im.save(D+out,quality=90)
make(R,["vision","natural"],1280,"pairs.jpg"); make(R,list(N),900,"looks.jpg")
