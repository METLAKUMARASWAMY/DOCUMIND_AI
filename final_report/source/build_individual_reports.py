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
 settext(ps[36],'I, '+name+' ('+uid+'), submit this individual account of my participation in Team 107’s DocuMind AI capstone. The project was undertaken with guidance from Dr. L. Prasanna Kumar in the Department of CSE. Its code, screenshots and reported measurements describe the collaborative implementation. This submission does not assign sole ownership of those results to me. My personal work must be established through attributable artefacts and the research diary; external material and known AI assistance are identified in the report.')
 settext(ps[37],'By signing, I take responsibility for checking this account and my contribution records. I will provide the relevant implementation, evaluation and review evidence for academic examination. I must also complete and verify my development-time AI-tool disclosure before final submission.')
 settext(ps[38],name+' ('+uid+'):')
 settext(ps[45],name+' ('+uid+') presents this individual DocuMind AI report towards the B.Tech requirements in Computer Science and Engineering at Koneru Lakshmaiah Education Foundation for 2026–2027. It draws on the enterprise-document project developed by Team 107 and identifies the shared implementation and evaluation evidence.')
 settext(ps[46],'The project guide is Dr. L. Prasanna Kumar. Endorsement of this individual submission requires examination of the student’s attributable work, research diary and review records alongside the team implementation. The spaces below remain for the authorised signatories; final approval is not asserted by an unsigned report.')
 settext(ps[47],name+' ('+uid+')')
 for i in range(54,59):
  t=ps[i].text.replace('We acknowledge','I acknowledge').replace('We appreciate','I appreciate').replace('We value','I value').replace('We thank','I thank').replace('We will','I will').replace('we could','I could').replace('Our guide','My guide').replace('our families and friends','my family and friends').replace('our team','Team 107').replace('We submit','I submit')
  settext(ps[i],t)
 settext(ps[72],'This individual report is submitted by '+name+' ('+uid+'), a member of Team 107. The table records all three collaborators. Personal module ownership remains subject to verification against attributable work; shared results are not assigned to a single member without evidence.')
 d.core_properties.author=name+' ('+uid+')';d.core_properties.subject='Individual submission — DocuMind AI, Team 107'
 d.core_properties.comments='Individual cover and declaration; shared project evidence retained. Individual task attribution awaits verification.'
 filename=f'{uid}_{slug}_Individual_Report.docx';d.save(OUT/filename)
 records.append({'name':name,'university_id':uid,'docx':filename,'pdf':filename[:-5]+'.pdf','type':'Individual submission of full team project report'})
(OUT/'report_index.json').write_text(json.dumps(records,indent=2))
(OUT/'README.txt').write_text('DOCUMIND AI — INDIVIDUAL PROJECT REPORTS\n\nThree full project reports personalised for each member. Each has an individual cover, declaration and certificate, with the shared Team 107 technical content and evidence retained.\n\nPersonal module ownership and development-time AI-tool use still require verification; no individual achievements or signatures have been invented.\n\nThe shared final report remains unchanged in ../final_report/. Both editable DOCX and checked PDF versions are provided.\n')
print('\n'.join(r['docx'] for r in records))
