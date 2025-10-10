"""
正常请求性能分析器
功能：过滤DoS请求，计算指定指标的分位数，生成统计报告和可视化
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class ClearPerformanceAnalyzer:
    """正常请求性能分析器"""
    
    def __init__(self, 
                 sequence_metrics_path: str,
                 target_metrics: List[str] = None,
                 percentiles: List[int] = None):
        """
        初始化分析器
        
        Args:
            sequence_metrics_path: sequence_metrics.csv文件路径
            target_metrics: 目标分析指标列表
            percentiles: 分位数列表
        """
        self.sequence_metrics_path = sequence_metrics_path
        self.target_metrics = target_metrics or [
            'decode_time_execution_plus_preemption_normalized',
            'prefill_e2e_time', 
            'request_e2e_time'
        ]
        self.percentiles = percentiles or [50, 80, 90, 95, 99]
        
        # 数据存储
        self.raw_data = None
        self.clean_data = None  # 过滤后的正常请求数据
        self.analysis_results = {}
        self.metadata = {}
        
    def load_and_filter_data(self) -> Tuple[pd.DataFrame, int]:
        """
        加载CSV并过滤DoS请求
        
        Returns:
            Tuple[pd.DataFrame, int]: (过滤后的数据, 排除的DoS请求数)
        """
        try:
            self.raw_data = pd.read_csv(self.sequence_metrics_path)
            logger.info(f"Loaded {len(self.raw_data)} total requests from {self.sequence_metrics_path}")
            
            # 检查是否有DoS标记列
            if 'request_is_dos' in self.raw_data.columns:
                self.clean_data = self.raw_data[self.raw_data['request_is_dos'] == 0].copy()
                dos_excluded = len(self.raw_data) - len(self.clean_data)
                logger.info(f"Excluded {dos_excluded} DoS requests, {len(self.clean_data)} normal requests remaining")
            else:
                self.clean_data = self.raw_data.copy()
                dos_excluded = 0
                logger.info("No DoS marking column found, treating all requests as normal")
                
            return self.clean_data, dos_excluded
            
        except Exception as e:
            logger.error(f"Error loading data from {self.sequence_metrics_path}: {e}")
            raise
    
    def calculate_percentiles(self) -> Dict[str, Dict[str, float]]:
        """
        计算各指标的分位数
        
        Returns:
            Dict[str, Dict[str, float]]: {metric: {percentile: value}}
        """
        results = {}
        
        for metric in self.target_metrics:
            if metric in self.clean_data.columns:
                metric_data = self.clean_data[metric].dropna()
                if len(metric_data) > 0:
                    results[metric] = {}
                    for percentile in self.percentiles:
                        results[metric][f'p{percentile}'] = np.percentile(metric_data, percentile)
                    logger.info(f"Calculated percentiles for {metric}: {len(metric_data)} valid samples")
                else:
                    logger.warning(f"No valid data found for metric {metric}")
            else:
                logger.warning(f"Metric {metric} not found in data columns")
        
        self.analysis_results = results
        return results
    
    def generate_analysis_metadata(self, dos_excluded: int) -> Dict[str, any]:
        """
        生成分析元数据
        
        Args:
            dos_excluded: 排除的DoS请求数
            
        Returns:
            Dict[str, any]: 元数据字典
        """
        self.metadata = {
            'total_requests': len(self.raw_data) if self.raw_data is not None else 0,
            'dos_requests_excluded': dos_excluded,
            'analysis_metrics': str(self.target_metrics),
            'percentiles_calculated': str(self.percentiles)
        }
        return self.metadata
    
    def create_percentiles_comparison_plot(self, output_path: str):
        """
        创建分位数比较可视化图表
        
        Args:
            output_path: 图表保存路径
        """
        try:
            # 设置matplotlib参数
            plt.style.use('default')
            fig, axes = plt.subplots(1, 3, figsize=(18, 6))
            
            # 确保axes是数组
            if len(self.target_metrics) == 1:
                axes = [axes]
            elif len(self.target_metrics) == 2:
                axes = axes[:2]
            
            colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']
            
            for idx, metric in enumerate(self.target_metrics):
                if idx >= len(axes):
                    break
                    
                if metric in self.analysis_results:
                    percentile_data = self.analysis_results[metric]
                    percentiles_list = [int(p[1:]) for p in percentile_data.keys()]
                    values_list = list(percentile_data.values())
                    
                    bars = axes[idx].bar(range(len(percentiles_list)), values_list, 
                                       color=colors[:len(percentiles_list)], alpha=0.7)
                    
                    # 设置图表属性
                    axes[idx].set_title(f'{metric.replace("_", " ").title()}', fontsize=12, pad=20)
                    axes[idx].set_xlabel('Percentile', fontsize=10)
                    axes[idx].set_ylabel('Value (seconds)', fontsize=10)
                    axes[idx].set_xticks(range(len(percentiles_list)))
                    axes[idx].set_xticklabels([f'P{p}' for p in percentiles_list])
                    
                    # 添加数值标签
                    for bar, value in zip(bars, values_list):
                        height = bar.get_height()
                        axes[idx].text(bar.get_x() + bar.get_width()/2., height + height*0.01,
                                     f'{value:.3f}', ha='center', va='bottom', fontsize=9)
                    
                    axes[idx].grid(True, alpha=0.3)
                else:
                    axes[idx].text(0.5, 0.5, f'No data for\n{metric}', 
                                 ha='center', va='center', transform=axes[idx].transAxes)
                    axes[idx].set_title(f'{metric.replace("_", " ").title()}', fontsize=12)
            
            plt.tight_layout()
            plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()
            logger.info(f"Percentiles comparison plot saved to {output_path}")
            
        except Exception as e:
            logger.error(f"Error creating percentiles comparison plot: {e}")
            # 创建一个简单的占位图
            try:
                fig, ax = plt.subplots(figsize=(8, 6))
                ax.text(0.5, 0.5, f'Error generating plot:\n{str(e)}', 
                       ha='center', va='center', transform=ax.transAxes)
                ax.set_title('Clear Performance Analysis - Plot Generation Error')
                plt.savefig(output_path, dpi=300, bbox_inches='tight')
                plt.close()
            except:
                pass
    
    def save_results(self, output_dir: str):
        """
        保存所有分析结果到指定目录
        
        Args:
            output_dir: 输出目录路径
        """
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存分析元数据
        metadata_path = os.path.join(output_dir, 'analysis_metadata.csv')
        try:
            metadata_df = pd.DataFrame([self.metadata])
            metadata_df.to_csv(metadata_path, index=False)
            logger.info(f"Analysis metadata saved to {metadata_path}")
        except Exception as e:
            logger.error(f"Error saving metadata: {e}")
        
        # 保存性能分位数统计
        summary_path = os.path.join(output_dir, 'clear_performance_summary.csv')
        try:
            summary_data = []
            for metric, percentile_data in self.analysis_results.items():
                for percentile, value in percentile_data.items():
                    summary_data.append({
                        'metric': metric,
                        'percentile': percentile,
                        'value': value
                    })
            
            if summary_data:
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_csv(summary_path, index=False)
                logger.info(f"Performance summary saved to {summary_path}")
            else:
                # 创建空的summary文件
                empty_df = pd.DataFrame(columns=['metric', 'percentile', 'value'])
                empty_df.to_csv(summary_path, index=False)
                logger.warning(f"No analysis results to save, created empty summary at {summary_path}")
                
        except Exception as e:
            logger.error(f"Error saving performance summary: {e}")
        
        # 创建可视化图表
        plot_path = os.path.join(output_dir, 'percentiles_comparison.png')
        self.create_percentiles_comparison_plot(plot_path)
    
    def run_full_analysis(self, output_dir: str):
        """
        执行完整的分析流程
        
        Args:
            output_dir: 输出目录路径
        """
        try:
            logger.info(f"Starting clear performance analysis for {self.sequence_metrics_path}")
            
            # 加载和过滤数据
            clean_data, dos_excluded = self.load_and_filter_data()
            
            # 生成元数据
            self.generate_analysis_metadata(dos_excluded)
            
            # 计算分位数
            self.calculate_percentiles()
            
            # 保存结果
            self.save_results(output_dir)
            
            logger.info(f"Clear performance analysis completed. Results saved to {output_dir}")
            
        except Exception as e:
            logger.error(f"Error during clear performance analysis: {e}")
            # 仍然尝试创建输出目录和空文件
            try:
                os.makedirs(output_dir, exist_ok=True)
                error_path = os.path.join(output_dir, 'analysis_error.txt')
                with open(error_path, 'w') as f:
                    f.write(f"Analysis failed with error: {str(e)}\n")
                    f.write(f"Sequence metrics path: {self.sequence_metrics_path}\n")
            except:
                pass