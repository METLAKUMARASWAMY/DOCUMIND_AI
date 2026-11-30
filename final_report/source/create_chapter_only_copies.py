from pathlib import Path
from lxml import etree as E
import fitz,zipfile,re,json,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'Plagiarism_Check_Copies';OUT.mkdir(exist_ok=True)
inputs=[ROOT/'final_report/Y23_CSE_107_DocuMindAI_FinalReport.pdf']+sorted((ROOT/'Individual_Reports').glob('*.pdf'))
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};W='{'+ns['w']+'}'
records=[]
for source in inputs:
 original_hash=hashlib.sha256(source.read_bytes()).hexdigest()
 original=fitz.open(source)
 chapters=[item for item in original.get_toc() if item[0]==1 and re.match(r'^CHAPTER 1\b',item[1])]
 assert len(chapters)==1
 start=chapters[0][2]-1
 name=source.stem+'_Chapter_1_Onwards'
 result=fitz.open(source);result.select(list(range(start,len(original))))
 metadata=result.metadata;metadata['title']=metadata.get('title','DocuMind AI')+' — Chapter 1 onwards';result.set_metadata(metadata)
 result.set_page_labels([{'startpage':0,'prefix':'','style':'D','firstpagenum':start+1}])
 result.save(OUT/(name+'.pdf'),garbage=4,deflate=True)
 with zipfile.ZipFile(source.with_suffix('.docx')) as z:items=[(i,z.read(i.filename)) for i in z.infolist()]
 content=dict((i.filename,data) for i,data in items)
 xml=E.fromstring(content['word/document.xml']);body=xml.find('w:body',ns)
 target=None
 for child in body:
  text=''.join(child.xpath('.//w:t/text()',namespaces=ns))
  if child.tag==W+'p' and text.startswith('CHAPTER 1'):
   style=child.find('w:pPr/w:pStyle',ns)
   if style is not None and style.get(W+'val')=='Heading1':target=child;break
 assert target is not None
 while body[0] is not target:body.remove(body[0])
 for br in target.findall('w:pPr/w:pageBreakBefore',ns):br.getparent().remove(br)
 section=body.find('w:sectPr',ns);assert section is not None
 pg=section.find('w:pgNumType',ns)
 if pg is None:pg=E.SubElement(section,W+'pgNumType')
 pg.set(W+'fmt','decimal');pg.set(W+'start',str(start+1))
 content['word/document.xml']=E.tostring(xml,encoding='UTF-8',xml_declaration=True,standalone=True)
 if 'docProps/app.xml' in content:content['docProps/app.xml']=re.sub(rb'<Pages>\d+</Pages>',('<Pages>'+str(len(result))+'</Pages>').encode(),content['docProps/app.xml'])
 with zipfile.ZipFile(OUT/(name+'.docx'),'w') as z:
  for info,data in items:z.writestr(info,content.get(info.filename,data))
 check=fitz.open(OUT/(name+'.pdf'));assert len(check)==len(original)-start
 for j,page in enumerate(check):assert page.get_text()==original[start+j].get_text(),(source,j)
 assert check.get_toc()[0][2]==1
 assert hashlib.sha256(source.read_bytes()).hexdigest()==original_hash
 records.append({'source':str(source.relative_to(ROOT)),'pdf':name+'.pdf','docx':name+'.docx','pages':len(check),'original_start_page':start+1,'content_preserved':True})
(OUT/'file_index.json').write_text(json.dumps(records,indent=2))
(OUT/'README.txt').write_text('DOCUMIND AI — COPIES FOR PLAGIARISM CHECKING\n\nEach file starts at Chapter 1 and includes all remaining chapters, references and appendices. The 15 preliminary pages have been excluded. All copies contain 42 pages. Original printed page numbers (16–57) are retained for cross-reference consistency.\n\nThe full group and individual reports are unchanged. These files are submission copies, not plagiarism-checker results or certificates.\n')
print(json.dumps(records,indent=2))
