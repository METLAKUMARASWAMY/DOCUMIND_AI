from pathlib import Path
from copy import deepcopy
import sys,json
sys.path.insert(0,'/private/tmp/documind-report-libs')
from docx import Document
from docx.shared import Pt
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Individual_Reports';OUT.mkdir(exist_ok=True)
SOURCE=ROOT/'final_report/Y23_CSE_107_DocuMindAI_FinalReport.docx'
MEMBERS=[('M. Kumara Swamy','2300031747','M_Kumara_Swamy'),('V. Akhil Kumar','2300031421','V_Akhil_Kumar'),('A. Naga Sai Chaitanya','2300031057','A_Naga_Sai_Chaitanya')]
TITLE='Grounded, Governable Multimodal (Vision-Language) Understanding for Enterprise Documents'
def settext(p,text):
 style=deepcopy(p.runs[0]._r.rPr) if p.runs and p.runs[0]._r.rPr is not None else None
 for r in list(p._p):
  if r.tag.endswith('}r'):p._p.remove(r)
 run=p.add_run(text)
 if style is not None:run._r.insert(0,style)
def remove(p):p._element.getparent().remove(p._element)
records=[]
for name,uid,slug in MEMBERS:
 d=Document(SOURCE);ps=list(d.paragraphs)
 settext(ps[4],'INDIVIDUAL PROJECT REPORT')
 settext(ps[8],name+'  |  '+uid)
 for i in [9,10,29,30,40,41,42,43,48,49]:remove(ps[i])
 settext(ps[28],name+' ('+uid+')')
 settext(ps[23],'An Individual Capstone Project Report submitted in partial fulfilment\nof the requirements for the award of the degree of')
 settext(ps[36],'I, '+name+' ('+uid+'), submit this individual report on “'+TITLE+'”, developed as the shared capstone project of Team 107 under the supervision of Dr. L. Prasanna Kumar, Department of Computer Science and Engineering. The technical descriptions, screenshots and measured results document the team implementation; they do not imply sole authorship by me. My individual task ownership must be verified against attributable work and the research diary. External sources and AI assistance are identified in the report.')
 settext(ps[37],'I accept responsibility for verifying this report and my contribution records before signing. The University may examine the report with a similarity-checking tool and request the underlying implementation, test evidence, research diary and review records.')
 settext(ps[38],name+' ('+uid+'):')
 settext(ps[45],'This is to certify that the individual capstone project report entitled “'+TITLE+'” has been submitted by '+name+' ('+uid+') in partial fulfilment of the requirements for the award of the degree of Bachelor of Technology in Computer Science and Engineering of Koneru Lakshmaiah Education Foundation (Deemed to be University) for the Academic Year 2026–2027.')
 settext(ps[46],'The project was carried out collaboratively by Team 107 under the guidance of Dr. L. Prasanna Kumar, Department of CSE. Final certification of this individual submission is subject to verification of the student’s contribution, implementation evidence, research diary and review records.')
 settext(ps[47],name+' ('+uid+')')
 for i in range(54,59):
  t=ps[i].text.replace('We express our','I express my').replace('We sincerely thank','I sincerely thank').replace('We extend our','I extend my').replace('We are deeply grateful to our','I am deeply grateful to my').replace('We also thank','I also thank').replace('we express our','I express my').replace('our families and friends','my family and friends').replace('providing us with','providing me with')
  settext(ps[i],t)
 settext(ps[72],'This individual report is submitted by '+name+' ('+uid+'), a member of Team 107. The table records all three collaborators. Personal module ownership remains subject to verification against attributable work; shared results are not assigned to a single member without evidence.')
 d.core_properties.author=name+' ('+uid+')';d.core_properties.subject='Individual submission — DocuMind AI, Team 107'
 d.core_properties.comments='Individual cover and declaration; shared project evidence retained. Individual task attribution awaits verification.'
 filename=f'{uid}_{slug}_Individual_Report.docx';d.save(OUT/filename)
 records.append({'name':name,'university_id':uid,'docx':filename,'pdf':filename[:-5]+'.pdf','type':'Individual submission of full team project report'})
(OUT/'report_index.json').write_text(json.dumps(records,indent=2))
(OUT/'README.txt').write_text('DOCUMIND AI — INDIVIDUAL PROJECT REPORTS\n\nThree full project reports personalised for each member. Each has an individual cover, declaration and certificate, with the shared Team 107 technical content and evidence retained.\n\nPersonal module ownership and development-time AI-tool use still require verification; no individual achievements or signatures have been invented.\n\nThe shared final report remains unchanged in ../final_report/. Both editable DOCX and checked PDF versions are provided.\n')
print('\n'.join(r['docx'] for r in records))
