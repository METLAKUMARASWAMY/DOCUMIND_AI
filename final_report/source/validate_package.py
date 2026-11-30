from pathlib import Path
import csv,hashlib,json,zipfile,re,sys
import fitz
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'final_report'
base='Y23_CSE_107_DocuMindAI_FinalReport'
pdf=fitz.open(OUT/(base+'.pdf'));assert len(pdf)<60
z=zipfile.ZipFile(OUT/(base+'.docx'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
xml=E.fromstring(z.read('word/document.xml'))
assert len(xml.findall('.//w:sectPr',ns))==2
for section in xml.findall('.//w:sectPr',ns):
 m=section.find('w:pgMar',ns)
 assert abs(int(m.get('{'+ns['w']+'}left'))-2154)<3
 assert abs(int(m.get('{'+ns['w']+'}right'))-1417)<3
bookmarks=pdf.get_toc();chapter=[x for x in bookmarks if x[0]==1 and x[1].startswith('CHAPTER')]
assert len(chapter)==10 and chapter[0][2]==16
assert len([x for x in bookmarks if x[0]==1 and x[1].startswith('APPENDIX')])==3
for n,label in [(3,'STUDENT DECLARATION'),(4,'CERTIFICATE'),(5,'ACKNOWLEDGEMENTS'),(6,'STRUCTURED ABSTRACT'),(7,'PROJECT AT A GLANCE'),(8,'TEAM CONTRIBUTIONS'),(9,'Human verification'),(10,'TABLE OF CONTENTS'),(13,'LIST OF FIGURES'),(14,'LIST OF TABLES'),(15,'LIST OF ABBREVIATIONS')]:
 assert label in pdf[n-1].get_text(),(n,label)
index=json.load(open(OUT/'source/index_entries.json'))
links=sum(len(p.get_links()) for p in pdf);assert links>=140
pagination=json.load(open(OUT/'source/reference_pagination.json'))
verified_fields=0
for paragraph in xml.findall('.//w:p',ns):
 instructions=' '.join(paragraph.xpath('.//w:instrText/text()',namespaces=ns))
 m=re.search(r'PAGEREF (\w+)',instructions)
 if m:
  texts=paragraph.xpath('.//w:t/text()',namespaces=ns)
  assert int(texts[-1])==pagination[m[1]],(m[1],texts[-1],pagination[m[1]])
  verified_fields+=1
assert verified_fields==sum(len(index[k]) for k in ['toc','fig','tab'])
for i,p in enumerate(pdf):
 assert abs(p.rect.width-595.3)<1 and abs(p.rect.height-841.9)<1
 assert len(p.get_text().strip())>400,('unexpected short page',i+1)
 assert '\ufffd' not in p.get_text()
 assert 'Error! Reference source not found' not in p.get_text()
 if i:assert 'Page '+str(i+1) in p.get_text(),('page number',i+1)
 for block in p.get_text('blocks'):
  if 65<block[1]<780:assert block[3]<779,('body overflow',i+1,block[:4])
alltext=' '.join(p.get_text() for p in pdf)
assert 'Table I.1' not in alltext
assert not re.search(r'Appendix [D-I]\b|Appendices A–I',alltext)
for name in ['M. Kumara Swamy','V. Akhil Kumar','A. Naga Sai Chaitanya']:
 assert name in re.sub(r'\s+',' ',pdf[7].get_text()) and name in re.sub(r'\s+',' ',pdf[8].get_text())
# Retained evidence hashes; no credentials or private auth/upload records are inspected.
files={
'E-SRC-001':[Path('/Users/kumar/Downloads/DocuMind_AI_Final_Project_Report_COMPLETE_DRAFT.docx'),Path('/Users/kumar/Downloads/DocuMind_AI_Final_Project_Report_COMPLETE_DRAFT (1).docx'),ROOT/'submission/brief/problem_Statement.txt'],
'E-TEMPLATE-001':[Path('/Users/kumar/Downloads/KL_BTech_Capstone_Final_Report_Cluster_A_Software_Systems_Engineering-1.pdf')],
'E-TEST-001':[ROOT/'docs/audit/artifacts/release/backend-final3.txt'],
'E-TEST-002':[ROOT/'docs/audit/artifacts/release/playwright-2of2.txt'],
'E-EVAL-001':[ROOT/'docs/audit/artifacts/release/evaluation-phase4.json',ROOT/'scripts/run_evaluation.py'],
'E-REL-001':[ROOT/'docs/FINAL_RELEASE_VERIFICATION_2026-08-13.md'],
'E-MODEL-001':[ROOT/'var/ai-core/verification-2026-08-13-final.json',ROOT/'var/ai-core/verification-2026-08-13-heavy-final.json'],
'E-AUDIT-001':[ROOT/'docs/audit/AUDIT_2026.md'],
'E-SEC-001':[ROOT/'var/trivy-fs-release-2026-08-13-final.json',ROOT/'var/trivy-secret-release-2026-08-13-final.json',ROOT/'var/npm-audit-release-2026-08-13-final.json'],
'E-UI-001':[ROOT/'docs/screenshots'/p.name for p in (OUT/'assets').glob('*.png') if (ROOT/'docs/screenshots'/p.name).exists()]+[ROOT/'docs/screenshots/README.md'],
'E-CODE-001':[ROOT/p for p in ['backend/app/services/vision/service.py','backend/app/services/vision/retrieval_adapters.py','backend/app/services/vision/query_router.py','backend/app/services/vision/graph_builder.py','backend/app/services/vision/persistence.py','backend/app/services/vision/reviewer_feedback.py','backend/app/models/vision.py','backend/app/api/vision_alias_routes.py','backend/app/api/vision_routes.py','backend/app/core/config.py','frontend/src/pages/AskDocumentsPage.tsx','frontend/src/components/DocumentCanvas.tsx']],
'E-OPS-001':[ROOT/'README.md',ROOT/'docker-compose.yml',ROOT/'frontend/package-lock.json',ROOT/'.github/workflows/ci.yml']+list((ROOT/'infra/migrations').glob('*.sql'))+list((ROOT/'backend/requirements').glob('*.txt')),
'E-REPORT-001':[OUT/(base+'.docx'),OUT/(base+'.pdf')]+list((OUT/'assets').glob('*'))
}
with open(OUT/'evidence_manifest.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['Evidence ID','Source path','SHA-256','Bytes','Access verified'])
 for eid,paths in files.items():
  for p in paths:
   assert p.exists(),p
   data=p.read_bytes()
   path=str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else 'Supplied documents/'+p.name
   w.writerow([eid,path,hashlib.sha256(data).hexdigest(),len(data),'Locally readable, 2026-11-29'])
checks={'pdf_pages':len(pdf),'maximum_pages_exclusive':60,'front_matter_pages':15,'chapters':len(chapter),'appendices':3,'figures':len(index['fig']),'captioned_tables':len(index['tab']),'pdf_bookmarks':len(bookmarks),'pdf_links':links,'verified_index_page_fields':verified_fields,'a4_pages_verified':True,'arabic_page_sections_verified':True,'margins_verified':True,'empty_or_short_spill_pages':0,'source_commit':'dd9f588f62272bbcc3d0b3c983602136789bcb28','full_application_tests_rerun_for_report':False,'verification_date':'2026-11-29'}
(OUT/'source/validation_summary.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(checks,indent=2))
