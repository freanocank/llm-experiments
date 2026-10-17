"""Register legacy44 plus9 full greedy-error pairs; do not run GPU work here."""
import copy
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path
from string import Template

from error_coverage_low_lr_support_20261006 import ROOT, check_frozen, item, read, read_jsonl, save, sha, utc, verify
from mine_training_errors_20261004 import norm

MINING = ROOT / "reports/deployment-error-mining-20261008"
PACKAGE = ROOT / "data/prepared/ek2-deployment-errors-v1-20261008"
QUEUE = ROOT / "reports/deployment-error-queue-20261008"
REPORT = ROOT / "reports/deployment-error-dpo-20261008"
PROTOCOL = ROOT / "configs/deployment_error_dpo_20261008.json"
RUN = "runs/2026-10-08_deployment_error_dpo_01"


def main():
    check_frozen()
    audit = read(MINING / "mining-audit.json")
    assert audit["status"] == "PROVENANCE_FULL_TOKENS_AND_ISOLATION_PASS_NOT_HUMAN_GOLD"
    verify(audit["files"])
    review = read(MINING / "preference-review.json")
    assert review["minimum_met"] and review["selected_unique_sources"] == 9
    assert not any(p.exists() for p in [PACKAGE, QUEUE, REPORT, PROTOCOL, ROOT / RUN])
    old_package = ROOT / "data/prepared/ek2-coverage-preference-v2-20261003"
    old_pairs = read(old_package / "preference-pairs.json")
    new_pairs = read(MINING / "accepted-candidates.json")
    assert len(old_pairs) == 44 and len(new_pairs) == 9
    old_rows = {r["segment_id"]: r for r in read_jsonl(old_package / "canonical/train_sft.jsonl")}
    old_messages = {r["segment_id"]: m for r, m in zip(read_jsonl(old_package / "canonical/train_sft.jsonl"), read_jsonl(old_package / "training/sft/train.jsonl"))}
    prompt = read(old_package / "prompt.json")
    entries = [{"pair": dict(p), "row": old_rows[p["segment_id"]], "messages": old_messages[p["segment_id"]], "origin": "legacy44"} for p in old_pairs]
    raw = read_jsonl(MINING / "generated-candidates.jsonl")
    for p in new_pairs:
        g = raw[p["negative_index"] - 1]
        r = p["original_row"]
        assert p["source"] == r["source"] and p["project_target"] == r["target"]
        assert g["raw_text"] == p["rejected_candidate"] and g["segment_id"] == r["segment_id"]
        assert g["stop_reason"] == "eos" and g["generated_token_ids"] == p["negative_generated_token_ids"]
        assert p["review"]["selected"] and not p["human_gold"] and not p["target_rewrite"] and not p["negative_rewrite"]
        conversation = {"messages": [
            {"role": "system", "content": prompt["system"]},
            {"role": "user", "content": Template(prompt["user_template"]).substitute(module=r["module"], context=r["context"], source=r["source"])},
            {"role": "assistant", "content": r["target"]},
        ]}
        pair = dict(p)
        pair["negative_stop"] = p["negative_stop_reason"]
        entries.append({"pair": pair, "row": r, "messages": conversation, "origin": "deployment_greedy9"})
    entries.sort(key=lambda e: hashlib.sha256(("semantic42:" + e["row"]["segment_id"]).encode()).hexdigest())
    assert len(entries) == len({e["row"]["segment_id"] for e in entries}) == 53
    ids = {e["row"]["segment_id"] for e in entries}
    groups = {e["row"]["leakage_group_id"] for e in entries}
    sources = {norm(e["row"]["source"]) for e in entries}
    assert None not in groups
    isolation = {}
    for name, path in [("dev200", old_package / "canonical/valid.jsonl"), ("exposed_regression300", ROOT / "runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl")]:
        population = read_jsonl(path)
        overlap = {"ids": sorted(ids & {r["segment_id"] for r in population}), "groups": sorted(groups & {r.get("leakage_group_id", r.get("group_id")) for r in population}), "normalized_sources": sorted(sources & {norm(r["source"]) for r in population})}
        assert not any(overlap.values())
        isolation[name] = {"checks": overlap, "rows": len(population), "input": item(path)}
    challenge = ROOT / "data/prepared/ek2-real-v0.1/ids/challenge.jsonl"
    metadata = read_jsonl(challenge)
    assert all(set(r) == {"segment_id", "leakage_group_id"} for r in metadata)
    assert not ids & {r["segment_id"] for r in metadata}
    assert not groups & {r["leakage_group_id"] for r in metadata}
    isolation["challenge_identity_only"] = {"id_overlap": 0, "group_overlap": 0, "body_read": False, "normalized_body_checked": False, "input": item(challenge)}

    for p in [PACKAGE, QUEUE, REPORT]:
        p.mkdir()
    for d in ["canonical", "training/sft"]:
        (PACKAGE / d).mkdir(parents=True)
    for rel in ["canonical/valid.jsonl", "training/sft/valid.jsonl", "prompt.json"]:
        shutil.copyfile(old_package / rel, PACKAGE / rel)
    for rel, data in [("canonical/train_sft.jsonl", [e["row"] for e in entries]), ("training/sft/train.jsonl", [e["messages"] for e in entries])]:
        with (PACKAGE / rel).open("x") as f:
            for r in data:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok = AutoTokenizer.from_pretrained("/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit", local_files_only=True, trust_remote_code=False)
    serialized = serialize_data(PACKAGE, tok, "train_sft")
    pairs = []
    crosswalk = []
    for e, t in zip(entries, serialized):
        p = e["pair"]
        rejected = tok.apply_chat_template(e["messages"]["messages"][:-1] + [{"role": "assistant", "content": p["rejected_candidate"]}], tokenize=True, return_dict=False, add_generation_prompt=False, **prompt["chat_template_kwargs"])
        assert t["prefix"] < len(rejected) <= 1024 and len(t["tokens"]) <= 1024
        assert rejected[:t["prefix"]] == t["tokens"][:t["prefix"]]
        assert 248046 in rejected[-2:] and 248046 in t["tokens"][-2:]
        if e["origin"] == "legacy44":
            assert p["chosen_tokens"] == t["tokens"] and p["rejected_tokens"] == rejected and p["prefix"] == t["prefix"]
            crosswalk.append({"segment_id": p["segment_id"], "original_coverage_origin": p["coverage_origin"], "all_other_historical_fields_exact": True})
        p.update(coverage_origin=e["origin"], chosen_tokens=t["tokens"], rejected_tokens=rejected, prefix=t["prefix"], chosen_target_tokens=t["target_tokens"], rejected_target_tokens=len(rejected) - t["prefix"])
        pairs.append(p)
    save(PACKAGE / "preference-pairs.json", pairs, exclusive=True)
    exposures = (pairs * 2)[:88]
    assert len(exposures) == 88 and len({p["segment_id"] for p in exposures}) == 53
    frequency = Counter(p["segment_id"] for p in exposures)
    stats = {"pairs": 53, "legacy_pairs": 44, "new_pairs": 9, "training_groups": len(groups), "steps": 44, "examples_seen": 88, "effective_batch_size": 2, "chosen_tokens_total": sum(p["chosen_target_tokens"] for p in exposures), "rejected_tokens_total": sum(p["rejected_target_tokens"] for p in exposures), "chosen_tokens_per_unique_pass": sum(p["chosen_target_tokens"] for p in pairs), "rejected_tokens_per_unique_pass": sum(p["rejected_target_tokens"] for p in pairs), "max_complete_sequence": max(max(len(p["chosen_tokens"]), len(p["rejected_tokens"])) for p in pairs), "exposure_origins": dict(Counter(p["coverage_origin"] for p in exposures)), "frequency_counts": dict(Counter(frequency.values())), "effective_exposure_passes": 88 / 53}
    order = {"ids": [p["segment_id"] for p in exposures], "groups": [[p["segment_id"] for p in exposures[i:i + 2]] for i in range(0, 88, 2)], "rule": "Sort SHA semantic42; concatenate up to2 ordered passes then take88 exposures.53 unique, first35 repeat. Some two-example groups straddle passes; not2 complete epochs.", "exposure_counts": dict(frequency), **stats}
    save(PACKAGE / "training-order.json", order, exclusive=True)
    save(PACKAGE / "selection.json", {"utc": utc(), "status": "CPU_FORMAT_PROVENANCE_AND_ISOLATION_PASS_NOT_HUMAN_GOLD", "legacy44_exact_except_origin_crosswalk": True, "new9_full_eos_raw_text_exact": True, "mining_audit": item(MINING / "mining-audit.json"), "source_review": item(MINING / "source-review.json"), "preference_review": item(MINING / "preference-review.json"), "all_raw_outputs": item(MINING / "generated-candidates.jsonl"), "old_pairs": item(old_package / "preference-pairs.json"), "isolation": isolation, "targets_rewritten": 0, "negative_rewrites": 0, "synthetic_sources": 0, "human_gold": False, "negative_generators": dict(Counter(p["negative_arm"] for p in new_pairs)), **stats}, exclusive=True)
    save(QUEUE / "legacy-origin-crosswalk.json", {"utc": utc(), "rows": crosswalk, "source": item(old_package / "preference-pairs.json"), "status": "CPU_EXACT_FIELD_COMPARISON_PASS"}, exclusive=True)
    previous = read(ROOT / "configs/error_coverage_20261004.json")
    cfg = copy.deepcopy(previous)
    cfg.update(created_utc=utc(), status="PREREGISTERED_BEFORE_GPU_PROBES_OR_FORMAL_UPDATES", hypothesis="Replace prior14 sampled additions with9 source-reviewed actual greedy deployment errors, preserving legacy44. Same originalG750/LR1e-6/beta.1/44 updates88 exposures; may better address deployed semantic and literal mistakes, no assumed gain.", scope="POST_TEST_EXPLORATORY_DEPLOYMENT_GREEDY_DATA_REPLACEMENT", generation_run="runs/2026-10-08_deployment_error_generation_01", training_data="44 unchanged legacy real preference pairs plus9 complete actual greedy errors; replaces sampled14. No target or negative rewriting.", reference_cache="Reuse exact verified legacy44 same-graph reference constants; compute9 new references through the same DPO value_and_grad auxiliary graph at frozen G750, discard gradients. Freeze all53 before updates.", arms={"dpo": {"run": RUN, "package": str(PACKAGE.relative_to(ROOT)), "initial_loss_reference_run": previous["arms"]["dpo"]["initial_loss_reference_run"], **stats}}, frozen_data=[item(p) for p in sorted(PACKAGE.rglob("*")) if p.is_file()], result_key="deployment53_dpo", paired_control={"report": "reports/error-coverage-20261004", "arm": "expanded58_dpo", "run": "runs/2026-10-04_error_coverage_dpo_01", "evidence": "Audited and frozen500 sampled58 outputs/scores, sameG750/LR/44 updates88 exposures. Data size, tokens, negative policy and frequencies differ. Reuse all caches and DeepSeek ten rounds."})
    cfg["evaluation"].update(primary_contrast="deployment53_dpo minus frozen expanded58_dpo; secondarily pure44 batch2_dpo and G_parent/DeepSeek10. Same LR/parent/update/exposure budget, unequal unique data/token/repetition/mining policies; no isolated causal negative-policy claim.", regression_reselection=False, COMET_overflow="Keep whole raw text and all candidates. Stop new scoring/queue on any new over-capacity candidate; repair scoring ability in a separately versioned attempt before making a full COMET claim. Do not truncate, omit or invent scores.")
    cfg["limitations"] += ["New data are9 unique deployment-greedy error pairs instead of14 sampled additions;53 total versus58, different tokens and repeat frequencies. Not a causally isolated negative-policy ablation.", "Only3 explicit role/condition additions and5 long sources; assistant judgments, not independently confirmed human gold.", "Every one of the64 sources and60 model outputs was actually read; source cue flags alone did not qualify negatives. Uncertain wording, extra glossary links and formal closings were not promoted into confirmed semantic errors.", "No new COMET over-capacity text may be silently subset-scored; retain the failure and repair/version the capability first."]
    longest = max(pairs, key=lambda p: max(len(p["chosen_tokens"]), len(p["rejected_tokens"])))
    cfg["expected_single_probe_count"] = 3 + (longest["segment_id"] != pairs[0]["segment_id"])
    cfg["expected_accumulation_probe_count"] = 2 + (longest["segment_id"] not in [p["segment_id"] for p in exposures[:2]])
    save(PROTOCOL, cfg, exclusive=True)
    save(QUEUE / "data-preflight.json", {"status": "PASS", "utc": utc(), "isolation": isolation, "data_gate": item(MINING / "preference-review.json"), **stats}, exclusive=True)
    save(QUEUE / "case-review-plan.json", {"status": "REGISTERED_BEFORE_NEW_OUTPUTS", "utc": utc(), "per_split": "8 unique rows by SHA review42;2 largest COMET increases,2 largest decreases; first3 structural/repetition flags; de-duplicate. Include prior registered semantic counterexamples. Full-text assistant reading, not human gold.", "fixed_prior_regression_ids": ["EK2-8e4d5b82409fa460e23d", "EK2-607b1fd6e1b5c6f8e3a1"], "not_human_gold": True, "scores_never_excluded": True}, exclusive=True)

    mapping = {
        "error_coverage_support_20261004": "deployment_error_support_20261008",
        "run_error_coverage_20261004": "run_deployment_error_dpo_20261008",
        "error_coverage_native_valid_20261004": "deployment_error_native_valid_20261008",
        "decode_error_coverage_20261004": "decode_deployment_error_dpo_20261008",
        "analyze_error_coverage_20261004": "analyze_deployment_error_dpo_20261008",
        "run_error_coverage_queue_20261004": "run_deployment_error_queue_20261008",
        "audit_error_coverage_training_v3_20261004": "audit_deployment_error_training_20261008",
        "verify_error_coverage_v3_20261004": "verify_deployment_error_dpo_20261008",
    }
    created = []
    for source, dest in mapping.items():
        text = (ROOT / "scripts" / (source + ".py")).read_text()
        for before, after in mapping.items():
            text = text.replace(before, after)
        if source == "error_coverage_support_20261004":
            text = text.replace("reports/error-coverage-queue-20261004", "reports/deployment-error-queue-20261008").replace("REPORT=ROOT/'reports/error-coverage-20261004'", "REPORT=ROOT/'reports/deployment-error-dpo-20261008'").replace("configs/error_coverage_20261004.json", "configs/deployment_error_dpo_20261008.json").replace("OLD_REPORT=ROOT/'reports/coverage-accum-20261003'", "OLD_REPORT=ROOT/'reports/error-coverage-20261004'").replace("data/prepared/ek2-error-coverage-v3-20261004", "data/prepared/ek2-deployment-errors-v1-20261008").replace("from independent_replay_support_20261004 import check_frozen as previous", "from error_coverage_low_lr_support_20261006 import check_frozen as previous")
        if source == "run_error_coverage_20261004":
            text = text.replace("total=14", "total=spec['new_pairs']").replace("len(new_cache_probes)==14", "len(new_cache_probes)==spec['new_pairs']").replace("len(new_pairs)==14", "len(new_pairs)==spec['new_pairs']").replace("'new14_cache_probes'", "'new_cache_probes'").replace("pass_number=1+(step-1)//(spec['pairs']//2)", "pass_number=1+((step-1)*2)//spec['pairs'],pass_numbers=[1+(2*(step-1)+j)//spec['pairs'] for j in range(2)]")
        if source == "decode_error_coverage_20261004":
            text = text.replace("from run_valid_comparison import generate", "from generate_deployment_errors_20261008 import generate_preserving_failure")
            text = text.replace("result=generate(model,tok,row['tokens'],512)", "result=generate_preserving_failure(mx,model,tok,row['tokens'])")
            marker = "        if i%50==0:event"
            assert marker in text
            text = text.replace(marker, "        if result['failure_traceback']:\n            raise RuntimeError('Full partial tokens and exception retained; stop without omitted outputs.')\n" + marker)
        if source in ["analyze_error_coverage_20261004", "verify_error_coverage_v3_20261004", "audit_error_coverage_training_v3_20261004"]:
            text = text.replace("expanded58_dpo", "deployment53_dpo")
        if source == "analyze_error_coverage_20261004":
            text = text.replace("(key,'batch2_dpo')])", "(key,'batch2_dpo'),(key,'expanded58_dpo')])")
            for old in ["aggregate['COMET']['batch2_dpo']", "aggregate['BLEU']['batch2_dpo']", "deployment53_dpo_minus_batch2_dpo"]:
                text = text.replace(old, old.replace("batch2_dpo", "expanded58_dpo"))
            text = text.replace("Exploratory58-pair data coverage comparison;44 updates/88 exposures match control, but tokens/repetition/negative mining policy differ.", "Exploratory53 versus58 real-pair deployment data replacement; sameG750/LR/44 updates88 exposures, unequal unique counts/tokens/repetition/mining policies.")
            marker = "    from grpo_reward_worker import Scorer"
            assert marker in text
            text = text.replace(marker, "    assert not any(v['overflow'] for v in capacities.values()), 'New full text exceeds COMET capacity; preserve all text and repair a versioned scorer before continuing.'\n" + marker)
        if source == "audit_error_coverage_training_v3_20261004":
            text = text.replace("len(pairs)==58", "len(pairs)==spec['pairs']").replace("len({p['segment_id'] for p in exposures})==58", "len({p['segment_id'] for p in exposures})==spec['pairs']").replace("=={'legacy44':66,'new14':22}", "==spec['exposure_origins']").replace("=={2:30,1:28}", "=={int(k):v for k,v in spec['frequency_counts'].items()}").replace("len(ref)==58 and len(cache['new14_cache_probes'])==14", "len(ref)==spec['pairs'] and len(cache['new_cache_probes'])==spec['new_pairs']").replace("pair['coverage_origin']=='new14'", "pair['coverage_origin']=='deployment_greedy9'").replace("abs(record['learning_rate']-1e-6)", "abs(record['learning_rate']-cfg['learning_rate'])").replace("{'chosen':7557,'rejected':7312}", "{'chosen':spec['chosen_tokens_total'],'rejected':spec['rejected_tokens_total']}").replace("len(identity['files'])>=4", "len(identity['files'])==cfg['expected_single_probe_count']").replace("len(accumulation['files'])>=3", "len(accumulation['files'])==cfg['expected_accumulation_probe_count']").replace("result['chosen_tokens']==7557", "result['chosen_tokens']==spec['chosen_tokens_total']").replace("result['optimized_rejected_tokens']==7312", "result['optimized_rejected_tokens']==spec['rejected_tokens_total']").replace("'pairs':58", "'pairs':spec['pairs']").replace("'new14_reference_cache_finite'", "'new9_reference_cache_finite'")
        if source == "run_error_coverage_queue_20261004":
            text = text.replace("        ('decode_dev',", "        ('training_audit',EVAL,'verify_deployment_error_dpo_20261008.py',['--training-only']),\n        ('decode_dev',")
            text = text.replace("    state.update(stage='COMPUTE_COMPLETE_PENDING_INDEPENDENT_AUDIT_AND_ARCHIVE'", "    subprocess.run([str(EVAL),str(ROOT/'scripts/verify_deployment_error_dpo_20261008.py')],cwd=ROOT,check=True)\n    state.update(stage='COMPUTE_AND_INDEPENDENT_AUDIT_COMPLETE_ARCHIVE_PENDING'")
        text = text.replace("Fixed44-update,58-real-pair DPO", "Fixed44-update,53-real-pair deployment-greedy DPO").replace("fixed expanded58 DPO endpoint", "fixed deployment53 DPO endpoint").replace("actual58-pair44-update", "actual53-pair44-update")
        out = ROOT / "scripts" / (dest + ".py")
        assert not out.exists()
        compile(text, str(out), "exec")
        with out.open("x") as f:
            f.write(text)
        created.append(out)
    doc = ROOT / "docs/32-部署式真实错误替换DPO.md"
    with doc.open("x") as f:
        f.write('# 部署式真实错误替换DPO\n\n训练前登记。完整读64条训练侧原文/项目译文，30条准入、34条隔离。两冻结现有模型以同prompt/native greedy/max512产生60条完整输出，全部阅读；9个不同词条有充分源文依据，其中5长文、3明确角色/条件问题。保留所有不足以判断的样例，不以术语词面或自动旗标替代语义证据；助手判断不是人工金标，未进行实际游戏UI确认。\n\n保留原44对，替换上一轮采样14为本轮真实greedy9，合计53。原G750重新起跑，LR1e-6、beta0.1、全32层rank16/scale20、freshAdam，FP32/TF32=0，平均两条未裁剪梯度后一次clip1；44更新/88曝光，按同semantic42规则排序，第一遍53条全见，前35条再见。不称完整两轮；token、数据量、重复频率和负例生成政策均变化，不能归因为独立单因素策略优势。22只诊断，44固定端点，原C/D/F等不改。\n\n旧44可微图参考常量与历史token逐项相同，9新参考从同value_and_grad辅助图求得；短长单对/累积梯度身份、有限梯度、保存重载/重置与首步完全重放需实跑通过，登记不称GPU已验证。然后完整200开发COMET/BLEU/chrF，冻结决定后才全已暴露300，复用原58/44与DeepSeek十轮缓存。任何新评分容量失败都保留全文并停止该评分尝试，另建版本修复，不截断、省略或伪造分数。challenge正文封存，仅检查身份元数据；全部曲线/原始数据/译文/分数/人工评价空栏后续追加Excel，经保留核查和实际视觉检查后才算留档。\n')
    with (QUEUE / "README_ZH.md").open("x") as f:
        f.write('# 53对部署式真实错误DPO有限队列\n\n协议见docs/32与configs/deployment_error_dpo_20261008.json。CPU数据/格式/哈希隔离已检查；登记时GPU NOT RUN。顺序：技术检查→固定44更新→独立CPU训练审计→开发200生成及完整评分/冻结决定→已暴露300生成及完整评分→500输出/指标独立审计。计算后仍须实际图表与主Excel留档。用户已授权线程每20分钟推进，已有健康任务不重复启动；本队列自身只有限执行一次。无API/下载/外发，挑战正文封存。\n')
    freeze_paths = [PROTOCOL, doc, QUEUE / "data-preflight.json", QUEUE / "legacy-origin-crosswalk.json", QUEUE / "case-review-plan.json", *created, Path(__file__), ROOT / "scripts/generate_deployment_errors_20261008.py", ROOT / "scripts/audit_deployment_generation_20261008.py", MINING / "mining-audit.json", *[Path(p["path"]) for p in audit["files"]], *[Path(p["path"]) for p in cfg["frozen_data"]], *[ROOT / "reports/error-coverage-20261004" / rel for rel in ["summary.json", "independent-audit.json", "dev200.comparison.json", "regression300.comparison.json"]]]
    save(QUEUE / "freeze.json", {"status": "FROZEN_BEFORE_GPU", "utc": utc(), "files": list({str(p): item(p) for p in freeze_paths}.values())}, exclusive=True)
    save(QUEUE / "state.json", {"utc": utc(), "stage": "DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN", "pid": None, "thread_heartbeat": "automation-2", "automatic_monitoring": False}, exclusive=True)
    verify(read(QUEUE / "freeze.json")["files"])
    with (ROOT / "docs/13-持续训练与筛选记录.md").open("a") as f:
        f.write('\n\n## ' + utc() + ' 部署式9新对与53对DPO登记\n\n两组greedy共60条全部正常EOS、无空译/cap，峰值4.142GiB；实际完整读完并逐条记录60决策，选9个不同词条、5长文、3明确角色/条件（成本工具条件/教义解释者/授予住房武器论元）。其余歧义、措辞与附加tooltip未充数。CPU原始token读回、SHA、9负例/原译不改写、64候选及53训练的ID/组/NFKC评测隔离均PASS；challenge正文未读。\n\n已另建53数据/协议：原44完全保留，仅来源分类有原值对照，9替换采样14；同G750/LR1e-6/44更新88曝光，53唯一/前35重复，token与频率实际记录。22仅诊断44固定；GPU技术检查与正式训练尚NOT RUN，不宣称验证或效果。有限队列将串行训练→CPU审计→200开发冻结决定→已暴露300→500独立审计；主Excel114页196图尚未修改，图表/评价栏留档仍待完成。\n')
    state = read(ROOT / "status.json")
    state.update(stage="DEPLOYMENT_ERROR_DPO_PREPARED_GPU_NOT_RUN", active_run=None, active_runs=[], updated_date=utc()[:10], updated_utc=utc())
    state["deployment_error_mining"].update(status="FULL60_OUTPUT_REVIEW_9_PAIRS_GATE_PASS_NOT_HUMAN_GOLD", new_model_outputs=60, selected_new_pairs=9, selected_long80=5, selected_role_or_condition=3, new_training_updates=0)
    state["deployment_error_dpo"] = {"status": "PREPARED_GPU_NOT_RUN", "report": str(REPORT.relative_to(ROOT)), "queue": str(QUEUE.relative_to(ROOT)), "protocol": item(PROTOCOL), "package": str(PACKAGE.relative_to(ROOT)), "new_API_calls": 0, "challenge_opened": False, **stats}
    save(ROOT / "status.json", state)
    print({"status": "CPU_PREPARED_FROZEN_GPU_NOT_RUN", "frozen_files": len(freeze_paths), **stats}, flush=True)


if __name__ == "__main__":
    main()
