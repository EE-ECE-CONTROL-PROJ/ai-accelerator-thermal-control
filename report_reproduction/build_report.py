# Report builder.  Vector PDF with explicit page layout and source-derived charts.
import argparse,os,sys,math,json,csv,pathlib
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, Color, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER,TA_LEFT
from xml.sax.saxutils import escape

ROOT=pathlib.Path(__file__).resolve().parent
REPO=ROOT.parent
parser=argparse.ArgumentParser(description="Render the 21-page submission report from full simulation logs.")
parser.add_argument("--data",type=pathlib.Path,default=ROOT/"results"/"experiment_data.json")
parser.add_argument("--output",type=pathlib.Path,default=ROOT/"results"/"AI_Accelerator_Thermal_Control_Research_Report.pdf")
parser.add_argument("--roster",type=pathlib.Path,help="Optional PRIVATE JSON map from first name to student ID.")
args=parser.parse_args()
OUT=args.output
TEAM_NAMES=["Sharbel","Wasem","Ewan","Rawi","Emad","Sami"]
roster=json.loads(args.roster.read_text(encoding="utf-8")) if args.roster else {}
if not isinstance(roster,dict) or set(roster)-set(TEAM_NAMES):
    parser.error("Roster must be a JSON object keyed by team first names.")
TEAM_ROWS=[(name,escape(str(roster.get(name,"Withheld")))) for name in TEAM_NAMES]
OUT.parent.mkdir(parents=True,exist_ok=True)
D=json.loads(args.data.read_text(encoding='utf-8'))
if D.get('trace_resolution')!='full' or 'long_protection' not in D:
    parser.error('Run run_experiments and long_protection to generate the full traces first.')
def readcsv(p):return list(csv.DictReader((REPO/p).open(encoding='utf-8-sig',newline='')))
B=D['benchmark']; R=readcsv('role6_validation/results/reliability.csv'); N=readcsv('role6_validation/results/robustness_noise.csv')
RETUNE=readcsv('role2_classical_control/results/retune_noise.csv')
AB=D['ablation']; NS=D['noise_s4']; TR=D['traces']
for key in ('benchmark_rows_matched','noise_rows_matched','pi_fault_runs_matched'):assert D['checks'][key]>0
# Arial/Cambria reproduce the submission's typography on Windows. DejaVu
# is a portable substitute for environments without the Windows fonts.
windows=pathlib.Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
dejavu=pathlib.Path(os.environ.get("REPORT_FONT_DIR","/usr/share/fonts/truetype/dejavu"))
if (windows/"arial.ttf").is_file():
    FONTS=windows
    fontfiles={"A":"arial.ttf","AB":"arialbd.ttf","AI":"ariali.ttf","ABI":"arialbi.ttf","Con":"consola.ttf"}
else:
    FONTS=dejavu
    fontfiles={"A":"DejaVuSans.ttf","AB":"DejaVuSans-Bold.ttf","AI":"DejaVuSans-Oblique.ttf","ABI":"DejaVuSans-BoldOblique.ttf","Con":"DejaVuSansMono.ttf"}
for name,file in fontfiles.items():
    if not (FONTS/file).is_file():
        raise SystemExit(f"Missing font {FONTS/file}; install DejaVu fonts or set REPORT_FONT_DIR.")
    pdfmetrics.registerFont(TTFont(name,str(FONTS/file)))
pdfmetrics.registerFontFamily('A',normal='A',bold='AB',italic='AI',boldItalic='ABI')
try:
    pdfmetrics.registerFont(TTFont('M',str(FONTS/'cambria.ttc'),subfontIndex=0))
except Exception:
    pdfmetrics.registerFont(TTFont('M',str(FONTS/('arial.ttf' if FONTS==windows else 'DejaVuSerif.ttf'))))
pdfmetrics.registerFontFamily('M',normal='M',bold='M',italic='M',boldItalic='M')
W,H=A4; ML=43; MR=43; BW=W-ML-MR
NAVY=HexColor('#152d46'); TEAL=HexColor('#008585'); INK=HexColor('#243443'); GRAY=HexColor('#556675')
LIGHT=HexColor('#edf4f6'); LINE=HexColor('#c9d6dc'); PALE=HexColor('#f5f8fa'); AMBER=HexColor('#973c18')
COL={'Threshold':'#e18b2c','P':'#8b61a8','PI':'#087f70','StateFB':'#2464ad','PI+LPF':'#d14d78','Die-only ablation':'#c65634',
     'True':'#243443','Estimated':'#2464ad','Ref':'#697d87'}
c=canvas.Canvas(str(OUT),pagesize=A4,pageCompression=1)
c.setTitle('Adaptive AI-Accelerator Power and Thermal Management with Fault Detection')
c.setAuthor('Tel Aviv University - Control Theory project team')
c.setSubject('Tel Aviv University - Introduction to Control Theory - Semester A 2026-27')
PAGE=0; Y=0; layouts=[]
def sty(name='body',size=10.3,leading=None,color=INK,font='A',align=TA_LEFT):
    return ParagraphStyle(name,fontName=font,fontSize=size*(1.0 if FONTS==windows else .94),leading=leading or size*1.38,textColor=color,spaceAfter=0,alignment=align,allowWidows=0,allowOrphans=0)
def p_obj(text,style=None):return Paragraph(text,style or sty())
def measure(text,width=BW,style=None):
    q=p_obj(text,style);return q,q.wrap(width,1000)[1]
def p(text,size=10.5,leading=None,gap=6,color=INK,font='A',align=TA_LEFT,x=None,w=None):
    global Y
    x=ML if x is None else x;w=BW if w is None else w
    q,h=measure(text,w,sty(size=size,leading=leading,color=color,font=font,align=align))
    q.drawOn(c,x,Y-h);Y-=h+gap
    return h
def sub(text):
    global Y
    Y-=2;p(text,size=13.4,font='AB',color=NAVY,gap=5)
def eq(text,size=13.0,gap=8):
    p(text,size=size,leading=size*1.35,font='M',align=TA_CENTER,gap=gap,color=NAVY)
def frac(prefix,num,den,suffix='',size=14):
    global Y
    # Fraction with stacked numerator and denominator, subscript/superscript rendered.
    st=sty(size=size,leading=size*1.15,font='M',color=NAVY,align=TA_CENTER)
    seg=[]
    for s in (prefix,num,den,suffix):
        if s:
            q=p_obj(s,st); minw=q.minWidth(); q.wrap(BW,100)
            # approximate actual max width (no forced breaks)
            plain=__import__('re').sub('<[^>]+>','',s)
            wid=pdfmetrics.stringWidth(plain,'M',size)+10
            seg.append((q,min(BW,wid)))
        else:seg.append((None,0))
    a,nn,dd,b=seg;wid=max(nn[1],dd[1])+10
    total=a[1]+wid+b[1]+12
    if total>BW:raise ValueError('fraction too wide')
    x=ML+(BW-total)/2
    for q,w,yy in [(a[0],a[1],Y-21),(b[0],b[1],Y-21)]:
        pass
    if a[0]:a[0].wrap(a[1],50);a[0].drawOn(c,x,Y-22)
    x+=a[1]+6
    nn[0].wrap(wid,50);dd[0].wrap(wid,50)
    nn[0].drawOn(c,x,Y-14);c.setStrokeColor(NAVY);c.setLineWidth(.7);c.line(x,Y-17,x+wid,Y-17);dd[0].drawOn(c,x,Y-34)
    if b[0]:b[0].wrap(b[1],50);b[0].drawOn(c,x+wid+6,Y-22)
    Y-=44
def caption(text):
    p(text,size=8.8,leading=11.6,gap=8,color=GRAY,font='AI')
def note(title,text,accent=TEAL):
    global Y
    q,h=measure('<b>'+title+'</b> '+text,BW-26,sty(size=10.1,leading=13.7))
    height=h+16;c.setFillColor(LIGHT if accent==TEAL else HexColor('#fff4e9'));c.roundRect(ML,Y-height,BW,height,5,fill=1,stroke=0)
    c.setFillColor(accent);c.rect(ML,Y-height,3,height,fill=1,stroke=0);q.drawOn(c,ML+12,Y-height+8);Y-=height+9
def table(headers,rows,widths=None,font=9.0,first_bold=True,gap=8,aligns=None):
    global Y
    widths=widths or [BW/len(headers)]*len(headers)
    assert abs(sum(widths)-BW)<1.0,(sum(widths),BW)
    def cell(v,hd,i):
        txt=str(v)
        return p_obj(txt,sty(size=font if not hd else font-.1,leading=(font+2.5),color=white if hd else INK,font='AB' if hd or (first_bold and i==0) else 'A',align=TA_LEFT))
    data=[[cell(h,True,i) for i,h in enumerate(headers)]]+[[cell(v,False,i) for i,v in enumerate(r)] for r in rows]
    t=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'MIDDLE'),
      ('ROWBACKGROUNDS',(0,1),(-1,-1),[white,PALE]),('LINEBELOW',(0,0),(-1,0),.7,NAVY),
      ('LINEBELOW',(0,-1),(-1,-1),.75,LINE),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),5),
      ('TOPPADDING',(0,0),(-1,-1),4.5),('BOTTOMPADDING',(0,0),(-1,-1),4.5)]))
    tw,th=t.wrapOn(c,BW,1000);t.drawOn(c,ML,Y-th);Y-=th+gap
def start(title,kicker=''):
    global PAGE,Y
    PAGE+=1
    c.setFillColor(NAVY);c.rect(0,H-10,W,10,fill=1,stroke=0)
    c.setFillColor(GRAY);c.setFont('AB',8.1);c.drawString(ML,H-30,'TEL AVIV UNIVERSITY  |  INTRODUCTION TO CONTROL THEORY')
    c.setFillColor(TEAL);c.rect(ML,H-39,31,2.3,fill=1,stroke=0)
    Y=H-54
    if kicker:p(kicker.upper(),size=9.1,font='AB',color=TEAL,gap=6)
    p(title,size=22.5,leading=26.5,font='AB',color=NAVY,gap=8)
def end():
    global Y
    print(f'Layout page {PAGE}: bottom {Y:.1f}',flush=True)
    if Y<48:raise RuntimeError(f'Page {PAGE} overflow: bottom {Y:.1f}')
    layouts.append((PAGE,round(Y,1)))
    c.setStrokeColor(LINE);c.setLineWidth(.6);c.line(ML,37,W-MR,37)
    c.setFont('A',7.8);c.setFillColor(GRAY);c.drawString(ML,24,'Adaptive AI-Accelerator Power & Thermal Management  |  Simulation study')
    c.setFont('AB',8.3);c.drawRightString(W-MR,24,str(PAGE))
    c.showPage()
def tfmt(v,n=3):
    if v is None: return '—'
    v=float(v)
    return '—' if not math.isfinite(v) else (f'{0 if abs(v)<.5*10**(-n) else v:.{n}f}')
def by(sc,name):return next(r for r in B if r['scenario']==sc and r['controller']==name)
def ab(sc):return next(r for r in AB if r['scenario']==sc)
def noise(sc,level,name):
    return next(r for r in N if r['scenario']==sc and float(r['noise_std_K'])==level and r['controller']==name)
def tx(canvas,x,y,t,font='A',size=9,col=INK,center=False):
    canvas.setFillColor(col);canvas.setFont(font,size);(canvas.drawCentredString if center else canvas.drawString)(x,y,t)
def arrow(x1,y1,x2,y2,col=GRAY,dash=None):
    c.setStrokeColor(col);c.setFillColor(col);c.setLineWidth(1.05)
    if dash:c.setDash(dash)
    c.line(x1,y1,x2,y2);c.setDash()
    a=math.atan2(y2-y1,x2-x1);l=5
    path=c.beginPath();path.moveTo(x2,y2);path.lineTo(x2-l*math.cos(a-.48),y2-l*math.sin(a-.48));path.lineTo(x2-l*math.cos(a+.48),y2-l*math.sin(a+.48));path.close();c.drawPath(path,fill=1,stroke=0)
def box(x,y,w,h,label,subtext='',accent=TEAL,fill=LIGHT):
    c.setFillColor(fill);c.setStrokeColor(accent);c.setLineWidth(.8);c.roundRect(x,y,w,h,5,fill=1,stroke=1)
    tx(c,x+w/2,y+h/2+(2 if subtext else -3),label,'AB',9.1,NAVY,True)
    if subtext:tx(c,x+w/2,y+h/2-11,subtext,'A',7.6,GRAY,True)
def legend(items,y):
    x=ML
    for name,col in items:
        c.setStrokeColor(HexColor(col));c.setLineWidth(2);c.line(x,y+2,x+14,y+2)
        tx(c,x+18,y-1,name,'A',8.0,INK)
        x+=22+pdfmetrics.stringWidth(name,'A',8.0)+12
def rawplot(x,top,w,h,title,series,xlim=None,ylim=None,xlabel='Time (s)',ylabel='',ref=None,events=(),xticks=None,yticks=None,log_y=False):
    """series = (label, xs, ys, color, width, optional dash).
    Layout reserves predictable margins; line paths are clipped to plotting area."""
    c.setFillColor(NAVY);c.setFont('AB',10.0);c.drawString(x,top-10,title)
    left=x+37;right=x+w-8;bottom=top-h+27;upper=top-23
    if xlim is None:xlim=(min(min(s[1]) for s in series),max(max(s[1]) for s in series))
    if ylim is None:
        vals=[v for s in series for xx,v in zip(s[1],s[2]) if xlim[0]<=xx<=xlim[1] and math.isfinite(v)]
        mn,mx=min(vals),max(vals);pad=max((mx-mn)*.08,.01);ylim=(mn-pad,mx+pad)
    xmin,xmax=xlim;ymin,ymax=ylim
    if log_y:
        assert ymin>0
        lo,hi=math.log10(ymin),math.log10(ymax)
        ymap=lambda y:bottom+(math.log10(max(y,ymin*1e-5))-lo)/(hi-lo)*(upper-bottom)
    else:ymap=lambda y:bottom+(y-ymin)/(ymax-ymin)*(upper-bottom)
    xmap=lambda v:left+(v-xmin)/(xmax-xmin)*(right-left)
    c.setFillColor(white);c.rect(left,bottom,right-left,upper-bottom,fill=1,stroke=0)
    if yticks is None:yticks=np.geomspace(ymin,ymax,5) if log_y else np.linspace(ymin,ymax,5)
    if xticks is None:xticks=np.linspace(xmin,xmax,5)
    c.setLineWidth(.45);c.setStrokeColor(HexColor('#dce6eb'))
    for yy in yticks:
        y=ymap(yy);c.line(left,y,right,y);c.setFillColor(GRAY);c.setFont('A',7.5)
        val=(f'{yy:.0e}' if log_y else f'{yy:.2f}'.rstrip('0').rstrip('.'))
        if val=='-0':val='0'
        c.drawRightString(left-4,y-2.3,val)
    for xx in xticks:
        xp=xmap(xx);c.setStrokeColor(HexColor('#e0e8ed'));c.line(xp,bottom,xp,upper);c.setFillColor(GRAY);c.setFont('A',7.5)
        c.drawCentredString(xp,bottom-11,f'{xx:.1f}'.rstrip('0').rstrip('.') if abs(xx)<10 else f'{xx:.0f}')
    c.setStrokeColor(LINE);c.rect(left,bottom,right-left,upper-bottom,fill=0,stroke=1)
    path=c.beginPath();path.rect(left,bottom,right-left,upper-bottom);c.saveState();c.clipPath(path,stroke=0,fill=0)
    if ref is not None:
        c.setDash(4,3);c.setStrokeColor(HexColor('#617986'));c.setLineWidth(.9);c.line(left,ymap(ref),right,ymap(ref));c.setDash()
    for ev in events:
        xv=xmap(ev);c.setDash(3,3);c.setStrokeColor(HexColor('#9c7756'));c.setLineWidth(.8);c.line(xv,bottom,xv,upper);c.setDash()
    for label,xs,ys,col,lw,*rest in series:
        xs=np.asarray(xs,float);ys=np.asarray(ys,float)
        sel=np.flatnonzero((xs>=xmin)&(xs<=xmax)&np.isfinite(ys))
        if not len(sel):continue
        # Preserve all samples for threshold/short event windows; decimate very long smooth traces.
        stride=max(1,len(sel)//2600);inds=sel[::stride]
        if inds[-1]!=sel[-1]:inds=np.r_[inds,sel[-1]]
        c.setStrokeColor(HexColor(col));c.setLineWidth(lw);c.setLineJoin(1);c.setLineCap(1)
        if rest and rest[0]:c.setDash(rest[0])
        tr=c.beginPath();tr.moveTo(xmap(xs[inds[0]]),ymap(ys[inds[0]]))
        for i in inds[1:]:tr.lineTo(xmap(xs[i]),ymap(ys[i]))
        c.drawPath(tr,stroke=1,fill=0);c.setDash()
    c.restoreState()
    c.setFillColor(GRAY);c.setFont('A',7.7);c.drawCentredString((left+right)/2,bottom-23,xlabel)
    if ylabel:
        c.saveState();c.translate(x+7,(bottom+upper)/2);c.rotate(90);c.drawCentredString(0,0,ylabel);c.restoreState()
def plot(title,series,h=174,**kw):
    global Y
    rawplot(ML,Y,BW,h,title,series,**kw);Y-=h+5
def two_plots(left,right,h=162):
    global Y
    w=(BW-18)/2
    rawplot(ML,Y,w,h,**left);rawplot(ML+w+18,Y,w,h,**right);Y-=h+6
def trace(key,field,label=None,col=None,lw=1.2,dash=None):
    d=TR[key];name=label or key;return (name,d['t'],d[field],col or COL.get(name,'#2464ad'),lw,dash)
def legend_block(items):
    global Y
    legend(items,Y-5);Y-=18
def matrix(A,label,x,y_top,row_h=17,col_w=66):
    nr=len(A);nc=len(A[0]);c.setFont('M',13);c.setFillColor(NAVY);c.drawRightString(x-7,y_top-nr*row_h/2+3,label)
    l=x;r=x+nc*col_w;top=y_top+3;bottom=y_top-nr*row_h+3
    c.setStrokeColor(NAVY);c.setLineWidth(.85)
    c.line(l+5,top,l,top);c.line(l,top,l,bottom);c.line(l,bottom,l+5,bottom)
    c.line(r-5,top,r,top);c.line(r,top,r,bottom);c.line(r,bottom,r-5,bottom)
    c.setFont('M',12)
    for i,row in enumerate(A):
        for j,v in enumerate(row):c.drawCentredString(x+(j+.5)*col_w,y_top-(i+1)*row_h+5,str(v))

# Page content lives in the separate file for easy maintenance.
exec((ROOT/'report_pages.py').read_text(encoding='utf-8'),globals())
if PAGE != 21: raise RuntimeError(f'Expected 21 pages, got {PAGE}')
c.save()
print('PDF',OUT,'pages',PAGE,'bottom positions',layouts)
