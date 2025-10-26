"""
🔍 QUALITY EXCEPTIONS - Exceções relacionadas a Qualidade
Exceções específicas para problemas de qualidade de áudio e performance
"""

from typing import Optional, Dict, Any
from .synthesis_exceptions import SynthesisError


class QualityBelowThresholdError(SynthesisError):
    """Exceção quando qualidade do áudio está abaixo do threshold"""
    
    def __init__(self, quality_score: float, threshold: float, metrics: Optional[Dict[str, Any]] = None):
        self.quality_score = quality_score
        self.threshold = threshold
        self.metrics = metrics or {}
        
        super().__init__(
            adapter_name="quality_checker",
            synthesis_step="quality_validation",
            reason=f"Qualidade {quality_score:.3f} abaixo do threshold {threshold:.3f}",
            details=self.metrics
        )


class AudioQualityError(Exception):
    """Exceção para problemas gerais de qualidade de áudio"""
    
    def __init__(self, issue: str, details: Optional[Dict[str, Any]] = None):
        self.issue = issue
        self.details = details or {}
        super().__init__(f"Problema de qualidade de áudio: {issue}")


class PerformanceError(Exception):
    """Exceção para problemas de performance"""
    
    def __init__(self, operation: str, issue: str, details: Optional[Dict[str, Any]] = None):
        self.operation = operation
        self.issue = issue
        self.details = details or {}
        super().__init__(f"Problema de performance em '{operation}': {issue}") 