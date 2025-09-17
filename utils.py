from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
import os
import json
import yaml
from langchain_core.output_parsers import JsonOutputParser
import json

def get_llm(temperature=0.7, model_name="gemini-2.5-flash"):
    """Initialize LLM with specified parameters"""
    return ChatGoogleGenerativeAI(
        model=model_name,
        temperature=temperature
    )

PROMPT = {
    "system": """You are a professional linguist and philologist specializing in ancient Sanskrit. You are tasked with extracting verses from a text containing prose and/or verse:
Your task is to analyze a given text written in Sanskrit and extract any VERSE or INCOMPLETE_VERSE it contains.
Definitions:
A VERSE: a short passage/stanza of poetry, typically consisting of multiple lines with a specific meter and rhyme scheme. In Sanskrit, verses often follow traditional metrical patterns such as shloka, anuṣṭubh, etc.
An INCOMPLETE_VERSE: a passage that appears to be part of a verse (but not all of it).
Annotation Guideline:
- A sample might have 0, 1 or even multiple verses.
- Think carefully about cultural and topical relevance in ancient Sanskrit.
- If detected, write the verse exactly as it appears in the sentence, without any changes. Only answer in JSON.
Return your output as a JSON with "prediction" key. The value is a list of lists. Each each with:
- LABEL: "VERSE" or "INCOMPLETE_VERSE"
- SPAN: the exact text span that contains the verse (minimal required span)
Example for an output: [["INCOMPLETE_VERSE", "bhadro mando mṛgaśceti vijñeyās trividhā gajaḥ"]]
If no verses are found, return an empty list under the "prediction" key.
Only respond with the JSON output, do not include any additional text or explanations.
""",
    "user": "Text: {text}\n"
}

PROMPT_ZERO_SHOT =  ChatPromptTemplate.from_messages([
    ("system", PROMPT["system"]),
    ("user", PROMPT["user"])
])

# === FEW-SHOT PROMPT ===
# Define your Sanskrit examples with CORRECTED output format
examples = [
    # Example 1: Text with multiple verses
    {
        "input": "latāpratānodgrathitaiḥ sa keśair adhijyadhanvā vicacāra dāvam |\nrakṣāpadeśān munihomadhenor vanyān vineṣyann iva duṣṭasattvān\n || 8 ||\n\n\nlate\nti | latānāṃ kṛṣṇalatānāṃ vistāreṇa \nudgrathitaiḥ\n \nkeśaiḥ\n upalakṣitaḥ. itthaṃbhūte tṛtīyā iti gopālajātiḥ | adhirūḍhā jyā yasya tat | “prādibhyo dhātujasya” iti samāsaḥ | adhijyaṃ dhanuḥ yasya saḥ \nadhijyadhanvā\n, “dhanuṣaś ca” ity anaṅ  | “dhanuścāpau dhanvaśarāsanakodaṇḍa” “kālādhvanoḥ” ity am | \nmunihomadhenoḥ\n \nrakṣāpadeśād\n rakṣaṇavyājād \nvanyān\n vane bhavān \nduṣṭasattvān\n duṣṭān jantūn vyāghrādīn “dravyāsu vyavasāyeṣu sattvam astrī tu jantuṣu” \nvineṣyan\n śikṣāpayiṣyan \niva\n \ndāvaṃ\n vanaṃ \nvicacāra\n | “vane ca vanavahnau ca dāvo dava iṣyate” –iti śāśvataḥ, vane cacārety arthaḥ | “kāladeśādhvagantavyāḥ karmasaṃjñā hy akarmaṇām” iti dāvasya karmatvam || 8 ||",
        "output": '{"prediction": [["VERSE", "latāpratānodgrathitaiḥ sa keśair adhijyadhanvā vicacāra dāvam |\nrakṣāpadeśān munihomadhenor vanyān vineṣyann iva duṣṭasattvān\n ||"], ["INCOMPLETE_VERSE", "dhanuścāpau dhanvaśarāsanakodaṇḍa"], ["INCOMPLETE_VERSE", "dravyāsu vyavasāyeṣu sattvam astrī tu jantuṣu"],["INCOMPLETE_VERSE", "kāladeśādhvagantavyāḥ karmasaṃjñā hy akarmaṇām"]]}'
    },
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