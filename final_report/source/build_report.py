import sys,re,hashlib,csv,shutil,json
from pathlib import Path
sys.path.insert(0,'/private/tmp/documind-report-libs')
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_BREAK
from docx.enum.section import WD_SECTION_START
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from PIL import Image
from content import pages as original_pages
from copy import deepcopy
pages=deepcopy(original_pages[:38])
from reference_appendices import appendices
pages.extend(deepcopy(appendices))
refmap={'A':'A','B':'A','C':'A','D':'A','E':'B','F':'C','G':'C','H':'C','I':'B'}
# Sequential captions and references, matching the reference report.
caption_map={'Table P.1':'Table 1','Table P.2':'Table 2'}
nt,nf=2,0
for pg in pages:
 for b in pg:
  if b[0] in ('table','fig'):
   if b[0]=='table':nt+=1;new='Table '+str(nt);old=re.match(r'Table [A-Z0-9]+\.\d+',b[1]).group()
   else:nf+=1;new='Figure '+str(nf);old=re.match(r'Figure [A-Z0-9]+\.\d+',b[2]).group()
   caption_map[old]=new
def rewrite(t):
 t=t.replace('Appendices A–I','Appendices A–C').replace('Figures 5.1–5.4','Figures 3–6')
 t=re.sub(r'Appendix ([A-I])\b',lambda m:'Appendix '+refmap[m[1]],t)
 return re.sub(r'(?:Table|Figure) [A-Z0-9]+\.\d+',lambda m:caption_map.get(m[0],m[0]),t)
def transform(x):
 if isinstance(x,str):return rewrite(x)
 if isinstance(x,list):return [transform(y) for y in x]
 if isinstance(x,tuple):return tuple(transform(y) for y in x)
 return x
pages=transform(pages)
for pg in pages:
 for j,b in enumerate(pg):
  if b[0]=='p' and b[1].startswith('A pilot should measure infrastructure'):
   pg[j]=('p','A pilot should measure infrastructure and review cost per accepted document. No cost estimate is claimed without deployment and labour records.')
  if b[0]=='p' and b[1].startswith('Progress through authorised labelled data'):
   pg[j]=('p','Deployment requires authorised labelled data, matched profile evaluation, a user pilot and recovery tests. Set acceptance limits for task success, severe errors, source resolution, review effort and cost (Appendix B).')

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'final_report';AS=OUT/'assets'
TITLE='Grounded, Governable Multimodal (Vision-Language) Understanding for Enterprise Documents'
NAME='Y23_CSE_107_DocuMindAI_FinalReport'
D=Document();S=D.sections[0]
S.page_height=Mm(297);S.page_width=Mm(210);S.left_margin=Mm(38);S.right_margin=S.top_margin=S.bottom_margin=Mm(25);S.header_distance=S.footer_distance=Mm(12.5)
styles=D.styles
for name in ['Normal','Body Text']:
 s=styles[name];s.font.name='Liberation Serif';s.font.size=Pt(12)
 s.paragraph_format.line_spacing=1.5;s.paragraph_format.space_before=Pt(0);s.paragraph_format.space_after=Pt(6)
 s.paragraph_format.widow_control=True
 s.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
for name,size,bold,italic,before,after in [('Heading 1',16,True,False,0,12),('Heading 2',14,True,False,12,6),('Heading 3',12,True,False,9,4)]:
 s=styles[name];s.font.name='Liberation Serif';s.font.size=Pt(size);s.font.bold=bold;s.font.italic=italic;s.font.color.rgb=RGBColor.from_string('17365D' if name=='Heading 1' else '2F5496')
 s.paragraph_format.line_spacing=1.5 if name=='Heading 1' else 1.15;s.paragraph_format.space_before=Pt(before);s.paragraph_format.space_after=Pt(after);s.paragraph_format.keep_with_next=True;s.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER if name=='Heading 1' else WD_ALIGN_PARAGRAPH.LEFT
for name,size in [('Capstone Caption',10),('Capstone Table',10),('Capstone Code',9),('Capstone Note',10),('Capstone Index',10),('Capstone Front',12)]:
 if name not in styles:styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
 s=styles[name];s.font.name='Courier New' if name=='Capstone Code' else 'Liberation Serif';s.font.size=Pt(size)
 s.paragraph_format.line_spacing=1.0 if name!='Capstone Table' else 1.15;s.paragraph_format.space_after=Pt(5);s.paragraph_format.space_before=Pt(0)
 s.paragraph_format.widow_control=True
styles['Capstone Note'].font.italic=True
styles['Capstone Caption'].paragraph_format.keep_with_next=False
styles['Capstone Front'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
for i in range(1,4):
 name='TOC '+str(i)
 if name not in styles:styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
 s=styles[name];s.font.name='Liberation Serif';s.font.size=Pt(10);s.paragraph_format.line_spacing=1;s.paragraph_format.space_after=Pt(5)
# Remove inherited theme fonts so heading and caption fonts remain Times New Roman.
for st in styles:
 if st.type==WD_STYLE_TYPE.PARAGRAPH and st.font.name:
  rf=st.element.get_or_add_rPr().rFonts
  if rf is not None:
   for k in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
    rf.attrib.pop(qn('w:'+k),None)
# Automatic multilevel chapter / section numbering.
numroot=D.part.numbering_part.element
ab=OxmlElement('w:abstractNum');ab.set(qn('w:abstractNumId'),'42')
ml=OxmlElement('w:multiLevelType');ml.set(qn('w:val'),'multilevel');ab.append(ml)
for level,text in [(0,'CHAPTER %1 —'),(1,'%1.%2'),(2,'%1.%2.%3')]:
 lv=OxmlElement('w:lvl');lv.set(qn('w:ilvl'),str(level))
 for tag,val in [('start','1'),('numFmt','decimal'),('lvlText',text),('lvlJc','left'),('suff','space')]:
  e=OxmlElement('w:'+tag);e.set(qn('w:val'),val);lv.append(e)
 if level:
  e=OxmlElement('w:lvlRestart');e.set(qn('w:val'),str(level));lv.append(e)
 ab.append(lv)
numroot.append(ab);num=OxmlElement('w:num');num.set(qn('w:numId'),'42');e=OxmlElement('w:abstractNumId');e.set(qn('w:val'),'42');num.append(e);numroot.append(num)
def number(p,level):
 pr=p._p.get_or_add_pPr();np=OxmlElement('w:numPr')
 for tag,v in [('ilvl',str(level)),('numId','42')]:
  e=OxmlElement('w:'+tag);e.set(qn('w:val'),v);np.append(e)
 pr.append(np)
def field(p,code,result=''):
 r=OxmlElement('w:r');b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'begin');r.append(b);p._p.append(r)
 r=OxmlElement('w:r');t=OxmlElement('w:instrText');t.set(qn('xml:space'),'preserve');t.text=' '+code+' ';r.append(t);p._p.append(r)
 r=OxmlElement('w:r');b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'separate');r.append(b);p._p.append(r)
 p.add_run(str(result))
 r=OxmlElement('w:r');b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'end');r.append(b);p._p.append(r)
def bookmark(p,name):
 global bid
 bid+=1;s=OxmlElement('w:bookmarkStart');s.set(qn('w:id'),str(bid));s.set(qn('w:name'),name)
 p._p.insert(1 if p._p.pPr is not None else 0,s);e=OxmlElement('w:bookmarkEnd');e.set(qn('w:id'),str(bid));p._p.append(e)
bid=0;entries=[];figs=[];tables=[];logical=''
def hyperlink(p,text,url=None,bm=None):
 h=OxmlElement('w:hyperlink')
 if bm:h.set(qn('w:anchor'),bm)
 if url:
  from docx.opc.constants import RELATIONSHIP_TYPE as RT
  h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
 r=OxmlElement('w:r');rp=OxmlElement('w:rPr')
 font=OxmlElement('w:rFonts');font.set(qn('w:ascii'),'Liberation Serif');font.set(qn('w:hAnsi'),'Liberation Serif');rp.append(font)
 r.append(rp);t=OxmlElement('w:t');t.text=text;r.append(t);h.append(r);p._p.append(h)
def ptext(t,style=None):
 t=re.sub(r'(?:Table|Figure) [A-Z0-9]+\.\d+',lambda m:caption_map.get(m[0],m[0]),t)
 p=D.add_paragraph(style=style)
 for i,line in enumerate(t.split('\n')):
  if i:p.add_run().add_break()
  cursor=0
  for m in re.finditer(r'https?://[^ ]+',line):
   url=m.group().rstrip('.');p.add_run(line[cursor:m.start()]);hyperlink(p,url,url=url);cursor=m.start()+len(url)
  p.add_run(line[cursor:])
 return p
def title(t,bookmark_name=None):
 p=ptext(t,'Heading 1');name=bookmark_name or 'h'+str(len(entries));bookmark(p,name);entries.append((t.replace('\n',' '),name,logical));return p
def caption(t,kind):
 t=rewrite(t)
 t=re.sub(r'^(Table|Figure) (\d+) ',r'\1 \2. ',t)
 p=ptext(t,'Capstone Caption');name=kind+str(len(figs) if kind=='fig' else len(tables));bookmark(p,name)
 # The field-backed lists use the caption bookmarks, retaining full editable captions.
 (figs if kind=='fig' else tables).append((t.split(' Source:')[0],name,logical));return p
def table(cap,heads,rows,widths=None):
 widths=widths or [100/len(heads)]*len(heads)
 t=D.add_table(rows=1,cols=len(heads));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 for i,col in enumerate(t.columns):col.width=Mm(147*widths[i]/100)
 for ri,data in enumerate([heads]+rows):
  cells=t.rows[0].cells if ri==0 else t.add_row().cells
  trpr=t.rows[ri]._tr.get_or_add_trPr();el=OxmlElement('w:cantSplit');trpr.append(el)
  if ri==0:el=OxmlElement('w:tblHeader');trpr.append(el)
  if ri>0 and any('Signature' in str(h) for h in heads):
   el=OxmlElement('w:trHeight');el.set(qn('w:val'),'510');el.set(qn('w:hRule'),'atLeast');trpr.append(el)
  for i,(c,txt) in enumerate(zip(cells,data)):
   c.width=Mm(147*widths[i]/100);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   pr=c._tc.get_or_add_tcPr();mar=OxmlElement('w:tcMar')
   for side,value in [('top','65'),('bottom','65'),('left','70'),('right','70')]:
    el=OxmlElement('w:'+side);el.set(qn('w:w'),value);el.set(qn('w:type'),'dxa');mar.append(el)
   pr.append(mar)
   borders=OxmlElement('w:tcBorders')
   for side in ['top','left','bottom','right']:
    el=OxmlElement('w:'+side);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'B8C2CA');borders.append(el)
   pr.append(borders)
   if ri==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E9EFF4');pr.append(sh)
   p=c.paragraphs[0];p.style=styles['Capstone Table'];p.paragraph_format.space_after=Pt(0)
   for j,line in enumerate(str(txt).split('\n')):
    if j:p.add_run().add_break()
    r=p.add_run(line);r.bold=ri==0
 if cap:caption(cap,'tab')
 return t
def picture(path,cap,height):
 fp=AS/path
 if not fp.exists():
  fp=ROOT/'docs/screenshots'/path
  shutil.copy2(fp,AS/path)
 im=Image.open(fp);w,h=im.size;wm=min(147,height*w/h);hm=wm*h/w
 p=D.add_paragraph();p.paragraph_format.space_after=Pt(4);p.paragraph_format.line_spacing=1;p.paragraph_format.keep_with_next=True;p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.add_run().add_picture(str(fp),width=Mm(wm),height=Mm(hm))
 caption(cap,'fig');return p
def newpage():
 # Page break sits on the next meaningful paragraph, never repeated blank spacing.
 global nextbreak
 nextbreak=True
nextbreak=False
def apply_break(start):
 global nextbreak
 if nextbreak:
  for el in list(D._element.body)[start:]:
   if el.tag==qn('w:p'):
    from docx.text.paragraph import Paragraph
    Paragraph(el,D).paragraph_format.page_break_before=True;break
  nextbreak=False
def front(t,size=12,bold=False,after=9,before=0,color=None):
 p=ptext(t,'Capstone Front');p.paragraph_format.space_after=Pt(after);p.paragraph_format.space_before=Pt(before)
 for r in p.runs:r.font.size=Pt(size);r.bold=bold;r.font.color.rgb=RGBColor.from_string(color) if color else RGBColor(0,0,0)
 return p
# Front matter follows the supplied final.pdf, pages 1–9, with DocuMind facts.
def section(fmt,start):
 s=D.add_section(WD_SECTION_START.NEW_PAGE);s.header.is_linked_to_previous=False;s.footer.is_linked_to_previous=False
 pg=OxmlElement('w:pgNumType');pg.set(qn('w:fmt'),fmt);pg.set(qn('w:start'),str(start));s._sectPr.append(pg)
 p=s.header.paragraphs[0];p.text='';p.style=styles['Capstone Note'];p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(0)
 for r in p.runs:r.font.size=Pt(7.5);r.font.italic=False
 p=s.footer.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.RIGHT;p.add_run('Page ');field(p,'PAGE','1');
 for r in p.runs:r.font.name='Liberation Serif';r.font.size=Pt(10)
 return s

def ft(t):
 p=title(t);p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(20)
 for r in p.runs:r.font.color.rgb=RGBColor.from_string('17365D')
 return p
def fp(n,t=None):
 global logical
 newpage();start=len(D._element.body)-1;logical=str(n)
 if t:
  q=ft(t)
  if n in (7,8):q.paragraph_format.space_after=Pt(12)
 else:D.add_paragraph().paragraph_format.space_after=Pt(0)
 apply_break(start)
def logo(width):
 p=D.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(9)
 p.add_run().add_picture(str(AS/'kl-logo.jpeg'),width=Mm(width))
def institution():
 front('KONERU LAKSHMAIAH EDUCATION FOUNDATION',12,True,3,color='17365D')
 front('(DEEMED TO BE UNIVERSITY)',12,True,3,color='17365D')
 front('DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING',12,True,9,color='17365D')
students=[('M. Kumara Swamy','2300031747'),('V. Akhil Kumar','2300031421'),('A. Naga Sai Chaitanya','2300031057')]
logo(62.18);institution()
front('FINAL PROJECT REPORT',16,True,5,color='17365D')
front('CLUSTER A – SOFTWARE SYSTEMS ENGINEERING',11,True,24,color='17365D')
front('GROUNDED, GOVERNABLE MULTIMODAL\n(VISION-LANGUAGE) UNDERSTANDING\nFOR ENTERPRISE DOCUMENTS',16,True,34,color='17365D')
front('Submitted by',12,True,12)
for name,uid in students:front(name+'  |  '+uid,12,False,9)
front('Under the Guidance of',12,True,5,before=45)
front('Dr. L. Prasanna Kumar',12,False,4)
front('Department of CSE',12,False,76)
front('Academic Year 2026–2027',12,True,4,color='17365D')
front('Submission Month and Year: November, 2026',11,False,10)
p=front('Project identity: Portal use-case ID: AIML-35  |  Team No.: 107\nApproved cluster: Cluster A – Software Systems Engineering',9,True,0,color='17365D')
sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E8EEF5');p._p.get_or_add_pPr().append(sh)
section('decimal',2);logical='2'
logo(54.24);institution()
front('GROUNDED, GOVERNABLE MULTIMODAL\n(VISION-LANGUAGE) UNDERSTANDING\nFOR ENTERPRISE DOCUMENTS',16,True,28,color='17365D')
front('A Capstone Project Report submitted in partial fulfilment\nof the requirements for the award of the degree of',12,False,18)
front('BACHELOR OF TECHNOLOGY',12,True,5,color='17365D')
front('in',12,False,5)
front('COMPUTER SCIENCE AND ENGINEERING',12,True,25,color='17365D')
front('Submitted by',12,True,10)
for name,uid in students:front(name+' ('+uid+')',12,False,9)
front('Faculty Guide:',12,True,5,before=45)
front('Dr. L. Prasanna Kumar',12,True,4)
front('Department of CSE',12,False,5)
front('Academic Year 2026–2027',12,False,0)
fp(3,'STUDENT DECLARATION AND ORIGINALITY STATEMENT')
ptext('We submit this account of DocuMind AI as Team 107’s capstone work. The project concerns evidence-based understanding of enterprise documents and was undertaken with guidance from Dr. L. Prasanna Kumar in the Department of CSE. Its implementation descriptions and reported outcomes are supported by the repository and the retained records identified in this report. We distinguish our engineering work from published methods, third-party software and other reused material through references and disclosure.')
ptext('Signing this declaration confirms our responsibility for the accuracy of the submission and our own contribution records. We will make the supporting code, evaluation artefacts, diary and review documents available for academic examination. The AI-tool disclosure states the assistance known during report preparation; individual development-time use remains subject to member verification.')
for name,uid in students:
 p=ptext(name+' ('+uid+'):');p.runs[0].bold=True;p.paragraph_format.space_before=Pt(12)
 ptext('Signature __________________    Date: __________')
fp(4,'CERTIFICATE')
ptext('The students listed on this page submit DocuMind AI towards the B.Tech requirements in Computer Science and Engineering at Koneru Lakshmaiah Education Foundation for 2026–2027. Their report records the design, implementation and evaluation evidence associated with the enterprise-document project identified on the title page.')
ptext('Dr. L. Prasanna Kumar is the project guide. The signature spaces below are reserved for academic verification: the signatories must examine the submitted work, contribution records, research diary and review documentation before endorsing this certificate. An unsigned copy does not record final approval.')
for name,uid in students:ptext(name+' ('+uid+')')
# Borderless columns keep certificate signatures aligned without manual spaces.
p=D.add_paragraph();p.paragraph_format.space_after=Pt(12);p.paragraph_format.line_spacing=1
sig=D.add_table(rows=1,cols=2);sig.alignment=WD_TABLE_ALIGNMENT.CENTER;sig.autofit=False
for cell,role,name in zip(sig.rows[0].cells,['Faculty Guide','Head of Department'],['Dr. L. Prasanna Kumar','Dr. K. Amarendra']):
 cell.width=Mm(73.5)
 for j,txt in enumerate([role,'________________________',name,'Date: ______________']):
  q=cell.paragraphs[0] if j==0 else cell.add_paragraph();q.text=txt;q.alignment=WD_ALIGN_PARAGRAPH.LEFT
  q.paragraph_format.line_spacing=1.15;q.paragraph_format.space_after=Pt(6)
  for run in q.runs:run.font.size=Pt(11);run.bold=(j==0)
pr=sig._tbl.tblPr;borders=OxmlElement('w:tblBorders')
for edge in ['top','left','bottom','right','insideH','insideV']:
 e=OxmlElement('w:'+edge);e.set(qn('w:val'),'nil');borders.append(e)
pr.append(borders)
p=ptext('External Examiner');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.runs[0].bold=True;p.paragraph_format.space_before=Pt(24);p.paragraph_format.space_after=Pt(4)
p=ptext('________________________\nDate: ______________');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
fp(5,'ACKNOWLEDGEMENTS')
ptext('Developing DocuMind AI required academic support as well as sustained practical work. We acknowledge the opportunity to undertake this capstone at KLEF and the institutional support provided under Vice-Chancellor Dr. G. Pardha Saradhi Varma.')
ptext('We appreciate the academic support of Dr. V. R. Raghuveer, Dean – Academics, and Prof. Hari Kiran Vege, Additional Dean – Academics. Their roles in the programme provided the setting in which we could pursue and present this project.')
ptext('The College of Engineering and the CSE department supported the project through their academic organisation and available facilities. We acknowledge Dr. T. K. Rama Krishna Rao, Principal, and Dr. K. Amarendra, Head of Department, for that support.')
ptext('Our guide, Dr. L. Prasanna Kumar, deserves particular thanks for his guidance and suggestions during the project. We value the feedback that helped us examine our implementation choices and communicate the work more clearly.')
ptext('We thank the coordinators and review panel for their participation in the project process, and our families and friends for their patience and encouragement. Their support accompanied the technical work carried out by our team.')
fp(6,'STRUCTURED ABSTRACT')
abstract=[
('Problem and mandate.','Enterprise document analysis requires more than converting pages into text: users must inspect source context, resolve conflicting values and understand why an answer was produced. DocuMind AI addresses this need through an integrated application for supported document ingestion, evidence-preserving extraction, retrieval, question answering, relationship inspection and controlled human review.'),
('Method and realisation.','The implementation combines a React/TypeScript interface with a FastAPI backend. OCR and layout processing retain page and word provenance; schema-based and generic extraction produce reviewable facts. Structured and local hybrid retrieval supply evidence to a grounded template generator. Optional BGE-M3, Qdrant and Neo4j adapters have separate historical lifecycle verification. Model activation requires real execution evidence, while missing checkpoints and labels remain explicit blockers.'),
('Results.','The retained local-baseline evaluation ingested three text documents and matched nine of nine expected fields and five of five expected answer fragments. All five answerable prompts carried citations. Three unsupported prompts avoided full-support claims, although one was partially supported rather than fully refused. These bounded acceptance checks are not a general accuracy estimate. A separate repository-wide regression log records 549 passed tests, two skipped tests and 115 warnings; two recorded browser journeys also passed.'),
('Contribution, outcome and limitation.','The engineering contribution is a common evidence chain across extraction, retrieval, graph projection, reviewer corrections and versioned reports. The achieved outcome is an inspectable local software product with explicit fallbacks and governance controls. Organisational time savings, representative multilingual accuracy, production capacity and user impact were not established. The next validation step is a document-disjoint labelled benchmark and controlled user pilot, followed by clean deployment and recovery testing. Results are reported from retained execution records, not a fresh full-stack run during report preparation.')]

ptext(' '.join(txt for label,txt in abstract))
ptext('Keywords: document intelligence; evidence provenance; optical character recognition; retrieval-augmented generation; human review; knowledge graphs.','Capstone Note')
fp(7,'PROJECT AT A GLANCE')
for label,txt in [
 ('Problem','Enterprise documents contain facts whose source context, uncertainty and correction history must remain inspectable.'),
 ('Actors','Document owner or analyst, reviewer or auditor, and system administrator.'),
 ('Inputs','Supported documents and images, including PDF and text fixtures, and a natural-language question over selected document evidence.'),
 ('Core mechanism','Ingestion → OCR/layout evidence → structured or generic extraction → structured-field or hybrid retrieval → evidence-bound answer and citations → review and versioned outputs.'),
 ('Integrated software','React/TypeScript client and FastAPI backend; deterministic local extraction and hashing retrieval; optional BGE-M3, Qdrant and Neo4j adapters with separate historical checks.'),
 ('Measured evidence','Three inputs ingested; 9/9 expected fields and 5/5 expected answer fragments matched; all five answerable questions cited evidence. Two unsupported prompts returned not_found and one partially_supported. Separate logs record 549 passed backend tests, two skipped tests and two passed browser journeys.'),
 ('Boundary','Small retained fixtures and regression records; no representative visual benchmark, external user study or production-capacity claim.')]:
 p=D.add_paragraph();p.add_run(label+' → ').bold=True;p.add_run(txt)
fp(8,'TEAM CONTRIBUTIONS AND RESPONSIBLE AI-TOOL DISCLOSURE')
p=ptext('1. Team Contributions');p.runs[0].bold=True
ptext('Team 107 comprises the three students below. The supplied drafts identify the members but do not verify individual module ownership. Appendix C records the attribution evidence required.')
table('Table P.1 Team members and contribution verification',['Member','University ID','Contribution status'],[[name,uid,'Individual tasks and module ownership to be confirmed.'] for name,uid in students],[32,23,45])
p=ptext('2. Responsible AI-Tool Disclosure');p.runs[0].bold=True;p.paragraph_format.space_before=Pt(9)
ptext('AI assistance used in preparing this report is recorded below. The team remains responsible for checking the final submission and declaring each member’s development-time tool use.')
fp(9)
table('Table P.2 Responsible AI-tool use and verification',['Team member / scope','AI tool / model','Purpose of use','Report section','Human verification'],[
 ['Report preparation','OpenAI Codex','Source inspection, literature checking, writing, diagrams and formatting.','Front matter; Ch. 1–10','Selected sources and retained logs checked; final team review required.'],
 *[[name+' ('+uid+')','Not supplied','Individual tools, purposes and affected modules to be declared.','To be confirmed','Member to complete the tool-use and verification record in Appendix C.'] for name,uid in students]
],[23,17,24,14,22])
ptext('Verification boundary: report preparation used retained execution records. No fresh full-stack run was performed, and no result was accepted solely because an AI tool proposed it.','Capstone Note')
# Index pages follow the compact eight-page opening sequence.
index_paras={}
for logical,label,key in [('10','TABLE OF CONTENTS','toc'),('13','LIST OF FIGURES','fig'),('14','LIST OF TABLES','tab')]:
 newpage();start=len(D._element.body)-1;p=title(label);p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(22)
 for run in p.runs:run.font.color.rgb=RGBColor.from_string('17365D')
 apply_break(start)
 p=D.add_paragraph(style='Capstone Index');index_paras[key]=p
fp(15,'LIST OF ABBREVIATIONS AND ACRONYMS')
for abbreviation,meaning in [
['ADR','Architecture Decision Record'],['AI / ML','Artificial Intelligence / Machine Learning'],['API','Application Programming Interface'],['ASVS','Application Security Verification Standard'],['BGE-M3','BAAI General Embedding: multilinguality, multifunctionality, multigranularity'],['CDR / PDR','Critical / Preliminary Design Review'],['CI/CD','Continuous Integration / Continuous Delivery'],['DOCX / PDF','Office Open XML document / Portable Document Format'],['E2E','End-to-End'],['LLM / VLM','Large Language Model / Vision-Language Model'],['MRR','Mean Reciprocal Rank'],['OCR','Optical Character Recognition'],['O1–O5','Five project objectives'],['RAG','Retrieval-Augmented Generation'],['RBAC','Role-Based Access Control'],['REQ','Requirement identifier'],['SBOM','Software Bill of Materials'],['SDG','Sustainable Development Goal'],['SLA','Service-Level Agreement'],['SRS','Software Requirements Specification'],['UI / UX','User Interface / User Experience'],['WCAG','Web Content Accessibility Guidelines']]:
 p=ptext(abbreviation+' – '+meaning);p.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.paragraph_format.space_after=Pt(2);p.paragraph_format.line_spacing=1.15
# Body and appendices.
newpage()
for pi,blocks in enumerate(pages):
 logical=str(pi+1)
 if pi and blocks[0][0]=='chapter' and blocks[0][1]!='PROJECT EVIDENCE REFERENCES':newpage()
 start=len(D._element.body)-1
 for b in blocks:
  kind=b[0]
  if kind=='chapter':
   t=b[1];p=title(t);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
  elif kind=='h':
   p=ptext(b[1],'Heading 2')
   if re.match(r'^\d+\.\d+ ',b[1]):
    name='sec'+str(len(entries));bookmark(p,name);entries.append((b[1],name,logical))
  elif kind=='sub':
   p=ptext(b[1]);p.runs[0].bold=True
  elif kind=='p':ptext(b[1])
  elif kind=='note':ptext(b[1],'Capstone Note')
  elif kind=='code':ptext(b[1],'Capstone Code')
  elif kind=='table':table(*b[1:])
  elif kind=='fig':picture(*b[1:])
 apply_break(start)
# Populate field-backed index caches (updatable in Word / LibreOffice).
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_TAB_ALIGNMENT,WD_TAB_LEADER
for key,items,code in [('toc',entries,'TOC \\o "1-2" \\h \\z'),('fig',figs,'TOC \\h \\z \\c "Figure"'),('tab',tables,'TOC \\h \\z \\c "Table"')]:
 anchor=index_paras[key]
 # Field spans cached paragraphs; list entries are linked to real caption/heading bookmarks.
 def rawrun(parent,tag,attrs=None,text=None):
  r=OxmlElement('w:r');e=OxmlElement(tag)
  for k,v in (attrs or {}).items():e.set(qn(k),v)
  if text is not None:e.text=text
  r.append(e);parent.append(r)
 rawrun(anchor._p,'w:fldChar',{'w:fldCharType':'begin'})
 rawrun(anchor._p,'w:instrText',{'xml:space':'preserve'},' '+code+' ')
 rawrun(anchor._p,'w:fldChar',{'w:fldCharType':'separate'})
 current=anchor
 used_lines=0;toc_pages=1
 for i,(txt,bm,pnum) in enumerate(items):
  if i:
   e=OxmlElement('w:p');current._p.addnext(e);current=Paragraph(e,D);current.style=styles['Capstone Index']
  current.paragraph_format.tab_stops.add_tab_stop(Mm(146),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
  # Shorten table/figure entries to titles, excluding long attribution text.
  txt=txt.split('. Source:')[0]
  if key=='toc':
   import math
   from PIL import ImageFont
   # Estimate wrapped lines from font metrics; explicit breaks keep exactly three contents pages.
   lines=max(1,math.ceil(len(txt)/77))
   if used_lines+lines>38 and toc_pages<3:
    current.paragraph_format.page_break_before=True;used_lines=0;toc_pages+=1
   used_lines+=lines
   current.paragraph_format.line_spacing=1.0;current.paragraph_format.space_after=Pt(0)
   if bm.startswith('sec'):current.paragraph_format.left_indent=Mm(5)
   else:txt=txt.title() if not txt.startswith(('CHAPTER','APPENDIX')) else txt
  elif key=='fig':
   current.paragraph_format.line_spacing=1.5;current.paragraph_format.space_after=Pt(8)
  current.paragraph_format.right_indent=Mm(0)
  pagination=OUT/'source/reference_pagination.json'
  if pagination.exists():pnum=json.loads(pagination.read_text()).get(bm,pnum)
  hyperlink(current,txt,bm=bm);current.add_run('\t');field(current,'PAGEREF '+bm+' \\h',pnum)
 rawrun(current._p,'w:fldChar',{'w:fldCharType':'end'})
for q in D.paragraphs:
 if q.style.name=='Capstone Index':
  for run in q._p.iter(qn('w:r')):
   rp=run.find(qn('w:rPr'))
   if rp is None:rp=OxmlElement('w:rPr');run.insert(0,rp)
   sz=OxmlElement('w:sz');sz.set(qn('w:val'),'24');rp.append(sz)
# Cover has no running header or footer.
for part in [D.sections[0].header,D.sections[0].footer]:
 for q in part.paragraphs:q.text=''
# Caption fields: convert numeric caption tokens to real SEQ fields for list updating.
for p in D.paragraphs:
 if p.style.name!='Capstone Caption':continue
 text=p.text;m=re.match(r'^(Figure|Table) (\d+)(.*)',text)
 if not m:continue
 # Preserve bookmark XML when replacing the literal runs.
 for child in list(p._p):
  if child.tag==qn('w:r'):p._p.remove(child)
 kind,numberstr,tail=m.groups();p.add_run(kind+' ');field(p,'SEQ '+kind+' \\r '+numberstr,numberstr);p.add_run(tail)
# Avoid prompting automatic index rebuild before controlled rendering.
settings=D.settings.element;u=OxmlElement('w:updateFields');u.set(qn('w:val'),'false');settings.append(u)
D.core_properties.title=TITLE;D.core_properties.subject='DocuMind AI — KL Cluster A final capstone report';D.core_properties.author='Team 107 — M. Kumara Swamy; V. Akhil Kumar; A. Naga Sai Chaitanya';D.core_properties.keywords='DocuMind AI, capstone, evidence provenance, document intelligence';D.core_properties.comments='Prepared from supplied drafts and retained project evidence. Administrative approvals remain for authorised signatories.'
D.save(OUT/(NAME+'.docx'))
(OUT/'source'/'index_entries.json').write_text(json.dumps({'toc':entries,'fig':figs,'tab':tables},indent=2))
print('Saved',NAME+'.docx','flowing body blocks',len(pages),'figures',len(figs),'tables',len(tables),'abstract words',sum(len(t.split())+len(l.split()) for l,t in abstract))
