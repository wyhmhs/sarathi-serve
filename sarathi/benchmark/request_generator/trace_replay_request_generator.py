import logging
from typing import List

import pandas as pd

from sarathi.benchmark.entities import Request
from sarathi.benchmark.request_generator.base_request_generator import (
    BaseRequestGenerator,
)

logger = logging.getLogger(__name__)


class TraceReplayRequestGenerator(BaseRequestGenerator):
    """
    Reads a trace csv file containing request arrival time, its prompt and completion token values.
    Supports both VIDUR format and ShareGPT format.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._trace_file = self._config.trace_request_generator_trace_file
        
        # Load CSV file
        self._trace_df = pd.read_csv(self._trace_file)
        
        # Standardize column names for different trace formats
        self._standardize_column_names()
        
        # Apply date filtering only if Date column exists
        self._apply_date_filter()
        
        # Apply scaling factors
        self._apply_scaling_factors()
        
        # Validate and clip token counts
        self._validate_and_clip_tokens()
        
        # Apply time scaling
        self._apply_time_scaling()
        
        # Log statistics
        self._log_trace_statistics()

    def _standardize_column_names(self):
        """
        Standardize column names to support both VIDUR and ShareGPT formats
        """
        # Handle time columns
        if "arrived_at" in self._trace_df.columns:
            # VIDUR format
            self._trace_df["Time"] = self._trace_df["arrived_at"]
            logger.info("Detected VIDUR format: using 'arrived_at' as time column")
        elif "Time" not in self._trace_df.columns:
            raise ValueError("CSV file must contain either 'arrived_at' or 'Time' column")
        
        # Handle token count columns
        if "num_prefill_tokens" in self._trace_df.columns and "num_decode_tokens" in self._trace_df.columns:
            # VIDUR format
            self._trace_df["PromptTokenCount"] = self._trace_df["num_prefill_tokens"]
            self._trace_df["CompletionTokenCount"] = self._trace_df["num_decode_tokens"]
            logger.info("Detected VIDUR format: using 'num_prefill_tokens' and 'num_decode_tokens'")
        elif "PromptTokenCount" not in self._trace_df.columns or "CompletionTokenCount" not in self._trace_df.columns:
            raise ValueError("CSV file must contain either (num_prefill_tokens, num_decode_tokens) or (PromptTokenCount, CompletionTokenCount) columns")

    def _apply_date_filter(self):
        """
        Apply date filtering only if Date column exists and date is specified
        """
        if "Date" in self._trace_df.columns:
            if hasattr(self._config, 'trace_request_generator_date') and self._config.trace_request_generator_date:
                original_count = len(self._trace_df)
                self._trace_df = self._trace_df[
                    self._trace_df["Date"] == self._config.trace_request_generator_date
                ]
                logger.info(f"Filtered by date {self._config.trace_request_generator_date}: {original_count} → {len(self._trace_df)} requests")
            else:
                logger.info("No date filtering applied (no date specified)")
        else:
            logger.info("No Date column found, skipping date filtering")

    def _apply_scaling_factors(self):
        """
        Apply prefill and decode scaling factors
        """
        # Scale prefill and decode tokens
        self._trace_df["PromptTokenCount"] = (
            self._trace_df["PromptTokenCount"]
            * self._config.trace_request_generator_prefill_scale_factor
        )
        self._trace_df["CompletionTokenCount"] = (
            self._trace_df["CompletionTokenCount"]
            * self._config.trace_request_generator_decode_scale_factor
        )

    def _validate_and_clip_tokens(self):
        """
        Validate and clip token counts to ensure they meet constraints
        """
        # Make sure all the prefill and decode counts are integers
        self._trace_df["PromptTokenCount"] = self._trace_df["PromptTokenCount"].astype(int)
        self._trace_df["CompletionTokenCount"] = self._trace_df["CompletionTokenCount"].astype(int)

        # Make sure that there is at least one prefill and decode token
        self._trace_df["PromptTokenCount"] = self._trace_df["PromptTokenCount"].clip(lower=1)
        self._trace_df["CompletionTokenCount"] = self._trace_df["CompletionTokenCount"].clip(lower=1)

        # Make sure the total does not exceed the max tokens, adjust the prefill tokens if needed
        total_tokens = (
            self._trace_df["PromptTokenCount"] + self._trace_df["CompletionTokenCount"]
        )
        diff_tokens = total_tokens - self._config.trace_request_generator_max_tokens
        diff_tokens = diff_tokens.clip(lower=0)
        self._trace_df["PromptTokenCount"] = (
            self._trace_df["PromptTokenCount"] - diff_tokens
        )

        assert all(
            self._trace_df["PromptTokenCount"] + self._trace_df["CompletionTokenCount"]
            <= self._config.trace_request_generator_max_tokens
        )

    def _apply_time_scaling(self):
        """
        Apply time scaling factor
        """
        # Rescale the time to change QPS
        self._trace_df["Time"] = (
            self._trace_df["Time"]
            * self._config.trace_request_generator_time_scale_factor
        )

    def _log_trace_statistics(self):
        """
        Log trace statistics
        """
        # Compute pd ratio and log the percentiles
        pd_ratio = (
            self._trace_df["PromptTokenCount"] / self._trace_df["CompletionTokenCount"]
        )
        logger.info(
            f"Loaded trace file {self._trace_file} with {len(self._trace_df)} requests"
        )
        logger.info(
            f"Applied scaling factors - prefill: {self._config.trace_request_generator_prefill_scale_factor}, "
            f"decode: {self._config.trace_request_generator_decode_scale_factor}, "
            f"time: {self._config.trace_request_generator_time_scale_factor}"
        )
        logger.info(
            f"Prompt/decode token ratio stats:\n{pd_ratio.describe(percentiles=[0.25, 0.5, 0.75, 0.9, 0.95, 0.99])}"
        )

    def generate_requests(self) -> List[Request]:
        requests = []

        for _, row in self._trace_df.iterrows():
            request = Request(
                arrived_at=row["Time"],
                num_prefill_tokens=int(row["PromptTokenCount"]),
                num_decode_tokens=int(row["CompletionTokenCount"]),
            )

            requests.append(request)

        return requests
