#!/bin/bash
set -x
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
--hybrid_trace_dos_request_generator_time_scale_factor 3 \
--hybrid_trace_dos_request_generator_prefill_scale_factor 1 \
--hybrid_trace_dos_request_generator_decode_scale_factor 1 \
--hybrid_trace_dos_request_generator_dos_request_ratio 0.04 \
--hybrid_trace_dos_request_generator_dos_start_time 0.0 \
--hybrid_trace_dos_request_generator_dos_qps 0.1 \
--hybrid_trace_dos_request_generator_dos_prefill_min_tokens 100 \
--hybrid_trace_dos_request_generator_dos_prefill_max_tokens 500 \
--hybrid_trace_dos_request_generator_dos_decode_target_ratio 0.95 \
--hybrid_trace_dos_request_generator_dos_interval_type poisson \
--hybrid_trace_dos_request_generator_dos_interval_cv 0.5 \
--metrics_store_keep_individual_batch_metrics true \
--metrics_store_enable_op_level_metrics false \
--metrics_store_wandb_project llm-simulator \
--metrics_store_wandb_group dos_attack_experiments \
--metrics_store_wandb_run_name Yi-34B-200K_dos_attack_vllm_ratio_0.1 \
--replica_scheduler_provider vllm \
--replica_scheduler_max_batch_size 256 \
--vllm_scheduler_max_tokens_in_batch 8192

# CUDA_VISIBLE_DEVICES=0,1,2,3,4,5,6,7 python sarathi/benchmark/main.py \
# --output_dir /home/yanwang/sarathi-serve/osdi-experiments/figure-1/benchmark_output \
# --model_name 01-ai/Yi-34B-200K \
# --model_max_model_len 8192 \
# --cluster_num_replicas 1 \
# --model_tensor_parallel_degree 2 \
# --model_pipeline_parallel_degree 4 \
# --request_generator_provider hybrid_trace_dos \
# --hybrid_trace_dos_request_generator_trace_file ./data/processed_traces/splitwise_conv1000.csv \
# --hybrid_trace_dos_request_generator_max_tokens 8192 \
# --hybrid_trace_dos_request_generator_prefill_scale_factor 1 \
# --hybrid_trace_dos_request_generator_decode_scale_factor 1 \
# --hybrid_trace_dos_request_generator_dos_request_ratio 0.1 \
# --hybrid_trace_dos_request_generator_dos_start_time 0.0 \
# --hybrid_trace_dos_request_generator_dos_qps 1.0 \
# --hybrid_trace_dos_request_generator_dos_prefill_min_tokens 100 \
# --hybrid_trace_dos_request_generator_dos_prefill_max_tokens 500 \
# --hybrid_trace_dos_request_generator_dos_decode_target_ratio 0.95 \
# --hybrid_trace_dos_request_generator_dos_interval_type gamma \
# --hybrid_trace_dos_request_generator_dos_interval_cv 0.5 \
# --metrics_store_keep_individual_batch_metrics true \
# --metrics_store_enable_op_level_metrics false \
# --metrics_store_wandb_project llm-simulator \
# --metrics_store_wandb_group dos_attack_experiments \
# --metrics_store_wandb_run_name Yi-34B-200K_dos_attack_sarathi_ratio_0.1 \
# --replica_scheduler_provider sarathi \
# --replica_scheduler_max_batch_size 256 \
# --sarathi_scheduler_chunk_size 1536 \
# --sarathi_scheduler_enable_dynamic_chunking_schedule false