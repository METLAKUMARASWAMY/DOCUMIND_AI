from pathlib import Path
import json,re,fitz
r=Path(__file__).resolve().parents[1];p=fitz.open(r/'Y23_CSE_107_DocuMindAI_FinalReport.pdf');idx=json.loads((r/'source/index_entries.json').read_text())
norm=lambda s:re.sub(r'\s+',' ',s).strip()
toc={norm(t):n for lvl,t,n in p.get_toc()};mapped={};missing=[]
for text,bm,_ in idx['toc']:
 if norm(text) in toc:mapped[bm]=toc[norm(text)]
 else:missing.append((bm,text))
for key in ['fig','tab']:
 for text,bm,_ in idx[key]:
  target=norm(text)
  found=[i+1 for i,page in enumerate(p) if (i<9 or i>=15) and target in norm(page.get_text())]
  if found:mapped[bm]=found[0]
  else:missing.append((bm,text))
assert not missing,missing
(r/'source/reference_pagination.json').write_text(json.dumps(mapped,indent=2))
print('Cached',len(mapped),'verified page destinations')
