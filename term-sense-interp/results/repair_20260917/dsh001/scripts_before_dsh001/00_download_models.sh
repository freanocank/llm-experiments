#!/usr/bin/env bash
# 顺序下载 Qwen2.5 base 模型，失败自动重试，可反复执行（幂等）。
#
# 用法：
#   ./scripts/00_download_models.sh                     # 走本地代理 7890（默认，实测最快）
#   ROUTE=mirror ./scripts/00_download_models.sh        # 走 hf-mirror 镜像（代理挂掉时用）
#   ROUTE=direct ./scripts/00_download_models.sh        # 直连（约 0.3MB/s，仅救急）
#   MODELS="Qwen/Qwen2.5-1.5B" ./scripts/00_download_models.sh
set -u
ROUTE="${ROUTE:-proxy}"
case "$ROUTE" in
  proxy)  export https_proxy=http://127.0.0.1:7890 http_proxy=http://127.0.0.1:7890 ;;
  mirror) export HF_ENDPOINT=https://hf-mirror.com ;;
  direct) unset https_proxy http_proxy 2>/dev/null || true ;;
esac
MODELS="${MODELS:-Qwen/Qwen2.5-1.5B Qwen/Qwen2.5-7B Qwen/Qwen2.5-14B}"
MAX_RETRY="${MAX_RETRY:-12}"
echo "route=$ROUTE models=[$MODELS]"

for m in $MODELS; do
  ok=0
  for i in $(seq 1 "$MAX_RETRY"); do
    if hf download "$m" --exclude "*.gguf" "*.pth" "*.msgpack" "*.h5" >/dev/null 2>&1; then
      echo "DONE $m (attempt $i)"; ok=1; break
    fi
    echo "retry $m attempt=$i"; sleep 10
  done
  [ "$ok" = 0 ] && echo "FAILED $m"
done
echo "=== cache ==="; du -sh ~/.cache/huggingface/hub/models--Qwen--* 2>/dev/null
echo ALL_DOWNLOADS_FINISHED
