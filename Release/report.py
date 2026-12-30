"""Regenerate the four-page print note. Needs ReportLab and Open Sans."""
import argparse
import os
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.utils import ImageReader
from PIL import Image

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('file')
args=parser.parse_args()
fonts=Path(os.getenv('OPEN_SANS','/usr/share/fonts/truetype/open-sans'))
for name,file in [('R','Regular'),('B','Bold'),('X','ExtraBold'),('M','Semibold')]:
    pdfmetrics.registerFont(TTFont(name,str(fonts/('OpenSans-'+file+'.ttf'))))
W,H=612,792
c=canvas.Canvas(args.file,pagesize=(W,H),invariant=1)
c.setTitle('AskInk | Which 32 pixels should we check?')
c.setAuthor('AskInk · December 2026 research note')
ink='#122f2b'; muted='#455c56'; light='#d3dbd5'; green='#00675a'; rust='#a03c1e'; white='#fffdf8'
def txt(x,y,value,font='R',size=10,color=ink,right=False):
    c.setFillColor(HexColor(color)); c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,H-y,str(value))
def box(x,y,w,h,color):
    c.setFillColor(HexColor(color)); c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def para(x,y,w,s,size=10.5,lead=15.5,color=ink,font='R'):
    for line in simpleSplit(s,font,size,w):
        txt(x,y,line,font,size,color); y+=lead
    return y
def rule(y):box(40,y,532,.65,light)
def page(i,section):
    box(0,0,W,H,white)
    box(40,26,7,15,green)
    txt(53,39,'AskInk', 'X',14)
    txt(122,39,section,'B',8.8,green)
    txt(572,39,'VESUVIUS   /   DEC 2026','B',8.5,muted,True)
    rule(53); rule(750)
    txt(40,769,'Progress Prize research note     /     Public data, CC BY-NC 4.0     /     Sources on page 4','M',8.3,muted)
    txt(572,769,f'{i}   /   4','B',9,ink,True)
def title(s):
    txt(40,97,s,'X',25)
def table(y,heads,rows,cols,high=(),rheight=24):
    for j,x in enumerate(cols):txt(x,y,heads[j],'B',8.6,muted,j>0)
    rule(y+8)
    for i,row in enumerate(rows):
        yy=y+(i+1)*rheight
        if i in high:box(40,yy-rheight+8,532,rheight,'#e1efe8')
        for j,x in enumerate(cols):txt(x,yy,row[j],'B' if i in high or j==0 else 'R',10.2,green if i in high else ink,j>0)
        rule(yy+8)
    return yy+8
def img(case,y,h=0,w=532,x=40):
    im=Image.open('figures/'+case+'.png')
    if not h:h=w*im.height/im.width
    c.drawImage(ImageReader(im),x,H-y-h,width=w,height=h)

def heading(y,t):
    txt(40,y,t,'B',14,green)
def text(y,t):
    return para(40,y,532,t,10.6,15.5)
def band(y,entries):
    box(40,y,532,67,'#e3eee8')
    for x,(a,b) in zip([53,232,402],entries):
        txt(x,y+30,a,'X',19,green)
        txt(x,y+50,b,'M',9.1)

page(1,'THE CONTRIBUTION')
title('Keep the answers you ask for')
text(125,'A reviewer marks one pixel. A common downsampling step then drops it. AskInk picks questions on the grid that Villa will retain, before the reviewer sees them. It never moves a decision after the fact.')
img('retention',160)
text(410,'On P.Herc. 841, both queues asked 32 questions. The old positions all disappeared at level 2. Planning for that level preserved 21 ink and 11 clear calls. Dots are enlarged for visibility. The detector is the same in all four panels.')
band(464,[('5 to 123','Positions retained at L2'),('123 / 128','Answers / questions'),('4 fields','3 closed scrolls')])
heading(563,'Why this matters')
text(586,'A person can now review a small set of detector locations and carry the answers into a multiscale label set without painting a single unverified neighbor. A separate preview adjusts the local ranking. Skips add no label. Trial and simulated answers cannot enter the manual export path.')
heading(655,'What the numbers establish')
text(677,'The comparison replays public labels, some model-assisted. The two plans ask different questions. The gain is retained supervision at the target resolution. It does not measure labor saved, recognition of new writing or improvement after training.')
c.showPage()

page(2,'FULL-FIELD COMPARISONS')
title('What changes on the ink map?')
para(40,121,532,'Both assisted maps use 32 reference queries on the level-2 grid. Display thresholds allow roughly 5% false calls per field, including boundary ties. Dark pixels are selected. Gray is excluded.',10,14)
for i,k in enumerate(['0841','0009b','w058','w060']):
    y=151+i*147
    img(k+'-grid',y,w=452,x=80)
    if i<3:rule(y+145)
c.showPage()

page(3,'EQUAL-BUDGET COMPARISON')
title('Retention has a tradeoff')
text(126,'We ran the proposed point importer and Villa’s existing OME-Zarr converter. A second reader checked every voxel in all six levels of 16 output volumes. Each level exactly matched the expected downsampling. The table counts supervised positions and average precision (AP).')
table(194,['Field','Marks at L2¹','Raw AP','Original','Aligned','Uncertainty²'],[
    ('P.Herc. 841','0 to 32','.6750','.7234','.7332','.7236'),
    ('P.Herc. 9B','0 to 32','.8178','.9118','.8477','.8753'),
    ('1447 turn 58','4 to 32','.7241','.7868','.7867','.7761'),
    ('1447 turn 60','1 to 27','.4796','.5663','.5423','.5602'),
    ('Total / mean','5 to 123','.6741','.7471','.7275','.7338')],[40,228,304,384,461,572],[4],rheight=25)
para(40,349,532,'¹ Original to aligned AskInk. Both have 123 usable responses. ² Uncertainty selects on the same aligned grid. Each field has equal weight. AP excludes every location in all four 32-question schedules. Propagation uses full-resolution coordinates. The level numbers concern storage.',9.4,13.5,muted)
heading(413,'Which option should a reviewer use?')
text(436,'For a full-resolution session, original AskInk led uncertainty by 1.19 AP points. Matching the number of usable answers still gave a 0.98-point lead in a separate check. Varying grid origin gave a positive mean margin in eight of nine settings on the same fields.')
text(501,'Choose the aligned grid when labels must survive at level 2. It improves on the untouched detector in all four fields, but aligned uncertainty has the higher mean AP. AskInk finds 30,922 more marked ink pixels at the same 5% background budget than aligned uncertainty. These are different metrics. The budget requires labels at evaluation time.')
heading(588,'What reaches the training pipeline?')
text(611,'On a blank volume with matching dimensions, Villa’s patch finder went from 5 to 113 candidate patches with the minimum coverage set to zero. At a 0.05 minimum it went from 0 to 29. This tests discovery with 21 × 64 × 64 windows. The patches overlap and their CT content was never evaluated.')
para(40,700,532,'Reproduce from followup/retention.csv, integration/native-results.txt, native_check.py and probe.py. See the release README for installation and the exact test environment.',9.2,13,muted)
c.showPage()

page(4,'LIMITS AND VERIFICATION')
title('Can a reviewer trust the answers?')
text(126,'That question is still open. AI calls based on detector images alone made both P.Herc. 1447 fields worse. In a photograph-only exercise on P.Herc. 343P, the consensus missed all three scorable ink points in one queue even as AP rose from .4693 to .5321. A better-looking ranking can hide bad labels.')
heading(209,'Small fields need a smaller correction')
text(231,'Two strong 2.4 µm maps lost accuracy under the original correction. We added an option that halves its radius and strength. On the three public inkbench validation panels below, eight reference questions improved the ensemble on each panel. Uncertainty won on average.')
table(297,['Validation panel','14-checkpoint map','Compact AskInk','Compact uncertainty'],[
    ('139 w016','.7567','.7924','.7840'),
    ('1667 w029','.8869','.8877','.9088'),
    ('814 46527','.8585','.8706','.8694'),
    ('Mean','.8340','.8502','.8541')],[40,264,407,572],[3],rheight=24)
para(40,424,532,'These are clipped 8-bit panels from training scrolls, limited to nonblack support on at least one detector. Two segments may overlap the earlier small-tile checks. See followup/PLAN.md and METHOD.md.',9.3,13.5,muted)
heading(476,'Try it in three minutes')
text(498,'Open AskInk.html locally. Judge the amber center using the registered infrared photo. Skip ambiguous points. Export before revealing any reference answers. Simulate answers to inspect the changes. Separate randomized forms are available for a timed human trial. No human trial or community adoption is claimed.')
heading(582,'Sources and scope')
para(40,603,532,'Vesuvius Challenge – CT Scans of Herculaneum Papyri, G. Angelotti et al. Masks and surfaces by the Challenge team and contributors. HTC682, Ink Depth. salasana7, Papyrus repair. Y. Nader et al., 1447 surfaces and v8-in. D. Russo, Reader and IR Truth. hera-user, Scroll Ink Brush. A. Clark, inkbench. See CREDITS.md for pinned sources, transformations and CC BY-NC 4.0 data terms.',9.7,14.5)
para(40,688,532,'Original code under MIT. OpenAI Codex assisted with design, software, analysis and writing. The importer is a proposed patch against Villa 521da2e. No organizer endorsement or upstream merge is implied.',9.5,14,muted)
c.showPage()
c.save()
