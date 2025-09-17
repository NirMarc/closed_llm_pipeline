#!/usr/bin/env python3
"""
Production-ready WindowDiff evaluation function for Sanskrit verse extraction pipeline
"""

from nltk.metrics.segmentation import windowdiff

def evaluate_verse_extraction_windowdiff(predictions, ground_truth, source_text, window_size=3):
    """
    Evaluate Sanskrit verse extraction using WindowDiff metric

    Args:
        predictions (list): List of lists [['VERSE', 'verse_text'], ...]
        ground_truth (list): List of lists [['VERSE', 'verse_text'], ...]
        source_text (str): Original Sanskrit text containing the verses
        window_size (int): WindowDiff window size (default=3, based on your analysis)

    Returns:
        float: WindowDiff performance score (1.0 = perfect, 0.0 = worst)

    Example:
        predictions = [['VERSE', 'sarvadharman parityajya mam ekam saranam vraja', {'metre': 'anuṣṭubh'}]]
        ground_truth = [['VERSE', 'sarvadharman parityajya mam ekam saranam vraja']]
        source_text = "etad vai tat...sarvadharman parityajya mam ekam saranam vraja...ity etad"

        performance = evaluate_verse_extraction_windowdiff(predictions, ground_truth, source_text)
        # Returns: 1.0 (perfect match)
    """

    def create_boundary_string(text, segments, label_type='VERSE'):
        """
        Create boundary string where 1=inside verse, 0=outside verse

        Args:
            text (str): Source text
            segments (list): List of [label, text] lists
            label_type (str): Type of segments to mark (default='VERSE')

        Returns:
            str: Binary string representing boundaries ('1' = verse, '0' = prose)
        """
        if not text:
            return ""

        boundary_array = [0] * len(text)

        for segment in segments:
            label, segment_text = segment[0], segment[1]
            if label == label_type and segment_text:
                start_idx = text.find(segment_text)
                if start_idx != -1:
                    end_idx = start_idx + len(segment_text)
                    for i in range(start_idx, min(end_idx, len(text))):
                        boundary_array[i] = 1

        return ''.join(map(str, boundary_array))

    try:
        if not source_text:
            raise ValueError("Source text cannot be empty")

        if not isinstance(predictions, list) or not isinstance(ground_truth, list):
            raise ValueError("Predictions and ground_truth must be lists")

        reference_boundaries = create_boundary_string(source_text, ground_truth)
        hypothesis_boundaries = create_boundary_string(source_text, predictions)

        if not reference_boundaries:
            raise ValueError("Could not create reference boundaries - check ground truth segments")

        effective_k = min(window_size, len(reference_boundaries) // 2)
        if effective_k < 1:
            effective_k = 1

        wd_score = windowdiff(reference_boundaries, hypothesis_boundaries, k=effective_k)

        return float(1 - wd_score)  # Higher is better (1.0 = perfect)

    except Exception:  # pylint: disable=broad-except
        return 0.0
