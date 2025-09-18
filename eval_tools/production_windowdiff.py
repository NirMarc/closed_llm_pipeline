# #!/usr/bin/env python3
# """
# Production-ready WindowDiff evaluation function for Sanskrit verse extraction pipeline
# """

# from nltk.metrics.segmentation import windowdiff

# def evaluate_verse_extraction_windowdiff(predictions, ground_truth, source_text, window_size=3):
#     """
#     Evaluate Sanskrit verse extraction using WindowDiff metric

#     Args:
#         predictions (list): List of lists [['VERSE', 'verse_text'], ...]
#         ground_truth (list): List of lists [['VERSE', 'verse_text'], ...]
#         source_text (str): Original Sanskrit text containing the verses
#         window_size (int): WindowDiff window size (default=3, based on your analysis)

#     Returns:
#         float: WindowDiff performance score (1.0 = perfect, 0.0 = worst)

#     Example:
#         predictions = [['VERSE', 'sarvadharman parityajya mam ekam saranam vraja']]
#         ground_truth = [['VERSE', 'sarvadharman parityajya mam ekam saranam vraja']]
#         source_text = "etad vai tat...sarvadharman parityajya mam ekam saranam vraja...ity etad"

#         performance = evaluate_verse_extraction_windowdiff(predictions, ground_truth, source_text)
#         # Returns: 1.0 (perfect match)
#     """

#     def create_boundary_string(text, segments, label_type):
#         """
#         Create boundary string where 1=inside verse, 0=outside verse

#         Args:
#             text (str): Source text
#             segments (list): List of [label, text] lists
#             label_type (str): Type of segments to mark (default='VERSE')

#         Returns:
#             str: Binary string representing boundaries ('1' = verse, '0' = prose)
#         """
#         if not text:
#             return ""

#         boundary_array = [0] * len(text)

#         for segment in segments:
#             label, segment_text = segment[0], segment[1]
#             if label == label_type and segment_text:
#                 start_idx = text.find(segment_text)
#                 if start_idx != -1:
#                     end_idx = start_idx + len(segment_text)
#                     for i in range(start_idx, min(end_idx, len(text))):
#                         boundary_array[i] = 1

#         return ''.join(map(str, boundary_array))

#     try:
#         if not source_text:
#             raise ValueError("Source text cannot be empty")

#         if not isinstance(predictions, list) or not isinstance(ground_truth, list):
#             raise ValueError("Predictions and ground_truth must be lists")

#         reference_boundaries = create_boundary_string(source_text, ground_truth, label_type=label_type)
#         hypothesis_boundaries = create_boundary_string(source_text, predictions, label_type=label_type)
#         print(f"in production_windowdiff.py:\n")
#         print (f"Reference Boundaries: {reference_boundaries}")
#         print (f"Hypothesis Boundaries: {hypothesis_boundaries}")
#         print(f"predictions: {predictions}")
#         if not reference_boundaries:
#             raise ValueError("Could not create reference boundaries - check ground truth segments")

#                 # === HANDLE EMPTY VS NON-EMPTY CASES ===
#         # Check if boundary strings indicate empty predictions/ground_truth
#         ref_has_verses = '1' in reference_boundaries
#         hyp_has_verses = '1' in hypothesis_boundaries
        
#         if not hyp_has_verses and ref_has_verses:
#             # Empty predictions but ground truth has verses = worst score
#             return 0.0
            
#         if hyp_has_verses and not ref_has_verses:
#             # Found verses but ground truth has none = worst score  
#             return 0.0
            
#         if not hyp_has_verses and not ref_has_verses:
#             # No verses predicted and no verses in ground truth = perfect score
#             return 1.0

#         effective_k = min(window_size, len(reference_boundaries) // 2)
#         if effective_k < 1:
#             effective_k = 1

#         wd_score = windowdiff(reference_boundaries, hypothesis_boundaries, k=effective_k)

#         return float(1 - wd_score)  # Higher is better (1.0 = perfect)

#     except Exception:  # pylint: disable=broad-except
#         return 0.0

#!/usr/bin/env python3
"""
Production-ready Label-Separate WindowDiff evaluation function for Sanskrit verse extraction pipeline
"""

from nltk.metrics.segmentation import windowdiff

def evaluate_verse_extraction_windowdiff(predictions, ground_truth, source_text, window_size=3):
    """
    Evaluate Sanskrit verse extraction using Label-Separate Binary WindowDiff metric

    Args:
        predictions (list): List of lists [['VERSE', 'verse_text'], ...]
        ground_truth (list): List of lists [['VERSE', 'verse_text'], ...]
        source_text (str): Original Sanskrit text containing the verses
        window_size (int): WindowDiff window size (default=3, based on your analysis)

    Returns:
        dict: Dictionary with individual label scores and combined score
        {
            'overall_score': float,  # Combined score (1.0 = perfect, 0.0 = worst)
            'label_scores': {
                'VERSE': float,
                'INCOMPLETE_VERSE': float,
                ...
            },
            'label_details': {
                'VERSE': {'tp_chars': int, 'fp_chars': int, 'fn_chars': int, 'tn_chars': int},
                ...
            }
        }

    Example:
        predictions = [['VERSE', 'sarvadharman parityajya mam ekam saranam vraja', {'metre': 'anuṣṭubh'}]]
        ground_truth = [['VERSE', 'sarvadharman parityajya mam ekam saranam vraja']]
        source_text = "etad vai tat...sarvadharman parityajya mam ekam saranam vraja...ity etad"

        result = evaluate_verse_extraction_windowdiff(predictions, ground_truth, source_text)
        # Returns: {'overall_score': 1.0, 'label_scores': {'VERSE': 1.0}, ...}
    """

    def extract_unique_labels(predictions, ground_truth):
        """Extract all unique labels from predictions and ground truth"""
        labels = set()
        
        for item in predictions:
            if len(item) >= 1:
                labels.add(item[0])
                
        for item in ground_truth:
            if len(item) >= 1:
                labels.add(item[0])
        
        # Create mapping: 0=prose/background, 1,2,3...=labels
        label_mapping = {'prose': 0}
        for i, label in enumerate(sorted(labels), 1):
            label_mapping[label] = i
            
        return label_mapping

    def create_multiclass_boundary_string(text, segments, label_mapping):
        """Create multi-class boundary string where each character gets a class number"""
        if not text:
            return ""

        boundary_array = [0] * len(text)  # Start with all prose (class 0)

        for segment in segments:
            if len(segment) < 2:
                continue
                
            label, segment_text = segment[0], segment[1]
            class_id = label_mapping.get(label, 0)
            
            if segment_text:
                start_idx = text.find(segment_text)
                if start_idx != -1:
                    end_idx = start_idx + len(segment_text)
                    for i in range(start_idx, min(end_idx, len(text))):
                        boundary_array[i] = class_id

        return ''.join(map(str, boundary_array))

    def convert_to_binary_for_label(multiclass_string, target_label_id):
        """
        Convert multiclass boundary string to binary for specific label
        
        Args:
            multiclass_string (str): Multi-class boundary string (e.g., "000122000")
            target_label_id (int): Target label ID to convert to '1', others become '0'
            
        Returns:
            str: Binary string where target_label='1', all_others='0'
        """
        return ''.join('1' if char == str(target_label_id) else '0' for char in multiclass_string)

    def calculate_confusion_metrics(reference_binary, hypothesis_binary):
        """Calculate TP, FP, FN, TN for binary strings"""
        tp = sum(1 for r, h in zip(reference_binary, hypothesis_binary) if r == '1' and h == '1')
        fp = sum(1 for r, h in zip(reference_binary, hypothesis_binary) if r == '0' and h == '1')
        fn = sum(1 for r, h in zip(reference_binary, hypothesis_binary) if r == '1' and h == '0')
        tn = sum(1 for r, h in zip(reference_binary, hypothesis_binary) if r == '0' and h == '0')
        return {'tp_chars': tp, 'fp_chars': fp, 'fn_chars': fn, 'tn_chars': tn}

    try:
        if not source_text:
            raise ValueError("Source text cannot be empty")

        if not isinstance(predictions, list) or not isinstance(ground_truth, list):
            raise ValueError("Predictions and ground_truth must be lists")

        # Extract unique labels and create mapping
        label_mapping = extract_unique_labels(predictions, ground_truth)
        print(f"Label mapping: {label_mapping}")

        # Create multi-class boundary strings
        reference_multiclass = create_multiclass_boundary_string(source_text, ground_truth, label_mapping)
        hypothesis_multiclass = create_multiclass_boundary_string(source_text, predictions, label_mapping)
        
        print(f"in production_windowdiff.py:")
        print(f"Reference Multi-class: {reference_multiclass[:100]}..." if len(reference_multiclass) > 100 else f"Reference Multi-class: {reference_multiclass}")
        print(f"Hypothesis Multi-class: {hypothesis_multiclass[:100]}..." if len(hypothesis_multiclass) > 100 else f"Hypothesis Multi-class: {hypothesis_multiclass}")

        if not reference_multiclass:
            raise ValueError("Could not create reference boundaries - check ground truth segments")

        # === EVALUATE EACH LABEL SEPARATELY ===
        label_scores = {}
        label_details = {}
        
        # Get all non-prose labels
        non_prose_labels = {label: label_id for label, label_id in label_mapping.items() if label != 'prose'}
        
        for label_name, label_id in non_prose_labels.items():
            print(f"\n--- Evaluating {label_name} (ID: {label_id}) ---")
            
            # Convert to binary strings for this specific label
            reference_binary = convert_to_binary_for_label(reference_multiclass, label_id)
            hypothesis_binary = convert_to_binary_for_label(hypothesis_multiclass, label_id)
            
            print(f"Reference Binary ({label_name}): {reference_binary[:100]}..." if len(reference_binary) > 100 else f"Reference Binary ({label_name}): {reference_binary}")
            print(f"Hypothesis Binary ({label_name}): {hypothesis_binary[:100]}..." if len(hypothesis_binary) > 100 else f"Hypothesis Binary ({label_name}): {hypothesis_binary}")
            
            # Calculate confusion metrics
            confusion_metrics = calculate_confusion_metrics(reference_binary, hypothesis_binary)
            label_details[label_name] = confusion_metrics
            
            # Handle empty vs non-empty cases for this label
            ref_has_label = '1' in reference_binary
            hyp_has_label = '1' in hypothesis_binary
            
            if not hyp_has_label and ref_has_label:
                # Missed all instances of this label
                label_scores[label_name] = 0.0
                print(f"{label_name} Score: 0.0000 (Missed all instances)")
                
            elif hyp_has_label and not ref_has_label:
                # False positive for this label
                label_scores[label_name] = 0.0
                print(f"{label_name} Score: 0.0000 (False positive)")
                
            elif not hyp_has_label and not ref_has_label:
                # True negative for this label
                label_scores[label_name] = 1.0
                print(f"{label_name} Score: 1.0000 (True negative)")
                
            else:
                # Both have this label: use NLTK WindowDiff
                effective_k = min(window_size, len(reference_binary) // 2)
                if effective_k < 1:
                    effective_k = 1
                
                wd_score = windowdiff(reference_binary, hypothesis_binary, k=effective_k)
                final_score = float(1 - wd_score)  # Higher is better
                label_scores[label_name] = final_score
                
                print(f"{label_name} NLTK WindowDiff: {wd_score:.4f}")
                print(f"{label_name} Score: {final_score:.4f}")
                print(f"{label_name} Confusion: TP={confusion_metrics['tp_chars']}, FP={confusion_metrics['fp_chars']}, FN={confusion_metrics['fn_chars']}, TN={confusion_metrics['tn_chars']}")

        # === CALCULATE OVERALL SCORE ===
        if label_scores:
            # Weighted average based on support (number of ground truth characters per label)
            if label_details:
                weighted_sum = 0
                total_weight = 0
                
                for label_name, score in label_scores.items():
                    # Support = TP + FN (total ground truth characters for this label)
                    support = label_details[label_name].get('tp_chars', 0) + label_details[label_name].get('fn_chars', 0)
                    weighted_sum += score * support
                    total_weight += support
                
                overall_score = weighted_sum / total_weight if total_weight > 0 else sum(label_scores.values()) / len(label_scores)
                print(f"Weighted by support - Total weight: {total_weight}")
            else:
                # Fallback to simple average
                overall_score = sum(label_scores.values()) / len(label_scores)
        else:
            # No labels found in either predictions or ground truth
            overall_score = 1.0

        # print(f"\n=== FINAL RESULTS ===")
        print(f"Overall Score: {overall_score:.4f}")
        for label_name, score in label_scores.items():
            print(f"{label_name} Score: {score:.4f}")

        return {
            'overall_score': overall_score,
            'label_scores': label_scores,
            'label_details': label_details
        }

    except Exception as e:
        print(f"Error in windowdiff evaluation: {e}")
        return {
            'overall_score': 0.0,
            'label_scores': {},
            'label_details': {}
        }

# === BACKWARD COMPATIBILITY FUNCTION ===
def evaluate_verse_extraction_windowdiff_simple(predictions, ground_truth, source_text, window_size=3):
    """
    Backward compatibility function that returns just the overall score (float)
    """
    result = evaluate_verse_extraction_windowdiff(predictions, ground_truth, source_text, window_size)
    return result['overall_score']