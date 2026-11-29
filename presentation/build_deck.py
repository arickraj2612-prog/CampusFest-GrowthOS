"""Regenerate the editable PowerPoint, PDF, and previews. Requires Pillow and Arial."""
from pathlib import Path
from html import escape
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED
import os
import sqlite3
import sys
from decimal import Decimal, ROUND_HALF_UP
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.metrics import DB, snapshot
from src.strategy import BETS, presets, simulate

with sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True) as database:
    closed = snapshot(database, "2025-04-20")
actual = closed["overview"]
campaigns = {r["campaign_id"]:r for r in closed["campaigns"]}
base_plan=presets()["Base"]
model=simulate(**base_plan)
stretch=simulate(**presets()["Stretch"])
OUT = ROOT / "submission"
EDIT = ROOT / "presentation" / "editable_source"
PREV = ROOT / "presentation" / "previews"
for path in (OUT, EDIT, PREV):
    path.mkdir(parents=True, exist_ok=True)
W,H=1280,720
NAVY,TEAL,LIGHT,INK,MUTED,GREY,WHITE,GOLD="#132B40","#08736C","#E1F3EF","#182D3C","#435D6A","#D0DFE2","#FFFFFF","#A46018"
slides=[]
def slide():
    slides.append([])
def rect(x,y,w,h,c):
    slides[-1].append(("rect",x,y,w,h,c))
def font(size,bold=False):
    name="arialbd.ttf" if bold else "arial.ttf"
    for location in [Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/name, Path("/usr/share/fonts/truetype/liberation2")/("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf")]:
        if location.exists():
            return ImageFont.truetype(str(location),size*4)
    raise RuntimeError("Install Arial or Liberation Sans to render the deck.")
def txt(x,y,text,size=21,color=INK,bold=False,width=None):
    if width and font(size,bold).getlength(text)/4>width+1:
        raise ValueError(f"Line exceeds {width}: {text}")
    slides[-1].append(("text",x,y,text,size,color,bold))
def para(x,y,text,width,size=19,color=INK,bold=False,leading=None):
    leading=leading or int(size*1.30)
    assembled=""
    for word in text.split():
        proposed=(assembled+" "+word).strip()
        if assembled and font(size,bold).getlength(proposed)/4>width:
            txt(x,y,assembled,size,color,bold,width);y+=leading;assembled=word
        else:assembled=proposed
    if assembled:txt(x,y,assembled,size,color,bold,width);y+=leading
    return y
def lines(x,y,strings,size=19,leading=25,col=INK,bold=False,width=None):
    for i,t in enumerate(strings):txt(x,y+i*leading,t,size,col,bold,width)
def base(page,label,title,sub):
    slide();rect(0,0,W,H,"#F8FBFA");rect(0,0,W,9,TEAL)
    txt(45,29,"CAMPUSFEST  /  GROWTHOS",16,TEAL,True)
    txt(370,29,label.upper(),16,MUTED,True)
    txt(1193,29,f"0{page} / 03",16,MUTED,True)
    txt(45,68,title,38,NAVY,True,1180)
    txt(46,124,sub,20,MUTED,False,1185)
def footer(label):
    rect(45,672,1190,1,GREY);txt(45,687,label,14,MUTED,False,1190)

base(1,"Attendee growth  /  Bengaluru proposal",f"Aim for {model['attendees']:,} verified attendees in Bengaluru",
     "Arick Das   /   22164003   /   IIT (BHU) Varanasi   /   Pharmaceutical Engineering and Technology")
# Focal funnel, left; operating case and market evidence, right.
rect(45,168,685,226,NAVY)
txt(65,185,"BASE CASE  /  TWO-DAY UNIQUE PEOPLE",15,"#96D3C7",True)
for x,n,k,s in [(65,f"{model['reach']:,}","Reachable people","After overlap"),(293,f"{model['registrations']:,}","Registrations",f"{base_plan['registration_rate']:.1%} of reach"),(505,f"{model['attendees']:,}","Verified attendees",f"{model['show_up']:.0%} show + {base_plan['walk_ins']} walk-ins")]:
    txt(x,228,n,42,WHITE,True);txt(x,286,k,19,WHITE,True);txt(x,319,s,17,"#C3DDD9")
txt(65,361,"16,000 owned contacts + 17,000 additional contacts × 80% distinct",19,WHITE)
txt(47,419,"Use CampusFest 2025 as the starting point",23,NAVY,True)
para(47,459,f"{actual['registrations']:,} external registrants produced {actual['registered_attendees']:,} verified arrivals ({actual['attendance_rate']:.2%}). Another {actual['walkins']} arrived without registering, bringing attendance to {actual['attendees']:,} against a {actual['attendance_target']:,} target.",665,20)
para(47,552,"Base assumes 68% organic show-up plus a 4-point reminder lift. Spend INR 270k: INR 73 per expected registration and INR 99 per attendee, versus INR 134 per historical attendee.",665,19)
txt(758,174,"Start with campus networks",22,TEAL,True)
para(758,212,"Bangalore Urban had 1,058 colleges in AISHE 2020–21. IISc’s Pravega shows a local market for intercollege events. Test co-hosts, tagged invites and metro route cards.",470,19)
para(758,330,"Assumed reach: 20 campus lists × 800. Additional gross contacts: clubs 6k, ambassadors 5k, crew 4k and local high-intent prospects 2k.",470,19)
rect(749,446,485,202,LIGHT)
txt(768,466,f"Stretch to {stretch['attendees']:,}  /  +{stretch['attendees']/actual['attendees']-1:.0%} vs history",22,TEAL,True)
para(768,503,"4,144 RSVPs (14% of reach) × 78% show + 85 walk-ins = 3,317 demand. Admit up to 3,200 using timed slots and standby.",446,19)
para(768,587,"Allow 2,000 entries/day and 800 return visits. Waitlist 117 if demand holds. Verify venue limits.",446,18)
footer("Historical: Attendee Dataset, 20 Apr 2025 EOD IST. City: AISHE 2020–21, IISc Pravega, BMRCL. All proposed reach, lifts, costs and capacity are planning assumptions.")

base(2,"Investment choices","Fund club co-hosts first and cap paid acquisition",
     f"Historical spend per first-touch attendee: INR {campaigns['C04']['cost_per_attendee']:.0f} for college partnerships, INR {campaigns['C05']['cost_per_attendee']:.0f} for referrals and INR {campaigns['C02']['cost_per_attendee']:.0f} for paid social.")
headers=[(50,"PRIORITY / MECHANISM / PILOT KPI"),(413,"OWNER / DELIVERY WINDOW"),(750,"INR"),(856,"ADDED"),(954,"CONF."),(1083,"SCORE")]
rect(45,164,1190,41,NAVY)
for x,v in headers:txt(x+6,176,v,15,WHITE,True)
rows=[
("1   Club co-hosts","Give 30 clubs competition slots.","Co-host vs usual post / arrivals per 100 invited","Partner lead + 2 liaisons","W–8 to –2  /  secure brackets"),
("2   Bring your crew","Give student crews group arrival slots.","Team vs solo invite / verified peers per captain","Referral PM + analyst","W–5 to –1  /  unique invite links"),
("3   Arrival reminders","Send registrants a gate, time and route.","Route vs standard reminder / show-up lift","CRM lead + venue liaison","W–2 to gate  /  consent + route"),
("4   Campus ambassadors","Reward reps for verified arrivals.","Rep vs standard / arrivals per 100 invited","Campus lead + 20 reps","W–7 to –1  /  campus permission"),
("5   High-intent paid","Target local prospects who have yet to register.","Ads vs holdout / cost per additional attendee","Performance marketer","W–4 to –1  /  consented audience")]
for i,(name,how,pilot,owner,dep) in enumerate(rows):
    b=BETS[i]
    amount=b["budget"]
    added=model["details"][b["key"]]
    cost,delta,conf=f"{amount/1000:.0f}k",f"{added:.0f}",f"{b['confidence']:.0%}"
    priority=Decimal(str(round(added,6)))*Decimal(str(b["confidence"]))/Decimal(str(amount/10000))
    score=str(priority.quantize(Decimal("0.1"),rounding=ROUND_HALF_UP))
    y=205+65*i
    rect(45,y,1190,64,WHITE if i%2==0 else "#EDF3F2")
    txt(57,y+3,name,19,NAVY,True);txt(57,y+25,how,15,INK,width=350)
    txt(57,y+44,pilot,15,MUTED,width=350)
    txt(419,y+8,owner,18);txt(419,y+36,dep,16,MUTED)
    for x,v in [(756,cost),(862,delta),(960,conf)]:txt(x,y+19,v,21,NAVY,True)
    rect(1088,y+40,round(float(score)*2.5),4,TEAL);txt(1089,y+10,score,20,TEAL,True)
txt(48,555,"Deploy INR 270k; hold INR 30k in reserve.",22,TEAL,True)
para(48,591,"1,420 expected without new initiatives + 1,304 added = 2,724. Remove 20% overlap before acquisition credit. A ~6-point lift on 2,500 treated yields a 4-point lift across 3,700.",585,17)
para(677,549,"Score = added attendees × confidence / spend in INR 10k. Clubs: 408 × .75 / 7 = 43.7. Expand club and crew distribution after a winning test. Stage rep funding; cut paid first if cash tightens.",549,18)
footer("Planned incremental contributions and confidence judgments. Historical efficiency is descriptive first-touch attribution. Full assumptions and tradeoffs: research/strategy.md.")

base(3,"Experiments & operating decisions","Use holdouts to earn the next funding release",
     "Pre-register assignment. Compare verified arrivals across assigned groups. Leading signals trigger fixes before the gates open.")
rect(45,161,1190,41,NAVY)
for x,h in [(55,"TEST / MINIMUM WINDOW"),(355,"RISK / EARLY SIGNAL"),(632,"SCALE ON FINAL OUTCOME"),(945,"CHANGE ACTION")]:
    txt(x,174,h,15,WHITE,True)
rows=[
("Clubs: co-host vs post","30 clubs, 15/arm, 2 weeks","Audience overlap","Day 7: <10 sign-ups / 100 invited","+5 arrivals / 100 invited","vs usual-post clubs","Pair similar clubs;","revise event slots."),
("Crew: team vs solo invite","800 captains, 400/arm, 10 days","Self-referrals or spillover","Day 7: <0.35 sign-ups / captain","+0.25 verified peers","per assigned captain","Deduplicate peers;","cap group incentives."),
("Arrival: route vs standard","1,200/arm through event close","Fatigue; opt-outs >2%","Route opens and opt-outs","+6 points in treated","vs standard show-up","Shorten message;","send a day earlier."),
("Reps: rep vs standard","20 campuses, 10/arm, 2 weeks","Existing intent credited to rep","Day 7: <10 sign-ups / 100 invited","+4 arrivals / 100 invited","vs standard outreach","Audit IDs; pay on","verified arrivals."),
("Paid: ads vs suppression","2k prospects, 20% holdout, 14d","Organic sign-ups captured","Day 14: INR / new sign-up >175","Incremental CPA ≤ INR 250","Change >250–350; stop >350","Exclude registrants;","narrow geography.")]
for i,row in enumerate(rows):
    y=202+65*i;rect(45,y,1190,64,WHITE if i%2==0 else "#EDF3F2")
    for j,x in enumerate([55,355,632,945]):
        lines(x,y+10,[row[j*2],row[j*2+1]],17,23,TEAL if j==2 else INK,j==2,width=[290,266,303,280][j])
txt(47,548,"Scale only with a clear interval; stop on nonpositive lift.",22,TEAL,True)
para(47,584,"For the first four tests, change if lift is positive but below the scale bar. If the 95% interval crosses a gate or sample is short, record insufficient data. Pause reminders immediately above 2% opt-outs.",595,17)
para(676,547,"Review dashboard signals weekly. A 20% budget cut uses the reserve and trims paid by INR 30k, forecasting 2,601. Ask the copilot to check the funnel and draft an owner task. Confirm it and revisit lift after check-in.",552,18)
footer("Thresholds are pilot assumptions. Compare randomized units as assigned; use cluster-aware intervals for campuses and clubs. Release reserve only with spare day-specific capacity.")

# Draw once into editable text boxes and vector rectangles in both export formats.
def rgb(color):
    return " ".join(f"{int(color[i:i+2],16)/255:.4f}" for i in (1,3,5))
def clean(value):
    return value.replace("≤","<=").replace("≥",">=").replace("−","-")
def pdf_string(s):
    return b"(" + clean(s).encode("cp1252").replace(b"\\",b"\\\\").replace(b"(",b"\\(").replace(b")",b"\\)") + b")"
def pdf():
    objects=[]
    def add(s):
        objects.append(s if isinstance(s,bytes) else s.encode("ascii"));return len(objects)
    add("<< /Type /Catalog /Pages 2 0 R >>")
    add("<< /Type /Pages /Count 3 /Kids [5 0 R 7 0 R 9 0 R] >>")
    for fam in ["Helvetica","Helvetica-Bold"]:
        add(f"<< /Type /Font /Subtype /Type1 /BaseFont /{fam} /Encoding /WinAnsiEncoding >>")
    for slide in slides:
        content=[]
        for kind,x,y,*args in slide:
            if kind=="rect":
                w,h,c=args;content.append(f"{rgb(c)} rg {x} {H-y-h} {w} {h} re f".encode())
            else:
                s,size,c,bold=args
                content.append(f"BT {rgb(c)} rg /F{2 if bold else 1} {size} Tf 1 0 0 1 {x} {H-y-size*.81:.2f} Tm ".encode()+pdf_string(s)+b" Tj ET")
        stream=b"\n".join(content)
        next_stream=len(objects)+2
        add(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {next_stream} 0 R >>")
        add(f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"\nendstream")
    output=bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n");offsets=[0]
    for i,o in enumerate(objects,1):
        offsets.append(len(output));output.extend(f"{i} 0 obj\n".encode()+o+b"\nendobj\n")
    xref=len(output);output.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    (OUT/"RISA_Growth_Strategy_Arick_Das.pdf").write_bytes(output)
def powerpoint():
    ns="http://schemas.openxmlformats.org/"
    office=ns+"officeDocument/2006/relationships"
    pack=ns+"package/2006/relationships"
    a=ns+"drawingml/2006/main"; p=ns+"presentationml/2006/main"
    decl=f'xmlns:p="{p}" xmlns:a="{a}" xmlns:r="{office}"'
    group='<p:nvGrpSpPr><p:cNvPr id="1" name="Group"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
    def rel(*links):
        return f'<Relationships xmlns="{pack}">'+''.join(f'<Relationship Id="rId{i}" Type="{office}/{kind}" Target="{target}"/>' for i,(kind,target) in enumerate(links,1))+'</Relationships>'
    def xfrm(x,y,w,h):
        return f'<a:xfrm><a:off x="{int(x*9525)}" y="{int(y*9525)}"/><a:ext cx="{int(w*9525)}" cy="{int(h*9525)}"/></a:xfrm>'
    def solid(c):
        return f'<a:solidFill><a:srgbClr val="{c[1:]}"/></a:solidFill>'
    def shape(i,el):
        kind,x,y,*args=el
        if kind=="rect":
            w,h,c=args
            nv=f'<p:nvSpPr><p:cNvPr id="{i}" name="Rectangle {i}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            return '<p:sp>'+nv+'<p:spPr>'+xfrm(x,y,w,h)+'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'+solid(c)+'<a:ln><a:noFill/></a:ln></p:spPr></p:sp>'
        s,size,c,bold=args
        width=min(W-x,font(size,bold).getlength(s)/4+18)
        nv=f'<p:nvSpPr><p:cNvPr id="{i}" name="{escape(s[:70],quote=True)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
        return ('<p:sp>'+nv+'<p:spPr>'+xfrm(x,y-2,width,size*1.45)+'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>'
              '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0"/><a:lstStyle/><a:p><a:r>'
              +f'<a:rPr lang="en-US" sz="{size*75}" b="{int(bold)}">'+solid(c)+'<a:latin typeface="Arial"/></a:rPr><a:t>'+escape(s)+'</a:t></a:r></a:p></p:txBody></p:sp>')
    clr='<p:clrMap accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" bg1="lt1" bg2="lt2" tx1="dk1" tx2="dk2" hlink="hlink" folHlink="folHlink"/>'
    colors=dict(dk1="132B40",lt1="FFFFFF",dk2="182D3C",lt2="F8FBFA",accent1="08736C",accent2="A46018",accent3="435D6A",accent4="D0DFE2",accent5="41978C",accent6="6C8FB5",hlink="08736C",folHlink="435D6A")
    ctheme="".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k,v in colors.items())
    ft=''.join('<a:'+k+'><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:'+k+'>' for k in ('majorFont','minorFont'))
    f='<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    fm='<a:fillStyleLst>'+3*f+'</a:fillStyleLst><a:lnStyleLst>'+3*('<a:ln w="9525">'+f+'</a:ln>')+'</a:lnStyleLst><a:effectStyleLst>'+3*'<a:effectStyle><a:effectLst/></a:effectStyle>'+'</a:effectStyleLst><a:bgFillStyleLst>'+3*f+'</a:bgFillStyleLst>'
    parts={
      '_rels/.rels':rel(('officeDocument','ppt/presentation.xml')),
      'ppt/presentation.xml':f'<p:presentation {decl}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>'+''.join(f'<p:sldId id="{255+i}" r:id="rId{i+1}"/>' for i in range(1,len(slides)+1))+f'</p:sldIdLst><p:sldSz cx="{W*9525}" cy="{H*9525}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
      'ppt/_rels/presentation.xml.rels':rel(('slideMaster','slideMasters/slideMaster1.xml'),*[('slide',f'slides/slide{i}.xml') for i in range(1,len(slides)+1)]),
      'ppt/slideMasters/slideMaster1.xml':f'<p:sldMaster {decl}><p:cSld><p:spTree>'+group+'</p:spTree></p:cSld>'+clr+'<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>',
      'ppt/slideMasters/_rels/slideMaster1.xml.rels':rel(('slideLayout','../slideLayouts/slideLayout1.xml'),('theme','../theme/theme1.xml')),
      'ppt/slideLayouts/slideLayout1.xml':f'<p:sldLayout {decl} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>'+group+'</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>',
      'ppt/slideLayouts/_rels/slideLayout1.xml.rels':rel(('slideMaster','../slideMasters/slideMaster1.xml')),
      'ppt/theme/theme1.xml':f'<a:theme xmlns:a="{a}" name="CampusFest"><a:themeElements><a:clrScheme name="CampusFest">{ctheme}</a:clrScheme><a:fontScheme name="Arial">{ft}</a:fontScheme><a:fmtScheme name="Clear">{fm}</a:fmtScheme></a:themeElements></a:theme>',
    }
    for j,sl in enumerate(slides,1):
        parts[f'ppt/slides/slide{j}.xml']=f'<p:sld {decl}><p:cSld><p:spTree>'+group+''.join(shape(i,el) for i,el in enumerate(sl,2))+'</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
        parts[f'ppt/slides/_rels/slide{j}.xml.rels']=rel(('slideLayout','../slideLayouts/slideLayout1.xml'))
    typ={'presentation':'presentation.main','slideMasters':'slideMaster','slideLayouts':'slideLayout','slides':'slide'}
    types='<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
    for part in parts:
        if not part.endswith('.xml'):continue
        key=part.split('/')[1].split('.')[0]
        mime='application/vnd.openxmlformats-officedocument.'+('theme+xml' if key=='theme' else 'presentationml.'+typ[key]+'+xml')
        types+=f'<Override PartName="/{part}" ContentType="{mime}"/>'
    parts['[Content_Types].xml']=f'<Types xmlns="{ns}package/2006/content-types">{types}</Types>'
    with ZipFile(EDIT/"CampusFest_Growth_Strategy.pptx",'w',ZIP_DEFLATED) as z:
        for name,xml in parts.items():
            ET.fromstring(xml);z.writestr(name,xml.encode("utf-8"))
def previews():
    for i,sl in enumerate(slides,1):
        im=Image.new("RGB",(W*2,H*2),"white");d=ImageDraw.Draw(im)
        for kind,x,y,*args in sl:
            if kind=="rect":
                w,h,c=args;d.rectangle((x*2,y*2,(x+w)*2-1,(y+h)*2-1),fill=c)
            else:
                s,size,c,b=args;f=font(size,b).font_variant(size=size*2)
                d.text((x*2,y*2),s,font=f,fill=c,anchor="lt")
        im.resize((W,H),Image.Resampling.LANCZOS).save(PREV/f"slide-{i}.png")
if __name__=="__main__":
    pdf();powerpoint();previews()
