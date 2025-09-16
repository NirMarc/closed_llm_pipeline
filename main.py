import utils

DATA_PATH = "1_jsonlified_raw_data\sample18,19,20,21,22,23,24,25,26,27_annotation_day2.jsonl"

def main():
    """Main function of the application."""
    # Load configuration and set environment variables
    utils.set_env_vars('keys.yaml')  # This now also loads config into utils._config
    
    # Get configuration
    config = utils.get_config()
    
    # Initialize LLM
    llm = utils.get_llm()
    
    # Get the appropriate prompt based on configuration
    use_few_shot = False
    prompt_template = utils.get_prompt(use_few_shot=use_few_shot)
    
    # Process each sample
    for sample in utils.read_jsonl(DATA_PATH):
        input_text = sample.get("text", "")
        if not input_text:
            continue
            
        # Format messages and get response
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