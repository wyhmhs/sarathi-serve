import logging
import random
from typing import List

import pandas as pd

from sarathi.benchmark.entities import Request
from sarathi.benchmark.request_generator.base_request_generator import (
    BaseRequestGenerator,
)
from sarathi.benchmark.request_generator.dos_request_length_generator import (
    DoSRequestLengthGenerator,
)
from sarathi.benchmark.request_generator.request_interval_generator_registry import (
    RequestIntervalGeneratorRegistry,
)

logger = logging.getLogger(__name__)


class HybridTraceDoSRequestGenerator(BaseRequestGenerator):
    """
    Hybrid request generator that combines trace-based requests with DoS attack requests.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Load trace data (similar to TraceReplayRequestGenerator)
        trace_file = getattr(
            self._config, 'hybrid_trace_dos_request_generator_trace_file',
            "data/processed_traces/splitwise_conv.csv"
        )
        self._trace_df = pd.read_csv(trace_file)
        self._prepare_trace_data()
        
        # Initialize DoS request generators
        self._setup_dos_generators()
        
        # Track DoS request generation
        self._dos_request_count = 0
        self._last_dos_time = getattr(
            self._config, 'hybrid_trace_dos_request_generator_dos_start_time', 0.0
        ) or 0.0
        
        dos_ratio = getattr(
            self._config, 'hybrid_trace_dos_request_generator_dos_request_ratio', 0.1
        ) or 0.1
        
        logger.info(
            f"Initialized hybrid generator with {len(self._trace_df)} trace requests "
            f"and {dos_ratio:.1%} DoS request ratio"
        )

    def _prepare_trace_data(self):
        """Prepare trace data similar to TraceReplayRequestGenerator."""
        # Get configuration parameters with defaults
        prefill_scale_factor = getattr(
            self._config, 'hybrid_trace_dos_request_generator_prefill_scale_factor', 1.0
        )
        if prefill_scale_factor is None:
            prefill_scale_factor = 1.0
            
        decode_scale_factor = getattr(
            self._config, 'hybrid_trace_dos_request_generator_decode_scale_factor', 1.0
        )
        if decode_scale_factor is None:
            decode_scale_factor = 1.0
            
        time_scale_factor = getattr(
            self._config, 'hybrid_trace_dos_request_generator_time_scale_factor', 1.0
        )
        if time_scale_factor is None:
            time_scale_factor = 1.0
            
        max_tokens = getattr(
            self._config, 'hybrid_trace_dos_request_generator_max_tokens', 4096
        )
        if max_tokens is None:
            max_tokens = 4096
        
        # Check if we have the expected column names
        if "num_prefill_tokens" in self._trace_df.columns:
            # vidur format
            prefill_col = "num_prefill_tokens"
            decode_col = "num_decode_tokens"
            time_col = "arrived_at"
        else:
            # sarathi format
            prefill_col = "PromptTokenCount"
            decode_col = "CompletionTokenCount"
            time_col = "Time"
            
            # If sarathi format and date filtering is needed
            date = getattr(self._config, 'hybrid_trace_dos_request_generator_date', None)
            if date and "Date" in self._trace_df.columns:
                self._trace_df = self._trace_df[self._trace_df["Date"] == date]
        
        # Scale prefill and decode tokens
        self._trace_df[prefill_col] = (
            self._trace_df[prefill_col] * prefill_scale_factor
        )
        self._trace_df[decode_col] = (
            self._trace_df[decode_col] * decode_scale_factor
        )
        
        # Ensure integer values and minimum constraints
        self._trace_df[prefill_col] = self._trace_df[prefill_col].astype(int).clip(lower=1)
        self._trace_df[decode_col] = self._trace_df[decode_col].astype(int).clip(lower=1)
        
        # Ensure total tokens don't exceed max_tokens
        total_tokens = self._trace_df[prefill_col] + self._trace_df[decode_col]
        diff_tokens = (total_tokens - max_tokens).clip(lower=0)
        self._trace_df[prefill_col] = (
            self._trace_df[prefill_col] - diff_tokens
        ).clip(lower=1)
        
        # Scale time
        self._trace_df[time_col] = (
            self._trace_df[time_col] * time_scale_factor
        )
        
        # Normalize column names for consistency
        if prefill_col != "num_prefill_tokens":
            self._trace_df["num_prefill_tokens"] = self._trace_df[prefill_col]
        if decode_col != "num_decode_tokens":
            self._trace_df["num_decode_tokens"] = self._trace_df[decode_col]
        if time_col != "arrived_at":
            self._trace_df["arrived_at"] = self._trace_df[time_col]

    def _setup_dos_generators(self):
        """Setup DoS request interval and length generators."""
        # DoS interval generator based on config
        dos_interval_type = getattr(
            self._config, 'hybrid_trace_dos_request_generator_dos_interval_type', 'poisson'
        ) or 'poisson'
        
        if dos_interval_type == "gamma":
            self._dos_interval_generator = RequestIntervalGeneratorRegistry.get_from_str(
                "gamma", self._config
            )
        else:  # poisson
            self._dos_interval_generator = RequestIntervalGeneratorRegistry.get_from_str(
                "poisson", self._config
            )
        
        # DoS length generator
        self._dos_length_generator = DoSRequestLengthGenerator(self._config)

    def _generate_dos_requests(self, simulation_end_time: float) -> List[Request]:
        """Generate DoS attack requests."""
        dos_requests = []
        current_time = self._last_dos_time
        
        # Get DoS configuration
        dos_start_time = getattr(
            self._config, 'hybrid_trace_dos_request_generator_dos_start_time', 0.0
        ) or 0.0
        dos_duration = getattr(
            self._config, 'hybrid_trace_dos_request_generator_dos_duration', None
        )
        
        # Determine DoS attack end time
        if dos_duration is not None:
            dos_end_time = min(dos_start_time + dos_duration, simulation_end_time)
        else:
            dos_end_time = simulation_end_time
        
        # Start DoS generation from the configured start time
        current_time = max(current_time, dos_start_time)
        
        while current_time < dos_end_time:
            # Generate next DoS request time
            interval = self._dos_interval_generator.get_next_inter_request_time()
            current_time += interval
            
            if current_time >= dos_end_time:
                break
            
            # Generate DoS request tokens
            prefill_tokens, decode_tokens = self._dos_length_generator.get_next_num_tokens()
            
            # Ensure token counts are positive integers (fix for assertion error)
            prefill_tokens = max(1, int(prefill_tokens)) if prefill_tokens is not None else 1
            decode_tokens = max(1, int(decode_tokens)) if decode_tokens is not None else 1
            
            # Create DoS request
            dos_request = Request(
                arrived_at=float(current_time),
                num_prefill_tokens=prefill_tokens,
                num_decode_tokens=decode_tokens,
                is_dos_request=True,  # Mark as DoS request
            )
            
            dos_requests.append(dos_request)
            self._dos_request_count += 1
        
        self._last_dos_time = current_time
        return dos_requests

    def generate_requests(self) -> List[Request]:
        """Generate combined trace and DoS requests."""
        # Generate trace requests
        trace_requests = []

        for _, row in self._trace_df.iterrows():
            # Ensure token counts are positive integers (fix for assertion error)
            prefill_tokens = max(1, int(row["num_prefill_tokens"])) if pd.notna(row["num_prefill_tokens"]) else 1
            decode_tokens = max(1, int(row["num_decode_tokens"])) if pd.notna(row["num_decode_tokens"]) else 1
            
            request = Request(
                arrived_at=float(row["arrived_at"]),
                num_prefill_tokens=prefill_tokens,
                num_decode_tokens=decode_tokens,
                is_dos_request=False,  # Mark as normal trace request
            )
            trace_requests.append(request)
        
        # Calculate simulation end time
        if trace_requests:
            simulation_end_time = max(req.arrived_at for req in trace_requests) + 100.0  # Add buffer
        else:
            simulation_end_time = 1000.0  # Default duration
        
        # Generate DoS requests
        dos_requests = self._generate_dos_requests(simulation_end_time)
        
        # Combine and sort by arrival time
        all_requests = trace_requests + dos_requests
        all_requests.sort(key=lambda req: req.arrived_at)
        
        logger.info(
            f"Generated {len(trace_requests)} trace requests and "
            f"{len(dos_requests)} DoS requests"
        )
        
        if all_requests:
            dos_ratio = len(dos_requests) / len(all_requests)
            logger.info(f"DoS request ratio: {dos_ratio:.1%}")
        
        return all_requests