import math
import random

from sarathi.benchmark.request_generator.base_request_interval_generator import (
    BaseRequestIntervalGenerator,
)


class PoissonRequestIntervalGenerator(BaseRequestIntervalGenerator):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        dos_qps = getattr(
            self._config, "hybrid_trace_dos_request_generator_dos_qps", None
        )
        base_qps = getattr(self._config, "poisson_request_interval_generator_qps", None)

        if dos_qps is not None:
            self._qps = float(dos_qps)
        elif base_qps is not None:
            self._qps = float(base_qps)
        else:
            raise ValueError(
                "Poisson interval generator requires either poisson_request_interval_generator_qps "
                "or hybrid_trace_dos_request_generator_dos_qps to be set"
            )

        if self._qps <= 0:
            raise ValueError("Poisson interval generator requires qps > 0")

        self._std = 1.0 / self._qps
        self._max_interval = self._std * 3.0

    def get_next_inter_request_time(self) -> float:
        next_interval = -math.log(1.0 - random.random()) / self._qps
        next_interval = min(next_interval, self._max_interval)
        return next_interval
