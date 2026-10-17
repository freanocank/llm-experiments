#!/usr/bin/env python3
"""Read saved OOXML independently; verify all new text cells and review blanks."""
import hashlib
import posixpath
import statistics
import xml.etree.ElementTree as ET
import zipfile

from seed44_semantic_support_20261014 import *


def main():
    cfg=read(PROTOCOL);key=cfg['result_key'];data=read(REPORT/'archive-data.json')
    path=REPORT/'outputs/export-04/Seed44语义优化对照.stage.xlsx'
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
        'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        shared=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            root=ET.fromstring(z.read('xl/sharedStrings.xml'))
            shared=[''.join(n.itertext()) for n in root]
        rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        targets={r.attrib['Id']:r.attrib['Target'] for r in rels}
        workbook=ET.fromstring(z.read('xl/workbook.xml'))
        tabs={}
        for s in workbook.find('s:sheets',ns):
            target=targets[s.attrib['{'+ns['r']+'}id']]
            filename=target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join('xl',target))
            tabs[s.attrib['name']]=ET.fromstring(z.read(filename))
        assert list(tabs)==['结果','500条对照','训练曲线','61对偏好','训练侧对照']
        def cells(name):
            result={}
            for c in tabs[name].findall('.//s:sheetData/s:row/s:c',ns):
                t=c.attrib.get('t');v=c.find('s:v',ns)
                if t=='s':value=shared[int(v.text)]
                elif t=='inlineStr':value=''.join(c.find('s:is',ns).itertext())
                elif v is None:value=''
                elif t in ('str','e'):value=v.text or ''
                else:value=float(v.text)
                result[c.attrib['r']]=value
            return result
        raw=cells('500条对照')
        for i,r in enumerate(data['comparison500'],2):
            expected={'A':'开发200' if r['split']=='dev200' else '回归300','B':r['segment_id'],'C':r['source'],'D':r['reference'],
                'E':r['translations']['Seed44_parent'],'F':r['translations'][key],'G':r['translations']['DS_01']}
            for col,value in expected.items():assert raw[f'{col}{i}']==value,(col,i)
            for col,system in [('H','Seed44_parent'),('I',key),('J','DS_01')]:assert abs(raw[f'{col}{i}']-r['COMET'][system])<1e-12
            for col in ['K','L']:assert raw.get(f'{col}{i}','')==''
        prefs=cells('61对偏好')
        for i,p in enumerate(data['training_pairs'],2):
            for col,value in [('A',p['segment_id']),('B',p['source']),('C',p['project_target']),('D',p['rejected_candidate']),('E',p.get('review_reason',p.get('review',{}).get('reason_zh')))]:assert prefs[f'{col}{i}']==value
            assert prefs.get(f'F{i}','')==prefs.get(f'G{i}','')==''
        diag=cells('训练侧对照');review={r['segment_id']:r['assessment'] for r in read(REPORT/'semantic-review.json')['training_side']}
        for i,r in enumerate(data['training_side12'],2):
            for col,value in [('A',r['segment_id']),('B',r['source']),('C',r['reference']),('D',r['parent']),('E',r['new']),('H',review[r['segment_id']])]:assert diag[f'{col}{i}']==value
            assert diag.get(f'I{i}','')==diag.get(f'J{i}','')==''
        summary=cells('结果');row=5
        for split in ['dev200','regression300']:
            s=data['summaries'][split]
            for system in ['Seed44_parent',key,'deployment61_dpo','DeepSeek10']:
                for col,m in [('C','COMET'),('D','BLEU'),('E','chrF')]:
                    value=s['contrasts'][m]['DeepSeek10']['mean'] if system=='DeepSeek10' else s['metrics'][m][system]
                    assert abs(summary[f'{col}{row}']-value)<1e-10,(col,row)
                row+=1
        types=ET.fromstring(z.read('[Content_Types].xml'))
        chartfiles=[n.attrib['PartName'].lstrip('/') for n in types if n.attrib.get('ContentType')=='application/vnd.openxmlformats-officedocument.drawingml.chart+xml']
        assert len(chartfiles)==4
        for c in chartfiles:
            chart=ET.fromstring(z.read(c));assert chart.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/chart}f')
            assert any(n.attrib.get('val')=='2563EB' for n in chart.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr'))
        for name in ['500条对照','61对偏好','训练侧对照','训练曲线']:
            pane=tabs[name].find('.//s:pane',ns);assert pane is not None and float(pane.attrib.get('ySplit',0))>=1
    save(QUEUE/'workbook-independent-audit.json',{'status':'PASS','utc':utc(),'file':item(path),'full_ZIP_CRC':True,
        'sheets':5,'native_charts':4,'all500_source_reference_three_model_texts_exact':True,
        'all61_full_original_preference_pairs_exact':True,'all12_training_side_comparisons_and_assistant_notes_exact':True,
        'human_blank_cells_verified':1146,'all_summary_metric_cells_reconciled':True,
        'chart_reference_and_saved_line_color_check':True,'visual_inspection':'SEPARATE_REQUIRED'},exclusive=True)
    print('WORKBOOK_INDEPENDENT_READBACK_PASS',flush=True)


if __name__=='__main__':main()
