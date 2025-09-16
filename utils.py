from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import ChatPromptTemplate
import os
import json
import yaml

def get_llm():
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash")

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

PROMPT_TEMPLATE =  ChatPromptTemplate.from_messages([
    ("system", PROMPT["system"]),
    ("user", PROMPT["user"])
])

LABEL_MAP = {
    "cf0": "PROSE", # "auto" color, usually interpreted as black
    "rgb(0,0,0)": "PROSE",
    "rgb(253,128,8)": "INCOMPLETE_VERSE", # orange
    "rgb(251,2,7)": "VERSE", # red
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