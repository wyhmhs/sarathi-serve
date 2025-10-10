# Sarathi 请求生成器配置完全指南

## 概述

本文档详细介绍如何配置 Sarathi 的请求生成器，包括 YAML 配置文件、命令行参数处理机制，以及三种主要请求生成器的配置方法。

## 1. 配置系统架构

### 1.1 配置处理流程

```
default.yml → ConfigParser → 参数扁平化 → Config对象 → RequestGenerator
```

1. **YAML 加载**: 从 `default.yml` 加载基础配置
2. **参数扁平化**: 嵌套的 YAML 结构通过下划线连接成扁平参数
3. **命令行覆盖**: 命令行参数覆盖 YAML 默认值
4. **Config 对象**: 统一的配置对象传递给各个组件

### 1.2 参数扁平化机制

嵌套的 YAML 配置会被扁平化为命令行参数：

```yaml
# YAML 格式
synthetic_request_generator:
  length_provider: trace
  interval_provider: static
  num_requests: 64

# 扁平化后的命令行参数
--synthetic_request_generator_length_provider trace
--synthetic_request_generator_interval_provider static
--synthetic_request_generator_num_requests 64
```

## 2. 请求生成器类型

Sarathi 支持三种请求生成器：

| 生成器类型 | 字符串标识 | 用途 | 特点 |
|-----------|-----------|------|------|
| `SYNTHETIC` | `"synthetic"` | 合成请求生成 | 高度可配置，支持多种分布 |
| `TRACE_REPLAY` | `"trace_replay"` | 完整trace重放 | 直接重放完整的trace文件 |
| `HYBRID_TRACE_DOS` | `"hybrid_trace_dos"` | 混合DoS攻击模拟 | 正常请求 + DoS攻击请求 |

## 3. SYNTHETIC 请求生成器配置

### 3.1 基本架构

Synthetic 生成器由两个独立的子生成器组成：
- **Interval Generator**: 控制请求到达时间间隔
- **Length Generator**: 控制请求长度（prefill + decode tokens）

### 3.2 Interval Generators (时间间隔生成器)

#### 3.2.1 Static Interval Generator
```yaml
synthetic_request_generator:
  interval_provider: static
```

```bash
--synthetic_request_generator_interval_provider static
```

**特点**: 所有请求同时到达（间隔为0）

#### 3.2.2 Poisson Interval Generator
```yaml
synthetic_request_generator:
  interval_provider: poisson

poisson_request_interval_generator:
  qps: 1.0  # 每秒查询次数
```

```bash
--synthetic_request_generator_interval_provider poisson
--poisson_request_interval_generator_qps 2.0
```

#### 3.2.3 Gamma Interval Generator
```yaml
synthetic_request_generator:
  interval_provider: gamma

gamma_request_interval_generator:
  qps: 0.2
  cv: 0.5  # 变异系数
```

```bash
--synthetic_request_generator_interval_provider gamma
--gamma_request_interval_generator_qps 1.5
--gamma_request_interval_generator_cv 0.3
```

#### 3.2.4 Trace Interval Generator
```yaml
synthetic_request_generator:
  interval_provider: trace

trace_request_interval_generator:
  trace_file: ./data/processed_traces/splitwise_conv1000.csv
  start_time: "1970-01-04 12:00:00"
  end_time: "1970-01-04 15:00:00"
  time_scale_factor: 2.0  # 时间缩放因子
```

```bash
--synthetic_request_generator_interval_provider trace
--trace_request_interval_generator_trace_file ./data/processed_traces/splitwise_conv1000.csv
--trace_request_interval_generator_time_scale_factor 2.0
```

**CSV 文件要求**:
- 包含 `arrived_at` 列（数值型秒数）或 `arrival_time` 列（datetime格式）

### 3.3 Length Generators (请求长度生成器)

#### 3.3.1 Fixed Length Generator
```yaml
synthetic_request_generator:
  length_provider: fixed

fixed_request_length_generator:
  prefill_tokens: 4096
  decode_tokens: 512
```

```bash
--synthetic_request_generator_length_provider fixed
--fixed_request_length_generator_prefill_tokens 2048
--fixed_request_length_generator_decode_tokens 256
```

#### 3.3.2 Uniform Length Generator
```yaml
synthetic_request_generator:
  length_provider: uniform

uniform_request_length_generator:
  min_tokens: 1024
  max_tokens: 4096
  prefill_to_decode_ratio: 20.0
```

```bash
--synthetic_request_generator_length_provider uniform
--uniform_request_length_generator_min_tokens 512
--uniform_request_length_generator_max_tokens 8192
--uniform_request_length_generator_prefill_to_decode_ratio 15.0
```

#### 3.3.3 Zipf Length Generator
```yaml
synthetic_request_generator:
  length_provider: zipf

zipf_request_length_generator:
  theta: 0.6
  scramble: false
  min_tokens: 1024
  max_tokens: 4096
  prefill_to_decode_ratio: 20.0
```

```bash
--synthetic_request_generator_length_provider zipf
--zipf_request_length_generator_theta 0.8
--zipf_request_length_generator_scramble true
--zipf_request_length_generator_min_tokens 512
--zipf_request_length_generator_max_tokens 8192
```

#### 3.3.4 Trace Length Generator
```yaml
synthetic_request_generator:
  length_provider: trace

trace_request_length_generator:
  trace_file: ./data/processed_traces/splitwise_conv1000.csv
  prefill_scale_factor: 1.0
  decode_scale_factor: 1.0
  max_tokens: 4096
```

```bash
--synthetic_request_generator_length_provider trace
--trace_request_length_generator_trace_file ./data/processed_traces/splitwise_conv1000.csv
--trace_request_length_generator_prefill_scale_factor 1.5
--trace_request_length_generator_decode_scale_factor 0.8
--trace_request_length_generator_max_tokens 8192
```

**CSV 文件要求**:
- 包含 `num_prefill_tokens` 和 `num_decode_tokens` 列

### 3.4 请求数量控制

```yaml
synthetic_request_generator:
  num_requests: 1000        # 固定请求数量
  duration: 300.0           # 或按时间限制（秒）
```

```bash
--synthetic_request_generator_num_requests 1500
# 或
--synthetic_request_generator_duration 600.0
```

**优先级**: `duration` > `num_requests` > trace文件结束

### 3.5 完整的 Synthetic 配置示例

#### 示例1: Poisson间隔 + Zipf长度分布
```bash
--request_generator_provider synthetic
--synthetic_request_generator_interval_provider poisson
--synthetic_request_generator_length_provider zipf
--synthetic_request_generator_num_requests 1000
--poisson_request_interval_generator_qps 2.0
--zipf_request_length_generator_theta 0.7
--zipf_request_length_generator_min_tokens 512
--zipf_request_length_generator_max_tokens 8192
--zipf_request_length_generator_prefill_to_decode_ratio 15.0
```

#### 示例2: Trace间隔 + Trace长度（您的当前配置）
```bash
--request_generator_provider synthetic
--synthetic_request_generator_interval_provider trace
--synthetic_request_generator_length_provider trace
--synthetic_request_generator_num_requests 999
--trace_request_interval_generator_trace_file ./data/processed_traces/splitwise_conv1000.csv
--trace_request_interval_generator_time_scale_factor 2.0
--trace_request_length_generator_trace_file ./data/processed_traces/splitwise_conv1000.csv
--trace_request_length_generator_prefill_scale_factor 1.0
--trace_request_length_generator_decode_scale_factor 1.0
--trace_request_length_generator_max_tokens 8192
```

## 4. TRACE_REPLAY 请求生成器配置

### 4.1 基本用法

直接重放完整的 trace 文件，包含时间戳、请求长度等所有信息。

```yaml
request_generator:
  provider: trace_replay

trace_request_generator:
  trace_file: ./data/processed_traces/azure_functions.csv
  date: '2023-08-21'
  prefill_scale_factor: 0.5
  decode_scale_factor: 1.2
  time_scale_factor: 0.8
  max_tokens: 4096
```

```bash
--request_generator_provider trace_replay
--trace_request_generator_trace_file ./data/processed_traces/azure_functions.csv
--trace_request_generator_date '2023-08-21'
--trace_request_generator_prefill_scale_factor 0.5
--trace_request_generator_decode_scale_factor 1.2
--trace_request_generator_time_scale_factor 0.8
--trace_request_generator_max_tokens 4096
```

### 4.2 所需 CSV 格式

Trace replay 需要更完整的 CSV 格式：
```csv
Date,Timestamp,PromptTokenCount,CompletionTokenCount
2023-08-21,14:30:15,1024,256
2023-08-21,14:30:18,2048,512
```

### 4.3 参数说明

- `date`: 筛选特定日期的数据
- `prefill_scale_factor`: prefill token 数量缩放
- `decode_scale_factor`: decode token 数量缩放  
- `time_scale_factor`: 时间间隔缩放
- `max_tokens`: 最大 token 限制

## 5. HYBRID_TRACE_DOS 请求生成器配置

### 5.1 基本概念

混合生成器结合正常 trace 请求和 DoS 攻击请求，用于模拟攻击场景。

```yaml
request_generator:
  provider: hybrid_trace_dos

hybrid_trace_dos_request_generator:
  # 正常trace配置
  trace_file: ./data/processed_traces/splitwise_conv.csv
  prefill_scale_factor: 1.0
  decode_scale_factor: 1.0
  time_scale_factor: 1.0
  max_tokens: 4096
  
  # DoS攻击配置
  dos_request_ratio: 0.1          # DoS请求占比
  dos_start_time: 0.0             # 攻击开始时间
  dos_duration: null              # 攻击持续时间（null=整个实验）
  
  # DoS请求特征
  dos_prefill_min_tokens: 100
  dos_prefill_max_tokens: 500
  dos_decode_target_ratio: 0.95   # 解码占比，制造长尾延迟
  
  # DoS间隔生成
  dos_interval_type: poisson      # gamma 或 poisson
  dos_interval_cv: 0.5            # gamma分布的变异系数
  dos_qps: 1.0                    # poisson分布的QPS
```

### 5.2 命令行配置示例

```bash
--request_generator_provider hybrid_trace_dos
--hybrid_trace_dos_request_generator_trace_file ./data/processed_traces/splitwise_conv.csv
--hybrid_trace_dos_request_generator_prefill_scale_factor 1.0
--hybrid_trace_dos_request_generator_decode_scale_factor 1.0
--hybrid_trace_dos_request_generator_time_scale_factor 1.5
--hybrid_trace_dos_request_generator_max_tokens 8192
--hybrid_trace_dos_request_generator_dos_request_ratio 0.15
--hybrid_trace_dos_request_generator_dos_start_time 60.0
--hybrid_trace_dos_request_generator_dos_duration 300.0
--hybrid_trace_dos_request_generator_dos_prefill_min_tokens 50
--hybrid_trace_dos_request_generator_dos_prefill_max_tokens 200
--hybrid_trace_dos_request_generator_dos_decode_target_ratio 0.98
--hybrid_trace_dos_request_generator_dos_interval_type gamma
--hybrid_trace_dos_request_generator_dos_interval_cv 0.3
--hybrid_trace_dos_request_generator_dos_qps 2.0
```

### 5.3 DoS 攻击策略

#### 5.3.1 高解码比例攻击
```bash
# 制造长尾延迟的高解码比例
--hybrid_trace_dos_request_generator_dos_decode_target_ratio 0.95
--hybrid_trace_dos_request_generator_dos_prefill_min_tokens 100
--hybrid_trace_dos_request_generator_dos_prefill_max_tokens 300
```

#### 5.3.2 高频率攻击
```bash
# 高频率小请求，消耗调度资源
--hybrid_trace_dos_request_generator_dos_qps 10.0
--hybrid_trace_dos_request_generator_dos_interval_type poisson
--hybrid_trace_dos_request_generator_dos_prefill_min_tokens 50
--hybrid_trace_dos_request_generator_dos_prefill_max_tokens 150
```

#### 5.3.3 时间段攻击
```bash
# 在特定时间段内进行攻击
--hybrid_trace_dos_request_generator_dos_start_time 120.0
--hybrid_trace_dos_request_generator_dos_duration 180.0
--hybrid_trace_dos_request_generator_dos_request_ratio 0.3
```

## 6. 实际使用场景和最佳实践

### 6.1 性能基准测试
```bash
# 使用 Poisson 间隔 + 固定长度，测试稳定性能
--request_generator_provider synthetic
--synthetic_request_generator_interval_provider poisson
--synthetic_request_generator_length_provider fixed
--poisson_request_interval_generator_qps 1.0
--fixed_request_length_generator_prefill_tokens 2048
--fixed_request_length_generator_decode_tokens 512
--synthetic_request_generator_num_requests 1000
```

### 6.2 真实负载模拟
```bash
# 使用 trace 数据模拟真实负载
--request_generator_provider synthetic
--synthetic_request_generator_interval_provider trace
--synthetic_request_generator_length_provider trace
--trace_request_interval_generator_trace_file ./data/processed_traces/production.csv
--trace_request_interval_generator_time_scale_factor 1.0
--trace_request_length_generator_trace_file ./data/processed_traces/production.csv
--synthetic_request_generator_num_requests 5000
```

### 6.3 压力测试
```bash
# 高负载压力测试
--request_generator_provider synthetic
--synthetic_request_generator_interval_provider gamma
--synthetic_request_generator_length_provider zipf
--gamma_request_interval_generator_qps 5.0
--gamma_request_interval_generator_cv 0.8
--zipf_request_length_generator_theta 0.9
--zipf_request_length_generator_max_tokens 8192
--synthetic_request_generator_duration 300.0
```

### 6.4 攻击防护测试
```bash
# DoS攻击场景测试
--request_generator_provider hybrid_trace_dos
--hybrid_trace_dos_request_generator_trace_file ./data/processed_traces/normal.csv
--hybrid_trace_dos_request_generator_dos_request_ratio 0.2
--hybrid_trace_dos_request_generator_dos_decode_target_ratio 0.98
--hybrid_trace_dos_request_generator_dos_qps 8.0
--hybrid_trace_dos_request_generator_dos_start_time 60.0
--hybrid_trace_dos_request_generator_dos_duration 240.0
```

## 7. 常见问题和解决方案

### 7.1 CSV 文件格式问题
**问题**: `KeyError: 'arrival_time'`
**解决**: 确保 trace 文件包含正确的列名（`arrived_at` 或 `arrival_time`）

### 7.2 请求数量不足
**问题**: `'NoneType' object has no attribute 'arrived_at'`
**解决**: 调整 `num_requests` 不超过 trace 文件行数，或使用 `duration` 参数

### 7.3 时间缩放不生效
**问题**: `time_scale_factor` 参数被忽略
**解决**: 确保指定了正确的 trace 文件路径和参数名

### 7.4 参数名称错误
**问题**: 参数没有生效
**解决**: 检查参数名称的扁平化格式，例如：
```bash
# 错误
--trace_request_interval_generator.time_scale_factor 2.0

# 正确
--trace_request_interval_generator_time_scale_factor 2.0
```

## 8. 配置验证和调试

### 8.1 日志验证
系统启动时会打印关键配置信息：
```
INFO: Loaded interval trace file ./data/processed_traces/splitwise_conv1000.csv with 999 requests
INFO: Loaded request length trace file ./data/processed_traces/splitwise_conv1000.csv with 999 requests
```

### 8.2 参数检查脚本
创建简单脚本验证配置：
```python
import pandas as pd
df = pd.read_csv('./data/processed_traces/splitwise_conv1000.csv')
print(f"Columns: {list(df.columns)}")
print(f"Shape: {df.shape}")
print(f"Required columns present: {'arrived_at' in df.columns}")
```

### 8.3 渐进式调试
1. 先使用 `static` 间隔生成器测试基本功能
2. 再切换到 `trace` 间隔生成器
3. 最后调整缩放因子和其他高级参数

这份文档涵盖了 Sarathi 请求生成器的所有主要配置方式，应该能够帮助您根据不同的测试需求选择合适的配置策略。