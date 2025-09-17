import os
import warnings
import yaml
import random
from pathlib import Path
import traceback
from eval_tools.production_windowdiff import evaluate_verse_extraction_windowdiff
import utils
from pathlib import Path
import json


# Suppress Google Cloud warnings  
os.environ["GRPC_VERBOSITY"] = "ERROR"
os.environ["GLOG_minloglevel"] = "2"
warnings.filterwarnings("ignore", category=UserWarning, module="google.*")

def load_config(config_path="config.yaml"):
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except yaml.YAMLError as e:
        print(f"Error parsing config file: {e}")
        return {}


def main():
    # Load API keys first
    try:
        utils.set_env_vars("keys.yaml")
        print("🔑 API keys loaded from keys.yaml")
    except:
        print("⚠️ No keys.yaml found, assuming API keys are set")
    
    scores = [] # To store evaluation scores

    # Load configuration
    config = load_config()
    
    # Set random seed for reproducibility
    random.seed(config.get('seed', 42))
    
    # Print configuration
    print("=" * 50)
    print("VERSE EXTRACTION - Configuration")
    print("=" * 50)
    for key, value in config.items():
        print(f"  {key}: {value}")
    print("=" * 50)
    
    # Check if data file exists
    data_dir = config.get('data_dir', '')
    if not data_dir or not Path(data_dir).exists():
        print(f"❌ Error: Data dir not found: {data_dir}")
        return
    
    # Initialize the LLM with config
    try:
        llm = utils.get_llm(
            temperature=config.get('temperature', 0.3),
            model_name=config.get('model_name', "gemini-2.5-flash")
        )
        print(f"✅ LLM initialized: {config.get('model_name', 'gemini-2.5-flash')}")
    except Exception as e:
        print(f"❌ Error initializing LLM: {e}")
        return
    
    # Load samples
    data_dir = Path(os.path.join(data_dir, "1_jsonlified"))  # Ensure data_dir is a Path object for easier manipulation

    samples = []
    try:
        # Iterate over all .jsonl files in the directory
        for file in data_dir.glob('*.jsonl'):
            samples.extend(utils.read_jsonl(file))
            print(f"✅ Loaded {len(samples)} samples from {len(list(data_dir.glob('*.jsonl')))} files in {data_dir}")
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return
    
    # Apply debug sampling if specified
    debug_samples = config.get('debug_samples', 0)
    if debug_samples > 0:
        samples = samples[:debug_samples]
        print(f"🐛 Debug mode: processing only {len(samples)} samples")
    
    # Get the appropriate prompt
    use_few_shot = config.get('few_shot', True)
    prompt = utils.get_prompt(use_few_shot=use_few_shot)
    
    print(f'prompt:\nprompt={prompt}')
    # Create chain
    chain = prompt | llm
    
    print("=" * 50)
    
    # Process samples
    results = []
    for i, sample in enumerate(samples):
        input_text = sample.get("text", "")
        ground_truth = sample.get("ground_truth", [])
        if not input_text:
            print(f"⚠️  Skipping sample {i+1}: No text found")
            continue
        
        print(f"🔄 Processing sample {i+1}/{len(samples)}")
        print(f"📄 Input length: {len(input_text)} characters")
        
        try:
            response = chain.invoke({"text": input_text})
            response_content = response.content if hasattr(response, 'content') else str(response)
            cleaned_response = response.content.strip('`').replace('json\n', '')
            try:
                result = json.loads(cleaned_response)
            except json.JSONDecodeError:
                raise ValueError(f"Invalid JSON response: {cleaned_response}")

            print(f"🔍 Usage metadata:\n{response.usage_metadata}")

            # Evaluate using WindowDiff

            predictions = result["prediction"] if "prediction" in result else []
            cur_score = evaluate_verse_extraction_windowdiff(predictions=predictions, ground_truth=ground_truth, source_text=input_text, window_size=3)
            scores.append(cur_score) # Store score
            results.append({
                'sample_id': i+1,
                'input_text': input_text,
                'result': result,
                'approach': 'few-shot' if use_few_shot else 'simple',
                'window_diff_score': cur_score if cur_score is not None else 0.0
            })

            print(f"✅ Sample {i+1} processed successfully")
            print(f"🎯 WindowDiff Score: {cur_score:.4f}")
            print(f"📊 Result: {result}")
            print(f"📝 Ground Truth: {ground_truth}")
            
        except Exception as e:
            print(f"❌ Error processing sample {i+1}: {e}")
            print(traceback.format_exc())
            results.append({
                'sample_id': i+1,
                'input_text': input_text,
                'result': None,
                'error': str(e),
                'approach': 'few-shot' if use_few_shot else 'simple',
                'window_diff_score': None
            })
        
        print("-" * 30)
    
    # Save results
    try:
        approach_name = "few_shot" if use_few_shot else "simple"
        results_dir = os.path.join(data_dir, "results")
        os.makedirs(results_dir, exist_ok=True)
        output_filename = f"results_{approach_name}_{len(results)}_samples.jsonl"
        output_file = os.path.join(results_dir, output_filename)
        utils.save_results(results, output_file)
        print(f"💾 Results saved to: {output_file}")
    except Exception as e:
        print(f"❌ Error saving results: {e}")
        print(traceback.format_exc())
    
    # Summary
    successful = len([r for r in results if 'error' not in r])
    print("=" * 50)
    print("📈 SUMMARY")
    if scores:
        avg_score = sum(scores) / len(scores)
        print(f"🎯 Average WindowDiff Score: {avg_score:.4f}")
    else:
        print("🎯 No scores to report")
    print(f"✅ Successful: {successful}/{len(results)}")
    print(f"❌ Failed: {len(results) - successful}/{len(results)}")
    print("=" * 50)

if __name__ == "__main__":
    main()