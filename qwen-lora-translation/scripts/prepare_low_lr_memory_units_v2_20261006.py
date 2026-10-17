"""Keep measured decimalGB separate from the48GiB physical memory capacity."""
import subprocess
from error_coverage_low_lr_support_20261006 import *


def main():
    verify(read(QUEUE/'archive-method-freeze.json')['files'])
    original=ROOT/'scripts/plot_error_coverage_low_lr_20261006.py'
    target=ROOT/'scripts/plot_error_coverage_low_lr_v2_20261006.py';assert not target.exists()
    physical=int(subprocess.check_output(['sysctl','-n','hw.memsize'],text=True).strip())
    assert physical==48*1024**3
    text=original.read_text();before="axes[2,1].set_ylim(0,48);axes[2,1].axhline(48,color='#777',linestyle=':',label='本机48GB')"
    after=f"axes[2,1].set_ylim(0,52);axes[2,1].axhline({physical/1e9!r},color='#777',linestyle=':',label='物理48GiB≈51.54GB')"
    assert text.count(before)==1
    text=text.replace(before,after).replace('plot_error_coverage_low_lr_20261006.py','plot_error_coverage_low_lr_v2_20261006.py').replace('fixedmemoryaxis0to48GB','fixeddecimalGBaxis0to52;physical48GiB=51.54decimalGB')
    target.write_text(text);compile(text,str(target),'exec')
    save(QUEUE/'memory-unit-method-v2.json',{'utc':utc(),'status':'PREPARED_NOT_RUN','original':item(original),'active_plot':item(target),'observed_hw_memsize_bytes':physical,'physical_GiB':48,'physical_decimal_GB':physical/1e9,'measured_peak_unit':'DecimalGB as raw bytes/1e9','prior_plot_unexecuted_in_this_experiment':True,'reason':'Clarify device capacity reference units; raw memory observations and scientific scores unchanged.'},exclusive=True)
    print(target)


if __name__=='__main__':main()
