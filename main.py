import json
import os
import utils
from pathlib import Path

DATA_PATH = r"1_jsonlified_raw_data\sample18,19,20,21,22,23,24,25,26,27_annotation_day2.jsonl"
INFERENCE_OUTPUT_DIR = "2_inference_output"

def main():
    """Main function of the application."""
    utils.set_env_vars('keys.yaml') # LOAD API KEYS
    llm = utils.get_llm()
    prompt_template = utils.PROMPT_TEMPLATE

    Path(INFERENCE_OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    output_file_path = os.path.join(INFERENCE_OUTPUT_DIR, 'inference_results.jsonl')

    with open(output_file_path, 'w', encoding='utf-8') as output_file:
        for sample in utils.read_jsonl(DATA_PATH):
            input_text = sample.get("text", "")
            print('Processing id:', sample.get('id', 'N/A'))
            if not input_text:
                continue
            messages = prompt_template.format_messages(text=input_text)
            response = llm.invoke(messages)
            cleaned_response = response.content.strip('`').replace('json\n', '')
            try:
                response_json = json.loads(cleaned_response)
            except json.JSONDecodeError:
                print(f"Error parsing JSON for id {sample.get('id', 'N/A')}: {cleaned_response}")
                continue

            prediction = response_json.get('prediction', '')  # Modify key if necessary

            result = {
                "id": sample.get("id"),
                "text": input_text,
                "ground_truth": sample.get("ground_truth", ""),
                "prediction": prediction
            }

            output_file.write(json.dumps(result, ensure_ascii=False) + '\n')
    print("Complete!")

if __name__ == "__main__":
    main()