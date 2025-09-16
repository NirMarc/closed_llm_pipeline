import utils

DATA_PATH = "1_jsonlified_raw_data\sample18,19,20,21,22,23,24,25,26,27_annotation_day2.jsonl"

def main():
    """Main function of the application."""
    utils.set_env_vars('keys.yaml') # LOAD API KEYS
    llm = utils.get_llm()
    prompt_template = utils.PROMPT
    for sample in utils.read_jsonl(DATA_PATH):
        input_text = sample.get("text", "")
        if not input_text:
            continue
        messages = prompt_template.format_messages(text=input_text)
        response = llm.invoke(messages)
        
        # Show results
        print("=== INPUT ===")
        print(input_text)
        print("=== OUTPUT ===")
        print(response.content)
        print("\n" + "="*40 + "\n")

    


if __name__ == '__main__':
    main()