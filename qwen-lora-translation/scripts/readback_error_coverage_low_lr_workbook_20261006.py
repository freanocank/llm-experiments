"""Read-only committed-byte, archive, population and critical-case checks."""
import hashlib
import json
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from error_coverage_low_lr_support_20261006 import *


def main():
    r=read(QUEUE/'workbook-update-receipt.json')
    preservation=read(QUEUE/'workbook-preservation-check.json')
    visual=read(QUEUE/'workbook-visual-check.json')
    assert r['status']=='COMMITTED' and preservation['status']==visual['status']=='PASS'
    p=ROOT/'reports/workbook-2026-09-22/outputs/export-04/实验记录与译文评价.xlsx'
    assert sha(p)==r['current_sha256']==r['staged_sha256']==preservation['staged_sha256']==visual['staged_sha256']
    assert sha(Path(r['backup']))==r['prior_sha256']==preservation['source_sha256']
    s={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    rel='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        workbook=ET.fromstring(z.read('xl/workbook.xml'))
        names=[n.attrib['name'] for n in workbook.find('s:sheets',s)]
        charts=[n for n in z.namelist() if re.fullmatch(r'xl/(?:drawings/)?charts/chart\d+\.xml',n)]
        assert len(names)==r['sheets']==114 and len(charts)==r['charts']==196
        assert names[-5:]==r['new_sheets']
        relationships={n.attrib['Id']:n.attrib['Target'] for n in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            strings=[''.join(n.itertext()) for n in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        verified=0
        for split,name,n in [('dev200','低率难例开发逐条',200),('regression300','低率难例回归逐条',300)]:
            sheet=next(v for v in workbook.find('s:sheets',s) if v.attrib['name']==name)
            part=posixpath.normpath(posixpath.join('xl',relationships[sheet.attrib[rel]])).lstrip('/')
            xml=ET.fromstring(z.read(part))
            cells={c.attrib['r']:c for c in xml.findall('s:sheetData/s:row/s:c',s)}
            def value(address):
                c=cells.get(address)
                if c is None:return None
                raw=c.findtext('s:v',None,s);kind=c.attrib.get('t')
                if kind=='s':return strings[int(raw)] if raw is not None else None
                if kind=='inlineStr':return ''.join(c.find('s:is',s).itertext())
                return raw
            rows=read(REPORT/(split+'.comparison.json'));assert len(rows)==n
            for index,row in enumerate(rows,5):
                assert value('O'+str(index))==row['segment_id']
                assert value('B'+str(index))==row['source']
                assert value('C'+str(index))==row['reference']
                assert value('F'+str(index))==row['translations']['expanded58_dpo']
                assert value('G'+str(index))==row['translations']['lower_lr58_dpo']
                assert abs(float(value('J'+str(index)))-row['COMET']['lower_lr58_dpo'])<1e-12
                assert value('L'+str(index)) is None and value('M'+str(index)) is None
                verified+=1
        assert verified==500
    save(QUEUE/'workbook-postcommit-check.json',{
        'status':'PASS','utc':utc(),'path':str(p),'sha256':sha(p),
        'sheets':len(names),'charts':len(charts),'ZIP_CRC':'PASS',
        'same_committed_and_staged_bytes':True,'backup':r['backup'],
        'old_cells_and_styles_preserved':preservation['old_cells_and_styles_preserved'],
        'existing_manual_reviews_preserved':preservation['all_prior_manual_notes_preserved'],
        'new_full_translations_and_scores_readback':verified,
        'new_manual_review_cells_blank':1000},exclusive=True)
    print({'status':'PASS','sheets':len(names),'charts':len(charts),'new_full_translations_readback':verified})


if __name__=='__main__':main()
