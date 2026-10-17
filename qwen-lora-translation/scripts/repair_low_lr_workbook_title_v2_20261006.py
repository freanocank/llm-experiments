"""Correct a prepared title before staging; preserve the unexecuted first method."""
from error_coverage_low_lr_support_20261006 import *


def main():
    frozen=read(QUEUE/'archive-method-freeze.json');verify(frozen['files'])
    source=QUEUE/'workbook.mjs';target=QUEUE/'workbook_v2.mjs';assert not target.exists()
    text=source.read_text()
    before="title(ss,'真实低率难例的DPO对照','原44对加14对实际难例；同44次更新、88次曝光，token与重复次数不同。')"
    after="title(ss,'真实难例DPO的低学习率对照','同58对、原G750、顺序与44更新；只把学习率1e-6降到5e-7。')"
    assert text.count(before)==1;target.write_text(text.replace(before,after))
    save(QUEUE/'workbook-method-v2-freeze.json',{'utc':utc(),'status':'PREPARED_TITLE_REPAIRED_NOT_RUN','previous_method':item(source),'active_builder':item(target),'reason':'Copied namespace title inherited the earlier44vs58 unmatched-token caveat; correct it for the same58 LR contrast. No scientific data change.'},exclusive=True)
    print(target)


if __name__=='__main__':main()
