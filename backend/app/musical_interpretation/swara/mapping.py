"""
Swara mapping system for frequency-to-swara conversion.

Implements rule-based mapping of frequencies to swaras with
cultural context and microtonal considerations.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

import numpy as np

from ...core import get_logger

logger = get_logger("musical_interpretation.swara.mapping")


class Swara(Enum):
    """
    Enumeration of swaras in Indian classical music.
    
    Includes both shuddha (natural) and vikrit (altered) swaras
    with their traditional names.
    """
    SA = "Sa"
    RE_KOMAL = "Re♭"
    RE = "Re"
    GA_KOMAL = "Ga♭"
    GA = "Ga"
    MA = "Ma"
    MA_TIVRA = "Ma#"
    PA = "Pa"
    DHA_KOMAL = "Dha♭"
    DHA = "Dha"
    NI_KOMAL = "Ni♭"
    NI = "Ni"


@dataclass
class SwaraMapping:
    """
    Mapping of a frequency to a swara with confidence and context.
    """
    frequency_hz: float
    swara: Swara
    octave: int  # Relative to Sa (0 = middle octave)
    cents_deviation: float  # Deviation from theoretical swara in cents
    confidence: float  # 0.0 to 1.0
    microtonal_region: str  # Description of microtonal context
    cultural_context: Dict[str, any]


@dataclass
class SwaraCalibration:
    """
    Calibration parameters for swara mapping.
    """
    sa_frequency_hz: float
    temperament: str  # "just", "equal", "custom"
    microtonal_tolerance_cents: float
    octave_stretch_factor: float  # Accounts for octave stretching in practice


class SwaraMappingEngine:
    """
    Engine for mapping frequencies to swaras with cultural context.
    
    Implements rule-based frequency-to-swara conversion considering
    microtonal variations, cultural context, and individual calibration.
    """
    
    # Just intonation ratios for swaras (relative to Sa)
    JUST_INTONATION_RATIOS = {
        Swara.SA: 1.0,
        Swara.RE_KOMAL: 16/15,  # 111.73 cents
        Swara.RE: 9/8,          # 203.91 cents
        Swara.GA_KOMAL: 6/5,    # 315.64 cents
        Swara.GA: 5/4,          # 386.31 cents
        Swara.MA: 4/3,          # 498.04 cents
        Swara.MA_TIVRA: 45/32,  # 590.22 cents
        Swara.PA: 3/2,          # 701.96 cents
        Swara.DHA_KOMAL: 8/5,   # 813.69 cents
        Swara.DHA: 5/3,         # 884.36 cents
        Swara.NI_KOMAL: 16/9,   # 996.09 cents
        Swara.NI: 15/8,         # 1088.27 cents
    }
    
    # Equal temperament ratios (12-TET)
    EQUAL_TEMPERAMENT_RATIOS = {
        Swara.SA: 2**(0/12),
        Swara.RE_KOMAL: 2**(1/12),
        Swara.RE: 2**(2/12),
        Swara.GA_KOMAL: 2**(3/12),
        Swara.GA: 2**(4/12),
        Swara.MA: 2**(5/12),
        Swara.MA_TIVRA: 2**(6/12),
        Swara.PA: 2**(7/12),
        Swara.DHA_KOMAL: 2**(8/12),
        Swara.DHA: 2**(9/12),
        Swara.NI_KOMAL: 2**(10/12),
        Swara.NI: 2**(11/12),
    }
    
    def __init__(self, calibration: SwaraCalibration):
        """
        Initialize swara mapping engine.
        
        Args:
            calibration: Calibration parameters for mapping
        """
        self.calibration = calibration
        self.temperament_ratios = self._get_temperament_ratios()
        
        logger.info(
            f"Initialized swara mapping: Sa={calibration.sa_frequency_hz}Hz, "
            f"temperament={calibration.temperament}"
        )
    
    def map_frequency_to_swara(
        self, 
        frequency_hz: float,
        raga_context: Optional[str] = None
    ) -> SwaraMapping:
        """
        Map a frequency to the closest swara with confidence assessment.
        
        Args:
            frequency_hz: Frequency to map in Hz
            raga_context: Optional raga context for interpretation
            
        Returns:
            Swara mapping with confidence and context
        """
        if frequency_hz <= 0:
            return self._create_unvoiced_mapping(frequency_hz)
        
        # Calculate octave and normalized frequency
        octave, normalized_freq = self._calculate_octave_and_frequency(frequency_hz)
        
        # Find closest swara
        closest_swara, cents_deviation = self._find_closest_swara(normalized_freq)
        
        # Calculate confidence based on deviation
        confidence = self._calculate_confidence(cents_deviation)
        
        # Determine microtonal region
        microtonal_region = self._determine_microtonal_region(
            closest_swara, cents_deviation
        )
        
        # Apply raga context if provided
        cultural_context = self._apply_raga_context(
            closest_swara, raga_context, cents_deviation
        )
        
        return SwaraMapping(
            frequency_hz=frequency_hz,
            swara=closest_swara,
            octave=octave,
            cents_deviation=cents_deviation,
            confidence=confidence,
            microtonal_region=microtonal_region,
            cultural_context=cultural_context
        )
    
    def map_frequency_sequence(
        self, 
        frequencies_hz: List[float],
        timestamps: List[float],
        raga_context: Optional[str] = None
    ) -> List[SwaraMapping]:
        """
        Map a sequence of frequencies to swaras with temporal context.
        
        Args:
            frequencies_hz: List of frequencies in Hz
            timestamps: Corresponding timestamps in seconds
            raga_context: Optional raga context for interpretation
            
        Returns:
            List of swara mappings with temporal context
        """
        if len(frequencies_hz) != len(timestamps):
            raise ValueError("Frequencies and timestamps must have same length")
        
        mappings = []
        for freq, timestamp in zip(frequencies_hz, timestamps):
            mapping = self.map_frequency_to_swara(freq, raga_context)
            # Add temporal context to cultural context
            mapping.cultural_context['timestamp'] = timestamp
            mappings.append(mapping)
        
        # Apply temporal smoothing and context
        mappings = self._apply_temporal_context(mappings)
        
        return mappings
    
    def _get_temperament_ratios(self) -> Dict[Swara, float]:
        """
        Get frequency ratios based on temperament setting.
        
        Returns:
            Dictionary mapping swaras to frequency ratios
        """
        if self.calibration.temperament == "just":
            return self.JUST_INTONATION_RATIOS.copy()
        elif self.calibration.temperament == "equal":
            return self.EQUAL_TEMPERAMENT_RATIOS.copy()
        else:
            # Custom temperament would be implemented here
            return self.JUST_INTONATION_RATIOS.copy()
    
    def _calculate_octave_and_frequency(
        self, 
        frequency_hz: float
    ) -> Tuple[int, float]:
        """
        Calculate octave and normalized frequency relative to Sa.
        
        Args:
            frequency_hz: Input frequency in Hz
            
        Returns:
            Tuple of (octave, normalized_frequency)
        """
        # Calculate ratio relative to Sa
        ratio = frequency_hz / self.calibration.sa_frequency_hz
        
        # Account for octave stretching
        if self.calibration.octave_stretch_factor != 1.0:
            ratio = ratio ** (1.0 / self.calibration.octave_stretch_factor)
        
        # Calculate octave (0 = middle octave containing Sa)
        octave = int(np.log2(ratio))
        
        # Normalize to middle octave
        normalized_freq = self.calibration.sa_frequency_hz * (ratio / (2 ** octave))
        
        return octave, normalized_freq
    
    def _find_closest_swara(self, frequency_hz: float) -> Tuple[Swara, float]:
        """
        Find the closest swara to a given frequency.
        
        Args:
            frequency_hz: Frequency in Hz (normalized to middle octave)
            
        Returns:
            Tuple of (closest_swara, cents_deviation)
        """
        ratio = frequency_hz / self.calibration.sa_frequency_hz
        
        closest_swara = None
        min_cents_deviation = float('inf')
        
        for swara, swara_ratio in self.temperament_ratios.items():
            # Calculate deviation in cents
            cents_deviation = 1200 * np.log2(ratio / swara_ratio)
            abs_deviation = abs(cents_deviation)
            
            if abs_deviation < min_cents_deviation:
                min_cents_deviation = abs_deviation
                closest_swara = swara
                best_cents_deviation = cents_deviation
        
        return closest_swara, best_cents_deviation
    
    def _calculate_confidence(self, cents_deviation: float) -> float:
        """
        Calculate confidence based on cents deviation from theoretical swara.
        
        Args:
            cents_deviation: Deviation in cents
            
        Returns:
            Confidence value between 0.0 and 1.0
        """
        abs_deviation = abs(cents_deviation)
        tolerance = self.calibration.microtonal_tolerance_cents
        
        if abs_deviation <= tolerance:
            # High confidence within tolerance
            return 1.0 - (abs_deviation / tolerance) * 0.2
        else:
            # Decreasing confidence beyond tolerance
            excess_deviation = abs_deviation - tolerance
            confidence = 0.8 * np.exp(-excess_deviation / 50.0)  # Exponential decay
            return max(0.0, confidence)
    
    def _determine_microtonal_region(
        self, 
        swara: Swara, 
        cents_deviation: float
    ) -> str:
        """
        Determine microtonal region description.
        
        Args:
            swara: Identified swara
            cents_deviation: Deviation in cents
            
        Returns:
            Description of microtonal region
        """
        abs_deviation = abs(cents_deviation)
        tolerance = self.calibration.microtonal_tolerance_cents
        
        if abs_deviation <= tolerance / 2:
            return f"centered on {swara.value}"
        elif cents_deviation > 0:
            return f"sharp of {swara.value} ({abs_deviation:.1f} cents)"
        else:
            return f"flat of {swara.value} ({abs_deviation:.1f} cents)"
    
    def _apply_raga_context(
        self, 
        swara: Swara, 
        raga_context: Optional[str],
        cents_deviation: float
    ) -> Dict[str, any]:
        """
        Apply raga-specific context to swara interpretation.
        
        Args:
            swara: Identified swara
            raga_context: Raga name or None
            cents_deviation: Deviation in cents
            
        Returns:
            Dictionary with cultural context information
        """
        context = {
            'raga': raga_context,
            'swara_name': swara.value,
            'theoretical_position': True,
            'cultural_notes': []
        }
        
        if raga_context:
            # Add raga-specific interpretations
            context['cultural_notes'].append(
                f"Interpreted in context of raga {raga_context}"
            )
            
            # Raga-specific microtonal considerations would be added here
            # This would require a raga knowledge base
        
        return context
    
    def _apply_temporal_context(
        self, 
        mappings: List[SwaraMapping]
    ) -> List[SwaraMapping]:
        """
        Apply temporal context and smoothing to swara mappings.
        
        Args:
            mappings: List of individual swara mappings
            
        Returns:
            List of mappings with temporal context applied
        """
        # Simple temporal smoothing - more sophisticated algorithms
        # would consider melodic movement patterns
        
        for i, mapping in enumerate(mappings):
            # Add temporal context
            mapping.cultural_context['temporal_position'] = i
            mapping.cultural_context['total_frames'] = len(mappings)
            
            # Consider neighboring mappings for context
            if i > 0:
                prev_mapping = mappings[i-1]
                mapping.cultural_context['previous_swara'] = prev_mapping.swara.value
            
            if i < len(mappings) - 1:
                next_mapping = mappings[i+1]
                mapping.cultural_context['next_swara'] = next_mapping.swara.value
        
        return mappings
    
    def _create_unvoiced_mapping(self, frequency_hz: float) -> SwaraMapping:
        """
        Create mapping for unvoiced/silent regions.
        
        Args:
            frequency_hz: Frequency (should be 0 or negative)
            
        Returns:
            Swara mapping indicating silence
        """
        return SwaraMapping(
            frequency_hz=frequency_hz,
            swara=Swara.SA,  # Placeholder
            octave=0,
            cents_deviation=0.0,
            confidence=0.0,
            microtonal_region="unvoiced",
            cultural_context={
                'voiced': False,
                'reason': 'No fundamental frequency detected'
            }
        )