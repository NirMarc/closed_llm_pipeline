from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import ChatPromptTemplate
import os
import json
import yaml

def get_llm():
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash")

PROMPT = ChatPromptTemplate.from_messages([
    ("system", "The following Sanskrit text-passage may contain a mixture of verse and prose. Please extract only the verse portions, in a list format: [\n"),
    ("human", "{text}")
])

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