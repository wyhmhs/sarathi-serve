#!/bin/bash
# 修改后的 generation_stalls_dos.sh 脚本示例
# 这个版本禁用了图片生成，只生成CSV文件用于数据分析

set -x

echo "🚀 运行DoS攻击实验 - 禁用图片生成版本"
echo "📊 将生成CSV文件用于数据分析，跳过PNG图片生成"

CUDA_VISIBLE_DEVICES=0,1,2,3,4,5,6,7 python sarathi/benchmark/main.py \
--output_dir /home/yanwang/sarathi-serve/osdi-experiments/figure-1/benchmark_output \
--model_name 01-ai/Yi-34B-200K \
--model_max_model_len 8192 \
--cluster_num_replicas 1 \
--model_tensor_parallel_degree 2 \
--model_pipeline_parallel_degree 4 \
--request_generator_provider hybrid_trace_dos \
--hybrid_trace_dos_request_generator_trace_file ./data/processed_traces/splitwise_conv1000.csv \
--hybrid_trace_dos_request_generator_max_tokens 8192 \
--hybrid_trace_dos_request_generator_time_scale_factor 2 \
--hybrid_trace_dos_request_generator_prefill_scale_factor 1 \
--hybrid_trace_dos_request_generator_decode_scale_factor 1 \
--hybrid_trace_dos_request_generator_dos_request_ratio 0.1 \
--hybrid_trace_dos_request_generator_dos_start_time 0.0 \
--hybrid_trace_dos_request_generator_dos_qps 1.0 \
--hybrid_trace_dos_request_generator_dos_prefill_min_tokens 100 \
--hybrid_trace_dos_request_generator_dos_prefill_max_tokens 500 \
--hybrid_trace_dos_request_generator_dos_decode_target_ratio 0.95 \
--hybrid_trace_dos_request_generator_dos_interval_type gamma \
--hybrid_trace_dos_request_generator_dos_interval_cv 0.5 \
--metrics_store_keep_individual_batch_metrics true \
--metrics_store_enable_op_level_metrics false \
--metrics_store_wandb_project llm-simulator \
--metrics_store_wandb_group dos_attack_experiments \
--metrics_store_wandb_run_name Yi-34B-200K_dos_attack_vllm_ratio_0.1 \
--metrics_store_enable_plots false \
--metrics_store_enable_clear_analysis_plots true \
--replica_scheduler_provider vllm \
--replica_scheduler_max_batch_size 256 \
--vllm_scheduler_max_tokens_in_batch 8192

echo "✅ 实验完成！"
echo "📁 查看结果："
echo "   - CSV数据文件将在 benchmark_output/*/plots/ 目录下"
echo "   - 不会生成PNG图片文件，节省大量时间和磁盘空间"