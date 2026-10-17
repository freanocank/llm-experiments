"""Extract inspectable positive and negative examples without selecting endpoints."""
import argparse
from literal_weight_support_20260928 import ROOT, REPORT, read, save


def main(split):
    rows=read(REPORT/f'{split}.comparison.json')
    selected={}
    for row in rows:
        if row['translations']['uniform']==row['translations']['weighted']:continue
        for arm in ['uniform','weighted']:
            f=row['literal_checks'][arm]
            row.setdefault('literal_count',{})[arm]=len(f['missing_literals'])+len(f['added_literals'])
        if row['literal_checks']['uniform']!=row['literal_checks']['weighted']:
            selected[row['segment_id']]={'reason':['literal_difference'],'row':row}
    scored=[r for r in rows if all(r['COMET'][a] is not None for a in ['uniform','weighted'])]
    scored.sort(key=lambda r:r['COMET']['weighted']-r['COMET']['uniform'])
    for reason,case_rows in [('largest_COMET_decrease',scored[:3]),('largest_COMET_increase',scored[-3:])]:
        for row in case_rows:
            case=selected.setdefault(row['segment_id'],{'reason':[],'row':row})
            case['reason'].append(reason)
    compact=[]
    for case in selected.values():
        r=case['row'];compact.append({'selection_reason':case['reason'],'segment_id':r['segment_id'],'source':r['source'],'reference':r['reference'],
            'translations':{a:r['translations'][a] for a in ['uniform','weighted','G_parent','DS_01']},
            'COMET':{a:r['COMET'][a] for a in ['uniform','weighted','G_parent','DS_01']},
            'literal_checks':{a:r['literal_checks'][a] for a in ['uniform','weighted']},'model_review':'PENDING','human_review':'NOT_RUN'})
    save(REPORT/f'{split}.case-candidates.json',{'selection':'All differing literal flags plus top/bottom3 COMET differences; illustrative, deliberately not a representative error-rate sample.',
         'rows':compact,'endpoint_selection_changed':False},exclusive=True)
    print('Cases saved:',len(compact))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--split',choices=['dev200','regression300'],required=True);main(p.parse_args().split)
