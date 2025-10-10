import logging

import pandas as pd

from sarathi.benchmark.request_generator.base_request_interval_generator import (
    BaseRequestIntervalGenerator,
)

logger = logging.getLogger(__name__)


class TraceRequestIntervalGenerator(BaseRequestIntervalGenerator):
    """
    Reads a trace csv file containing request arrival time, its prompt and completion token values to generate
    inter-request times, number of tokens.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        trace_file = self._config.trace_request_interval_generator_trace_file
        # load into a pd dataframe
        self._trace_df = pd.read_csv(trace_file)

        # Check if CSV has 'arrived_at' column (splitwise format) or 'arrival_time' (Azure format)
        if "arrived_at" in self._trace_df.columns:
            # Use the numeric arrival time directly (already in seconds)
            arrival_column = "arrived_at"
            self._trace_df["arrival_time"] = self._trace_df[arrival_column].astype(float)
        elif "arrival_time" in self._trace_df.columns:
            # Original Azure Functions format with datetime strings
            arrival_column = "arrival_time"
            self._trace_df["arrival_time"] = pd.to_datetime(self._trace_df["arrival_time"])
            
            # restrict trace_df to be a subset of rows that have the same date
            self._trace_df = self._trace_df[
                (
                    self._trace_df["arrival_time"]
                    > self._config.trace_request_interval_generator_start_time
                )
                & (
                    self._trace_df["arrival_time"]
                    < self._config.trace_request_interval_generator_end_time
                )
            ]

            # change back to seconds
            self._trace_df["arrival_time"] = (
                self._trace_df["arrival_time"] - self._trace_df["arrival_time"].min()
            ) // pd.Timedelta("1s")
        else:
            raise ValueError(f"CSV file {trace_file} must contain either 'arrived_at' or 'arrival_time' column")

        # rescale the time to change QPS
        self._trace_df["arrival_time"] = (
            self._trace_df["arrival_time"]
            * self._config.trace_request_interval_generator_time_scale_factor
        )

        # compute the inter-request time
        self._trace_df["inter_request_time"] = self._trace_df["arrival_time"].diff()
        
        # Handle the first row where diff() gives NaN - use 0.0 as the first inter-request time
        self._trace_df.loc[0, "inter_request_time"] = 0.0

        self._next_request_idx = 0  # Start from 0 to include the first request

        logger.info(
            f"Loaded interval trace file {trace_file} with {len(self._trace_df)} requests"
        )

    def get_next_inter_request_time(self) -> float:
        if self._next_request_idx >= len(self._trace_df):
            return None

        inter_request_time = self._trace_df.iloc[self._next_request_idx][
            "inter_request_time"
        ]
        self._next_request_idx += 1
        return inter_request_time
