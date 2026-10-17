#!/bin/bash
# 等 7B-Instruct 下载到目标字节数，然后立刻跑 instruct 提取。
# 为什么需要：下载完成时刻不确定，人工盯会浪费一整轮；而且
# 02_extract_instruct 对**不完整**的 safetensors 会报出与"缺依赖"极像的错误（P33 同类）。
# 判据是**字节数严格等于服务端声明值**，不是"文件存在"。
set -u
cd "$(dirname "$0")/.." || exit 1
MODEL_PATH="${LOCAL_MODEL_ROOT:-$HOME/Models}/local/Qwen2.5-7B-Instruct"
F="$MODEL_PATH/model-00004-of-00004.safetensors"
TARGET=3556377672
echo "[watcher] 等待 $F 达到 $TARGET 字节..."
while true; do
  s=$(stat -f %z "$F" 2>/dev/null || echo 0)
  if [ "$s" -ge "$TARGET" ]; then echo "[watcher] ✅ 下载完成 ($s)"; break; fi
  echo "[watcher] $(date +%H:%M:%S) $s / $TARGET ($(( s * 100 / TARGET ))%)"
  sleep 120
done
# 内存门槛：7B 整词口径跑批此时可能还没结束，而 MPS 显存与内存是同一池子。
# 实测 7B(bf16) 单跑约 15GB，两个并发会直接进 swap（swap 只有 8GB）。
echo "[watcher] 等待内存余量 ≥ 12GB（避免与整词口径跑批撞车）..."
while true; do
  free_mb=$(vm_stat | awk '/Pages free/ {gsub(/\./,"",$3); print int($3*16384/1048576)}')
  if [ "${free_mb:-0}" -ge 12288 ]; then echo "[watcher] ✅ 空闲 ${free_mb}MB"; break; fi
  echo "[watcher] $(date +%H:%M:%S) 空闲 ${free_mb}MB < 12GB，等待"
  sleep 60
done
echo "[watcher] 启动 7B-Instruct 提取 $(date +%H:%M:%S)"
.venv/bin/python scripts/02_extract_instruct.py \
  --model "$MODEL_PATH" --tag exp224-7b-instruct \
  --dtype bfloat16 > results/logs/i7b.log 2>&1
echo "[watcher] 7B-Instruct 提取结束 exit=$? $(date +%H:%M:%S)"
echo "WATCHER_DONE"
