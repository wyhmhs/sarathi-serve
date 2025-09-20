"""Types for benchmark module."""

from typing import List, Optional, Tuple
from sarathi.utils.base_int_enum import BaseIntEnum


# Type definitions that need to be BaseIntEnum for registry pattern
class RequestGeneratorType(BaseIntEnum):
    SYNTHETIC = 1
    TRACE = 2
    TRACE_REPLAY = 3


class RequestIntervalGeneratorType(BaseIntEnum):
    POISSON = 1
    GAMMA = 2
    STATIC = 3
    TRACE = 4


class RequestLengthGeneratorType(BaseIntEnum):
    UNIFORM = 1
    ZIPF = 2
    TRACE = 3
    FIXED = 4


# Re-export type aliases from main types module
GPULocation = Tuple[Optional[str], int]  # (node_ip, gpu_id)
ResourceMapping = List[GPULocation]
ReplicaResourceMapping = List[ResourceMapping]  # List ResourceMapping for each replica

__all__ = [
    "BaseIntEnum",
    "RequestGeneratorType", 
    "RequestIntervalGeneratorType",
    "RequestLengthGeneratorType",
    "ReplicaResourceMapping",
    "ResourceMapping",
    "GPULocation",
]