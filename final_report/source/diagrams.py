from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import fitz
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'assets'
pdfmetrics.registerFont(TTFont('TNR','/System/Library/Fonts/Supplemental/Times New Roman.ttf'))
pdfmetrics.registerFont(TTFont('TNRB','/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'))
navy=HexColor('#153b50');blue=HexColor('#eaf1f5');grey=HexColor('#57636c')
def box(c,x,y,w,h,title,lines=(),fill=blue):
 c.setStrokeColor(navy);c.setFillColor(fill);c.roundRect(x,y,w,h,5,fill=1,stroke=1)
 c.setFillColor(navy);c.setFont('TNRB',11);c.drawCentredString(x+w/2,y+h-17,title)
 c.setFont('TNR',9.5)
 for i,line in enumerate(lines): c.drawCentredString(x+w/2,y+h-32-i*12,line)
def arrow(c,x1,y1,x2,y2):
 import math
 c.setStrokeColor(navy);c.setLineWidth(1);c.line(x1,y1,x2,y2)
 a=math.atan2(y2-y1,x2-x1)
 for d in [-.45,.45]:c.line(x2,y2,x2-6*math.cos(a+d),y2-6*math.sin(a+d))
def start(n,h):return canvas.Canvas(str(out/(n+'.pdf')),pagesize=(540,h))
def end(c,n):
 c.save();p=fitz.open(out/(n+'.pdf'));p[0].get_pixmap(matrix=fitz.Matrix(3,3)).save(out/(n+'.png'))
c=start('architecture',365)
box(c,110,290,320,60,'React analyst / reviewer console',['Library · source viewer · Ask · graph · review'])
box(c,110,190,320,68,'FastAPI: authenticated, tenant-scoped API',['Shipping Vision service and typed contracts','Untrusted documents enter through guarded ingestion'])
arrow(c,270,290,270,258)
box(c,5,95,165,60,'Processing — O1',['OCR · layout · schemas','Generic fields · source evidence'])
box(c,188,95,165,60,'Retrieval / answers — O2–O3',['Structured + lexical/vector','Citations · clarification · fallback'])
box(c,370,95,165,60,'Graph / governance — O4–O5',['Evidence paths · review','Audit · versioned reports'])
for x in [87,270,452]:arrow(c,270,190,x,155)
box(c,5,5,255,53,'Local persistence and baseline',['Files / JSON · local hashing · local graph'])
box(c,280,5,255,53,'Optional verified profiles',['PostgreSQL · Redis · Qdrant · Neo4j · BGE'])
arrow(c,87,95,132,58);arrow(c,270,95,407,58);arrow(c,452,95,407,58)
end(c,'architecture')
c=start('data-model',310)
box(c,170,250,200,52,'Tenant → document version',['Stable IDs · source · processing state'])
box(c,5,157,160,62,'Page / OCR / region',['Page and word identifiers','Geometry and text'])
box(c,190,157,160,62,'Field / evidence chunk',['Raw and normalised value','Source and adapter identity'])
box(c,375,157,160,62,'Review event',['Original → correction','Actor · rationale · evidence'])
for x in [85,270,455]:arrow(c,270,250,x,219)
arrow(c,165,188,190,188);arrow(c,375,188,350,188)
box(c,5,52,160,62,'Question / answer',['Citation IDs','Support / clarification state'])
box(c,190,52,160,62,'Graph node / edge',['Entity identity and relation','Document provenance'])
box(c,375,52,160,62,'Narrative / report',['Source snapshot · version','Invalidated on source change'])
for x in [85,270,455]:arrow(c,270,157,x,114)
c.setFillColor(grey);c.setFont('TNR',10);c.drawCentredString(270,20,'Derived outputs retain tenant scope and resolve back to source evidence.')
end(c,'data-model')
c=start('pipeline',295)
for x,title,lines in [(5,'1. Ingest',['Validate file and scope','Create document / job']), (190,'2. Understand',['OCR + layout','Schema / generic fields']), (375,'3. Publish evidence',['Persist pages and chunks','Index with model identity'])]:box(c,x,212,160,65,title,lines)
arrow(c,165,245,190,245);arrow(c,350,245,375,245)
box(c,375,100,160,65,'4. Query / inspect',['Retrieve + cite or clarify','Graph with source paths'])
arrow(c,455,212,455,165)
box(c,190,100,160,65,'5. Human review',['Evidence-backed correction','Role checks + audit'])
arrow(c,375,132,350,132)
box(c,5,100,160,65,'6. Versioned output',['Reviewed calculations','Reports and source lineage'])
arrow(c,190,132,165,132)
box(c,100,10,340,54,'Failure or uncertainty stays visible',['Record failed stage · retain usable evidence · authorised retry'])
arrow(c,270,212,270,165);arrow(c,270,100,270,64)
end(c,'pipeline')
c=start('glance',425)
rows=[('PROBLEM / USERS','Analysts must find reliable facts in mixed enterprise documents.'),('INPUTS','Text files, scanned pages and supported document images.'),('UNDERSTANDING','OCR + layout → typed/generic fields with page and word evidence.'),('KNOWLEDGE','Scoped structured/vector retrieval + evidence-linked graph paths.'),('DELIVERY','React + FastAPI: cited answers, human review and versioned reports.')]
for i,(t,line) in enumerate(rows):
 y=350-i*65;box(c,10,y,520,50,t,[line]);
 if i<4:arrow(c,270,y,270,y-15)
box(c,10,5,165,65,'3/3 documents',['Ingested in text evaluation','Bounded sample'])
box(c,188,5,165,65,'9/9 expected fields',['Matched by harness','Normalised containment'])
box(c,370,5,160,65,'5/5 answerable prompts',['Expected fragment + citation','Not general accuracy'])
end(c,'glance')
