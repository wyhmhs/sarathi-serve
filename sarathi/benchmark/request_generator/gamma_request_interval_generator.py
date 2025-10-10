from scipy.stats import gamma

from sarathi.benchmark.request_generator.base_request_interval_generator import (
    BaseRequestIntervalGenerator,
)


class GammaRequestIntervalGenerator(BaseRequestIntervalGenerator):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        dos_cv = getattr(
            self._config, "hybrid_trace_dos_request_generator_dos_interval_cv", None
        )
        base_cv = getattr(self._config, "gamma_request_interval_generator_cv", None)

        cv_value = dos_cv if dos_cv is not None else base_cv
        if cv_value is None:
            raise ValueError(
                "Gamma interval generator requires either gamma_request_interval_generator_cv "
                "or hybrid_trace_dos_request_generator_dos_interval_cv to be set"
            )
        cv = float(cv_value)

        dos_qps = getattr(
            self._config, "hybrid_trace_dos_request_generator_dos_qps", None
        )
        base_qps = getattr(self._config, "gamma_request_interval_generator_qps", None)

        qps_value = dos_qps if dos_qps is not None else base_qps
        if qps_value is None:
            raise ValueError(
                "Gamma interval generator requires either gamma_request_interval_generator_qps "
                "or hybrid_trace_dos_request_generator_dos_qps to be set"
            )
        self._qps = float(qps_value)

        if cv <= 0:
            raise ValueError("Gamma interval generator requires cv > 0")
        if self._qps <= 0:
            raise ValueError("Gamma interval generator requires qps > 0")

        self._gamma_shape = 1.0 / (cv ** 2)

    def get_next_inter_request_time(self) -> float:
        gamma_scale = 1.0 / (self._qps * self._gamma_shape)
        return gamma.rvs(self._gamma_shape, scale=gamma_scale)
