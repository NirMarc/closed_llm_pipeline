from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
import os
import json
import yaml

def get_llm():
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash")

# === ORIGINAL SIMPLE PROMPT ===
PROMPT_SIMPLE = ChatPromptTemplate.from_messages([
    ("system", "The following Sanskrit text-passage may contain a mixture of verse and prose. Please extract only the verse portions, in a list format: [\n"),
    ("human", "{text}")
])

# === FEW-SHOT PROMPT ===

# Define your Sanskrit examples - FILL IN YOUR REAL EXAMPLES HERE
examples = [
    # Example 1: Text with multiple verses
    {
        "input": "ADD_YOUR_SANSKRIT_TEXT_WITH_MIXED_VERSE_AND_PROSE_HERE",
        "output": '["extracted_verse_1", "extracted_verse_2"]'
    },
    # Example 2: Text with single verse
    {
        "input": "ADD_ANOTHER_SANSKRIT_TEXT_EXAMPLE_HERE", 
        "output": '["single_extracted_verse"]'
    },
    # Example 3: Text with no verses (pure prose)
    {
        "input": "ADD_PURE_PROSE_SANSKRIT_TEXT_HERE",
        "output": '[]'
    },
    # Add more examples as needed - 3-5 examples usually work well
    # {
    #     "input": "ANOTHER_EXAMPLE",
    #     "output": '["verse"]'
    # }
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

# Create the few-shot version
PROMPT_FEW_SHOT = ChatPromptTemplate.from_messages([
    ("system", "The following Sanskrit text-passage may contain a mixture of verse and prose. Please extract only the verse portions, in a list format:"),
    few_shot_prompt,
    ("human", "{text}")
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
        print("Using Simple Prompting approach")
        return PROMPT_SIMPLE

# Global variable to store config
_config = {}

# def set_env_vars(config_path="config.yaml"):
#     """Set OS env variables from a YAML configuration file and store config globally."""
#     global _config
    
#     if not os.path.exists(config_path):
#         raise FileNotFoundError(f"Configuration file {config_path} not found.")
        
#     with open(config_path, "r") as f:
#         _config = yaml.safe_load(f)
        
#         # Set environment variables for API keys
#         for key, value in _config.items():
#             if isinstance(value, str):  # Only set string values as env vars (skip booleans, etc.)
#                 os.environ[key] = value



# def read_jsonl(file_path):
#     with open(file_path, "r", encoding="utf-8") as f:
#         for line in f:
#             if line.strip():
#                 yield json.loads(line)

LABEL_MAP = {
    "cf0": "PROSE", # "auto" color, usually interpreted as black
    "rgb(0,0,0)": "PROSE",
    "rgb(253,128,8)": "VERSE",
    "rgb(251,2,7)": "INCOMPLETE_VERSE",
    # add more mappings as needed
}

def set_env_vars(config_path="config.yaml"):
    """Set OS env variables from a YAML configuration file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file {config_path} not found.")
        
    with open(config_path, "r") as f:
        keys = yaml.safe_load(f)
        for key, value in keys.items():
            os.environ[key] = value

def read_jsonl(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

