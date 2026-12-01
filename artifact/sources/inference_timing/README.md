# Inference v4.0 timing configuration
`mlperf_v4.0_mlperf.conf` is github.com/mlcommons/inference `mlperf.conf` at tag v4.0, fetched 2026-11-29.
It supports the Table I clause "(GPT-J kept a whole-query limit)": `gptj.Server.target_latency = 20000` (ms, whole query),
while `llama2-70b.*.use_token_latencies = 1` tracks TTFT and TPOT. The frozen v6.1 rules (data/raw) give Llama 2 70B's
TTFT/TPOT limits and no longer list GPT-J.
