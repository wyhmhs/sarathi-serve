import random
from typing import Tuple

from sarathi.benchmark.config import Config
from sarathi.benchmark.request_generator.base_request_length_generator import (
    BaseRequestLengthGenerator,
)


class DoSRequestLengthGenerator(BaseRequestLengthGenerator):
    """
    DoS attack request length generator.
    
    Generates requests with:
    - Normal prefill length (configurable range)
    - Maximum possible decode length (to cause DoS)
    """

    def __init__(self, config: Config):
        super().__init__(config)
        
        # DoS request prefill token range
        self._prefill_min_tokens = getattr(
            config, 'dos_request_length_generator_prefill_min_tokens', 100
        ) or 100
        self._prefill_max_tokens = getattr(
            config, 'dos_request_length_generator_prefill_max_tokens', 500
        ) or 500
        
        # Target decode ratio (use most of max_tokens for decode)
        self._decode_target_ratio = getattr(
            config, 'dos_request_length_generator_decode_target_ratio', 0.95
        ) or 0.95
        
        # Maximum total tokens allowed
        self._max_tokens = getattr(
            config, 'dos_request_length_generator_max_tokens', 4096
        ) or 4096
        
        # Random seed for reproducibility
        seed = getattr(config, 'seed', 42) or 42
        self._rng = random.Random(seed)
        
        # Calculate target decode tokens (most of max_tokens)
        self._target_decode_tokens = int(self._max_tokens * self._decode_target_ratio)

    def get_next_num_tokens(self) -> Tuple[int, int]:
        """
        Generate next DoS request tokens.
        
        Returns:
            Tuple[prefill_tokens, decode_tokens] as integers
        """
        # Generate normal-length prefill tokens
        prefill_tokens = self._rng.randint(
            self._prefill_min_tokens, 
            self._prefill_max_tokens
        )
        
        # Calculate decode tokens to use most of available space
        available_tokens = self._max_tokens - prefill_tokens
        decode_tokens = min(self._target_decode_tokens, available_tokens)
        
        # Ensure we're using most of the token budget for DoS effect
        if decode_tokens < available_tokens * 0.8:  # Use at least 80% of available
            decode_tokens = available_tokens
        
        # Ensure minimum decode tokens
        decode_tokens = max(decode_tokens, 1)
        
        return int(prefill_tokens), int(decode_tokens)