from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
import os
import json
import yaml
from meters.meter_comparison import MeterComparison
from langchain_core.output_parsers import JsonOutputParser
import json

def get_llm(temperature=0.7, model_name="gemini-2.5-flash"):
    """Initialize LLM with specified parameters"""
    return ChatGoogleGenerativeAI(
        model=model_name,
        temperature=temperature
    )

PROMPT = {
    "system": """You are a classical-Sanskrit scholar required to extract the complete and incomplete verse or verses, if any, from the following
Sanskrit text. A Sanskrit verse (śloka) is a metrical unit of text, composed  according to strict rules of chandas (meter). Each verse is typically  divided into pādas (quarters), four quarters in most verses. An incomplete verse will have less than four pādas (quarters).
List the extracted verses, complete or incomplete, separately in  JSON format, each verse between comma separated square  brackets, with double square brackets at the beginning and end.
Annotation Guideline:
- A sample might have 0, 1 or even multiple verses.
- Think carefully about cultural and topical relevance in ancient Sanskrit.
- If detected, write the verse exactly as it appears in the sentence, without any changes. Only answer in JSON.
Return your output as a JSON with "prediction" key. The value is a list of lists. Each each with:
- LABEL: "VERSE" or "INCOMPLETE_VERSE". LABEL must be only one of these two values.
- SPAN: the exact text span that contains the verse (minimal required span)
Example for an output: [["INCOMPLETE_VERSE", "bhadro mando mṛgaśceti vijñeyās trividhā gajaḥ"]]
If no verses are found, return an empty list under the "prediction" key.
Only respond with the JSON output, do not include any additional text or explanations.
""",
    "user": "Text: {text}\n"
}

# PROMPT = {
#     "system": """You are a professional linguist and philologist specializing in ancient Sanskrit. You are tasked with extracting verses from a text containing prose and/or verse:
# Your task is to analyze a given text written in Sanskrit and extract any VERSE or INCOMPLETE_VERSE it contains.
# Definitions:
# A VERSE: a short passage/stanza of poetry, typically consisting of multiple lines with a specific meter and rhyme scheme. In Sanskrit, verses often follow traditional metrical patterns such as shloka, anuṣṭubh, etc.
# An INCOMPLETE_VERSE: a passage that appears to be part of a verse (but not all of it).
# Annotation Guideline:
# - A sample might have 0, 1 or even multiple verses.
# - Think carefully about cultural and topical relevance in ancient Sanskrit.
# - If detected, write the verse exactly as it appears in the sentence, without any changes. Only answer in JSON.
# Return your output as a JSON with "prediction" key. The value is a list of lists. Each each with:
# - LABEL: "VERSE" or "INCOMPLETE_VERSE"
# - SPAN: the exact text span that contains the verse (minimal required span)
# Example for an output: [["INCOMPLETE_VERSE", "bhadro mando mṛgaśceti vijñeyās trividhā gajaḥ"]]
# If no verses are found, return an empty list under the "prediction" key.
# Only respond with the JSON output, do not include any additional text or explanations.
# """,
#     "user": "Text: {text}\n"
# }

PROMPT_ZERO_SHOT =  ChatPromptTemplate.from_messages([
    ("system", PROMPT["system"]),
    ("user", PROMPT["user"])
])

# === FEW-SHOT PROMPT ===
# Define your Sanskrit examples with CORRECTED output format
examples = [
    # Example 1: 
    {
        "input": "latāpratānodgrathitaiḥ sa keśair adhijyadhanvā vicacāra dāvam |\nrakṣāpadeśān munihomadhenor vanyān vineṣyann iva duṣṭasattvān\n || 8 ||\n\n\nlate\nti | latānāṃ kṛṣṇalatānāṃ vistāreṇa \nudgrathitaiḥ\n \nkeśaiḥ\n upalakṣitaḥ. itthaṃbhūte tṛtīyā iti gopālajātiḥ | adhirūḍhā jyā yasya tat | “prādibhyo dhātujasya” iti samāsaḥ | adhijyaṃ dhanuḥ yasya saḥ \nadhijyadhanvā\n, “dhanuṣaś ca” ity anaṅ  | “dhanuścāpau dhanvaśarāsanakodaṇḍa” “kālādhvanoḥ” ity am | \nmunihomadhenoḥ\n \nrakṣāpadeśād\n rakṣaṇavyājād \nvanyān\n vane bhavān \nduṣṭasattvān\n duṣṭān jantūn vyāghrādīn “dravyāsu vyavasāyeṣu sattvam astrī tu jantuṣu” \nvineṣyan\n śikṣāpayiṣyan \niva\n \ndāvaṃ\n vanaṃ \nvicacāra\n | “vane ca vanavahnau ca dāvo dava iṣyate” –iti śāśvataḥ, vane cacārety arthaḥ | “kāladeśādhvagantavyāḥ karmasaṃjñā hy akarmaṇām” iti dāvasya karmatvam || 8 ||",
        "output": '{"prediction": [["VERSE", "latāpratānodgrathitaiḥ sa keśair adhijyadhanvā vicacāra dāvam |\nrakṣāpadeśān munihomadhenor vanyān vineṣyann iva duṣṭasattvān\n ||"], ["INCOMPLETE_VERSE", "dhanuścāpau dhanvaśarāsanakodaṇḍa"], ["INCOMPLETE_VERSE", "dravyāsu vyavasāyeṣu sattvam astrī tu jantuṣu"],["INCOMPLETE_VERSE", "kāladeśādhvagantavyāḥ karmasaṃjñā hy akarmaṇām"]]}'
    },
    # Example 2: 
    {
        "input": "vratāya tenānucareṇa dhenor nyaṣedhi śeṣo 'py anuyāyivargaḥ |\nna cānyatas tasya śarīrarakṣā svavīryaguptā hi manoḥ prasūtiḥ \n|| 4 || \n\nvratāye\nti | rājñā devī na kevalaṃ nyaṣedhi\n \nkintu \ndhenor\n \nanucareṇa\n \ntena śeṣo ’pi anuyāyivargaḥ\n \nnyaṣedhi\n nagarasthāpitāpekṣayā śeṣatvam | svadeharakṣaṇārthaṃ kecit kuto na rakṣitā ity āha—yatas \ntasya anyataḥ śarīrarakṣā na\niva syur evaṃ tu punar vaivety avadhāraṇavācakāḥ- kuta ity āha— \nhi \nyasmāt\nkāraṇāt \nmanoḥ prasūtiḥ\n prasūyate iti prasūtiḥ santatiḥ \nsvavīryaguptā\n svavīryeṇaiva rakṣitā | na hi svaparanirvāhakasya parāpekṣeti bhāvaḥ || 4 ||",
        "output": '{"prediction": [["VERSE", "vratāya tenānucareṇa dhenor nyaṣedhi śeṣo py anuyāyivargaḥ |\nna cānyatas tasya śarīrarakṣā svavīryaguptā hi manoḥ prasūtiḥ \n||"], ["INCOMPLETE_VERSE", "syur evaṃ tu punar vaivety avadhāraṇavācakāḥ"]]}'
    },
    # Example 3: 
    {
        "input": "āsvādavadbhiḥ kavalais tṛṇānāṃ kaṇḍūyanair daśanivāraṇaiś ca |\navyāhataiḥ svairagataiḥ sa tasyāḥ samrāṭ samārādhanatatparo 'bhūt\n || 5 ||\n\nāsvāde\nti | \nsa samrāṭ\n yeneṣṭaṃ rājasūyena maṇḍalasyeśvaraś ca yaḥ śāsti yaś cājñayā rājñaḥ sa samrāṭ parikīrtitaḥ mo rāji samaḥ kvau \ntasyā\n dhenoḥ sevā\nparo ’bhūt\n | kaiḥ āsvāda eṣām astīti āsvādavantaḥ taiḥ \ntṛṇānāṃ\n grāsaiḥ grāsas tu kavala kaiḥ \nkaṇḍūyanaiḥ\n kaṣaṇaiś ca \ndaṃśanivāraṇaiś ca\n | daṃśas tu vanamakṣikā na vyāhatāni svairāṇi ca tāni gatāni ca taiḥ | mandasvacchandayoḥ svairam || 5 ||",
        "output": '{"prediction": [["VERSE", "āsvādavadbhiḥ kavalais tṛṇānāṃ kaṇḍūyanair daśanivāraṇaiś ca |\navyāhataiḥ svairagataiḥ sa tasyāḥ samrāṭ samārādhanatatparo bhūt"], ["VERSE", "yeneṣṭaṃ rājasūyena maṇḍalasyeśvaraś ca yaḥ śāsti yaś cājñayā rājñaḥ sa samrāṭ parikīrtitaḥ"], ["INCOMPLETE_VERSE", "grāsas tu kavala"], ["INCOMPLETE_VERSE", "daṃśas tu vanamakṣikā"], ["INCOMPLETE_VERSE", "mandasvacchandayoḥ svairam"]]}'
    }

]

# Define how each example should be formatted
example_prompt = ChatPromptTemplate.from_messages([
    ("human", "{input}"),
    ("assistant", "{output}")
])

# Create the few-shot prompt template
few_shot_prompt = FewShotChatMessagePromptTemplate(
    example_prompt=example_prompt,
    examples=examples,
)

# Reuse the zero-shot prompt and add few-shot examples
PROMPT_FEW_SHOT = ChatPromptTemplate.from_messages([
    *PROMPT_ZERO_SHOT.messages[:-1],  # All messages except the last user message
    few_shot_prompt,
    PROMPT_ZERO_SHOT.messages[-1]     # The original user message template
])

# === CONFIGURATION-BASED PROMPT SELECTION ===

def get_prompt(use_few_shot=False):
    """
    Get the appropriate prompt template based on configuration.
    
    Args:
        use_few_shot (bool): If True, use few-shot prompting. If False, use simple prompt.
        
    Returns:
        ChatPromptTemplate: The selected prompt template
    """
    if use_few_shot:
        print("Using Few-Shot Prompting approach")
        return PROMPT_FEW_SHOT
    else:
        print("Using zero-shot Prompting approach")
        return PROMPT_ZERO_SHOT

# Global variable to store config
_config = {}

LABEL_MAP = {
    "cf0": "PROSE", # "auto" color, usually interpreted as black
    "rgb(0,0,0)": "PROSE",
    "rgb(253,128,8)": "INCOMPLETE_VERSE", # orange
    "rgb(251,2,7)": "VERSE", # red
    # add more mappings as needed
}

def set_env_vars(config_path="keys.yaml"):
    """Set OS env variables from a YAML configuration file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file {config_path} not found.")
        
    with open(config_path, "r") as f:
        keys = yaml.safe_load(f)
        for key, value in keys.items():
            os.environ[key] = str(value)

def read_jsonl(file_path):
    """Read JSONL file and yield each line as a parsed JSON object"""
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

def get_config(path="config.yaml"):
    """Load and return configuration from a YAML file."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Configuration file {path} not found.")
        
    with open(path, "r") as f:
        return yaml.safe_load(f)

def save_results(results, output_file):
    """Save results to JSONL file"""
    with open(output_file, 'w', encoding='utf-8') as f:
        for result in results:
            json_line = json.dumps(result, ensure_ascii=False)
            f.write(json_line + '\n')

def load_config(config_path="config.yaml"):
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except yaml.YAMLError as e:
        print(f"Error parsing config file: {e}")
        return {}
    
def get_metre_classifications(verse):
    with MeterComparison(load_config().get('debug_samples',0) > 0) as comparator:
        metre_detections = comparator.compare_meters(verse).results
        simple_results = {}
        for key in metre_detections.keys():
            simple_results[key] = metre_detections[key].normalized_name
        return simple_results

def parse_result_to_dict(result_string: str) -> dict:
    """Parse result string to dictionary using JsonOutputParser"""
    parser = JsonOutputParser()
    
    try:
        # Remove code block markers if present
        if result_string.startswith('```json'):
            result_string = result_string.replace('```json\n', '').replace('\n```', '')
        
        # Parse using LangChain's parser
        parsed = parser.parse(result_string)
        return parsed
        
    except Exception as e:
        print(f"❌ Failed to parse with JsonOutputParser: {e}")
        # Fallback to standard json.loads
        try:
            return json.loads(result_string)
        except json.JSONDecodeError as je:
            print(f"❌ Failed to parse JSON: {je}")
            return {"prediction": [], "error": "Failed to parse JSON"}
        

def calculate_character_level_metrics(results):
    """
    Calculate character-level precision, recall, F1, and accuracy metrics 
    using per-label micro-averaging across all samples.
    
    Args:
        results (list): List of result dictionaries from main processing loop
        
    Returns:
        dict: Comprehensive metrics per label and overall
    """
    from collections import defaultdict
    
    # Collect confusion matrix counts per label across all samples
    label_counts = defaultdict(lambda: {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})
    
    # Extract counts from each sample
    for result in results:
        if 'error' in result:
            continue  # Skip failed samples
            
        # The WindowDiff result should be stored somewhere in the result
        # We need to modify main.py to store the detailed results
        windowdiff_result = result.get('windowdiff_details', {})
        
        if 'label_details' in windowdiff_result:
            for label_name, details in windowdiff_result['label_details'].items():
                label_counts[label_name]['tp'] += details.get('tp_chars', 0)
                label_counts[label_name]['fp'] += details.get('fp_chars', 0)
                label_counts[label_name]['fn'] += details.get('fn_chars', 0)
                label_counts[label_name]['tn'] += details.get('tn_chars', 0)
    
    def safe_divide(numerator, denominator):
        """Safe division that returns 0 if denominator is 0"""
        return numerator / denominator if denominator > 0 else 0.0
    
    # Calculate metrics per label
    metrics = {}
    all_tp, all_fp, all_fn, all_tn = 0, 0, 0, 0
    
    for label_name, counts in label_counts.items():
        tp, fp, fn, tn = counts['tp'], counts['fp'], counts['fn'], counts['tn']
        
        # Per-label metrics
        precision = safe_divide(tp, tp + fp)
        recall = safe_divide(tp, tp + fn)
        f1 = safe_divide(2 * precision * recall, precision + recall)
        accuracy = safe_divide(tp + tn, tp + tn + fp + fn)
        support = tp + fn  # Total characters of this label in ground truth
        
        metrics[label_name] = {
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'accuracy': accuracy,
            'support': support,
            'confusion_matrix': {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn}
        }
        
        # Accumulate for overall metrics
        all_tp += tp
        all_fp += fp
        all_fn += fn
        all_tn += tn
    
    # Overall metrics (micro-averaged)
    overall_precision = safe_divide(all_tp, all_tp + all_fp)
    overall_recall = safe_divide(all_tp, all_tp + all_fn)
    overall_f1 = safe_divide(2 * overall_precision * overall_recall, overall_precision + overall_recall)
    overall_accuracy = safe_divide(all_tp + all_tn, all_tp + all_tn + all_fp + all_tn)
    total_characters = all_tp + all_tn + all_fp + all_fn
    
    metrics['overall'] = {
        'precision': overall_precision,
        'recall': overall_recall,
        'f1_score': overall_f1,
        'accuracy': overall_accuracy,
        'total_characters': total_characters,
        'confusion_matrix': {'tp': all_tp, 'fp': all_fp, 'fn': all_fn, 'tn': all_tn}
    }
    
    # Macro-averaged metrics (average across labels)
    if len(label_counts) > 0:
        macro_precision = sum(metrics[label]['precision'] for label in label_counts.keys()) / len(label_counts)
        macro_recall = sum(metrics[label]['recall'] for label in label_counts.keys()) / len(label_counts)
        macro_f1 = sum(metrics[label]['f1_score'] for label in label_counts.keys()) / len(label_counts)
        
        metrics['macro_avg'] = {
            'precision': macro_precision,
            'recall': macro_recall,
            'f1_score': macro_f1
        }
    
    return metrics

def print_character_level_metrics(metrics):
    """Pretty print the character-level metrics"""
    
    print("\n" + "=" * 80)
    print("📊 CHARACTER-LEVEL PERFORMANCE METRICS")
    print("=" * 80)
    
    # Per-label metrics
    for label_name in sorted(metrics.keys()):
        if label_name in ['overall', 'macro_avg']:
            continue
            
        m = metrics[label_name]
        print(f"\n🏷️  {label_name.upper()} METRICS:")
        print(f"   Precision:  {m['precision']:.4f}")
        print(f"   Recall:     {m['recall']:.4f}")
        print(f"   F1-Score:   {m['f1_score']:.4f}")
        print(f"   Accuracy:   {m['accuracy']:.4f}")
        print(f"   Support:    {m['support']:,} characters")
        
        cm = m['confusion_matrix']
        print(f"   Confusion Matrix: TP={cm['tp']:,}, FP={cm['fp']:,}, FN={cm['fn']:,}, TN={cm['tn']:,}")
    
    # Overall metrics
    if 'overall' in metrics:
        m = metrics['overall']
        print(f"\n🌟 OVERALL METRICS (Micro-Averaged):")
        print(f"   Precision:  {m['precision']:.4f}")
        print(f"   Recall:     {m['recall']:.4f}")
        print(f"   F1-Score:   {m['f1_score']:.4f}")
        print(f"   Accuracy:   {m['accuracy']:.4f}")
        print(f"   Total Characters: {m['total_characters']:,}")
    
    # Macro-averaged metrics
    if 'macro_avg' in metrics:
        m = metrics['macro_avg']
        print(f"\n📈 MACRO-AVERAGED METRICS:")
        print(f"   Precision:  {m['precision']:.4f}")
        print(f"   Recall:     {m['recall']:.4f}")
        print(f"   F1-Score:   {m['f1_score']:.4f}")
    
    print("\n" + "=" * 80)
    print("💡 INTERPRETATION GUIDE:")
    print("• Micro-avg treats each character equally (better for imbalanced datasets)")
    print("• Macro-avg treats each label equally (shows per-class performance)")
    print("• Support shows how many characters of each label exist in ground truth")
    print("• Accuracy = (TP + TN) / (TP + TN + FP + FN) per character")
    print("=" * 80)