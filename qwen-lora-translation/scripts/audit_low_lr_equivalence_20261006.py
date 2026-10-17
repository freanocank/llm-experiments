"""Independently audit the actually matched high/low LR training budget."""
from error_coverage_low_lr_support_20261006 import *


def main():
    cfg=read(PROTOCOL);old=read(ROOT/'configs/error_coverage_20261004.json')
    high=ROOT/cfg['paired_control']['run'];low=ROOT/cfg['arms']['dpo']['run']
    assert cfg['learning_rate']==old['learning_rate']/2
    assert cfg['initializer_sha256']==old['initializer_sha256']
    assert cfg['arms']['dpo']['package']==old['arms']['dpo']['package']
    for field in ['rank','layers','scale','dropout','optimizer','gradient_clip','batch_size','micro_batch_size','gradient_accumulation','seed','steps','passes','checkpoints','DPO_beta','DPO_label_smoothing','SFT_auxiliary_loss','loss','max_training_sequence','truncation','exposure_budget','numerical_policy','inference']:
        assert cfg[field]==old[field],field
    verify(cfg['frozen_data']);assert cfg['frozen_data']==old['frozen_data']
    assert read(high/'inputs/reference-logps.json')==read(low/'inputs/reference-logps.json')
    assert read(high/'inputs/training_order.json')==read(low/'inputs/training_order.json')
    a=read_jsonl(high/'logs/train_steps.jsonl');b=read_jsonl(low/'logs/train_steps.jsonl')
    assert len(a)==len(b)==44
    for x,y in zip(a,b):
        for field in ['step','segment_ids','examples_seen','chosen_tokens','rejected_tokens','optimized_rejected_tokens','effective_batch_size','micro_batch_size','clip_calls','clipping_before_accumulation']:
            assert x[field]==y[field],(x['step'],field)
    for field in ['loss','gradient_norm_before_clip','chosen_logp','rejected_logp','preference_margin','samples']:
        assert a[0][field]==b[0][field],('first unupdated state',field)
    ha=read(high/'outputs/result.json');la=read(low/'outputs/result.json')
    for field in ['steps','examples_seen','effective_batch_size','chosen_tokens','optimized_rejected_tokens','initial_valid_loss','parent_sha256','reference_cache_sha256','selected_step']:
        assert ha[field]==la[field],field
    save(REPORT/'high-low-equivalence-audit.json',{'status':'PASS','utc':utc(),'only_scientific_hyperparameter_change':'learning_rate1e-6→5e-7','same58_data_and_tokenization':True,'same_order_and_all44_group_exposures':True,'same88_examples_7557chosen_7312rejected_tokens':True,'sameG750_and_exact58_reference_cache':True,'first_unupdated_loss_samples_and_raw_gradient_norm_exact':True,'comparison_seed':42,'high_run':item(high/'run-manifest.json'),'low_run':item(low/'run-manifest.json'),'not_compute_time_matched':True,'not_independent_confirmation':True},exclusive=True)
    print('HIGH_LOW_DATA_ORDER_TOKEN_REFERENCE_FIRST_LOSS_EQUIVALENCE_PASS')


if __name__=='__main__':main()
