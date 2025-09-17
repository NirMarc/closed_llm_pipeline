import os
import warnings
import yaml
import random
from pathlib import Path
from eval_tools.production_windowdiff import evaluate_verse_extraction_windowdiff
# from pydantic import BaseModel, Field


# Suppress Google Cloud warnings  
os.environ["GRPC_VERBOSITY"] = "ERROR"
os.environ["GLOG_minloglevel"] = "2"
warnings.filterwarnings("ignore", category=UserWarning, module="google.*")

import utils
from utils import calculate_character_level_metrics, print_character_level_metrics
from pathlib import Path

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
    data_path = config.get('data_path', '')
    if not data_path or not Path(data_path).exists():
        print(f"❌ Error: Data file not found: {data_path}")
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
    try:
        samples = list(utils.read_jsonl(data_path))
        print(f"✅ Loaded {len(samples)} samples from {data_path}")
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
            result_string = response.content if hasattr(response, 'content') else str(response)
            
            result = utils.parse_result_to_dict(result_string)  # Convert to dict
            print(f"🔍 Usage metadata:\n{response.usage_metadata}")

            # Evaluate using WindowDiff
            print(f'type of result: {type(result)}')
            predictions = result["prediction"] if "prediction" in result else []
            # cur_score = evaluate_verse_extraction_windowdiff(predictions=predictions, ground_truth=ground_truth, source_text=input_text, window_size=3)

            # results.append({
            #     'sample_id': i+1,
            #     'input_text': input_text,
            #     'result': result,
            #     'approach': 'few-shot' if use_few_shot else 'simple',
            #     'window_diff_score': cur_score if cur_score is not None else 0.0
            # })

            # print(f"✅ Sample {i+1} processed successfully")
            # print(f"🎯 WindowDiff Score: {cur_score:.4f}")
            # print(f"📊 Result: {result}")
            # print(f"📝 Ground Truth: {ground_truth}")



            # === USE NEW MULTI-LABEL WINDOWDIFF ===
            # Single call handles all labels automatically
            overall_result = evaluate_verse_extraction_windowdiff(
                predictions=predictions, 
                ground_truth=ground_truth, 
                source_text=input_text, 
                window_size=3
            )

            # Extract scores properly
            cur_score = overall_result['overall_score']
            verse_score = overall_result['label_scores'].get('VERSE', None)
            incomplete_score = overall_result['label_scores'].get('INCOMPLETE_VERSE', None)
            scores.append(cur_score) # Store score
            # Count predictions and ground truth by label
            verse_predictions_count = len([p for p in predictions if len(p) >= 2 and p[0] == 'VERSE'])
            verse_ground_truth_count = len([g for g in ground_truth if len(g) >= 2 and g[0] == 'VERSE'])
            incomplete_predictions_count = len([p for p in predictions if len(p) >= 2 and p[0] == 'INCOMPLETE_VERSE'])
            incomplete_ground_truth_count = len([g for g in ground_truth if len(g) >= 2 and g[0] == 'INCOMPLETE_VERSE'])

            results.append({
                'sample_id': i+1,
                'input_text': input_text,
                'result': result,
                'approach': 'few-shot' if use_few_shot else 'simple',
                'window_diff_score': cur_score,
                'verse_window_diff_score': verse_score if verse_score is not None else 0.0,
                'incomplete_verse_window_diff_score': incomplete_score if incomplete_score is not None else 0.0,
                'windowdiff_details': overall_result,  # ADD THIS LINE - stores the character-level data
                'verse_predictions_count': verse_predictions_count,
                'verse_ground_truth_count': verse_ground_truth_count,
                'incomplete_predictions_count': incomplete_predictions_count,
                'incomplete_ground_truth_count': incomplete_ground_truth_count
            })

            print(f"✅ Sample {i+1} processed successfully")
            print(f"🎯 Overall WindowDiff Score: {cur_score:.4f}")
            print(f"🎯 VERSE WindowDiff Score: {verse_score:.4f}" if verse_score is not None else "🎯 VERSE WindowDiff Score: N/A")
            print(f"🎯 INCOMPLETE_VERSE WindowDiff Score: {incomplete_score:.4f}" if incomplete_score is not None else "🎯 INCOMPLETE_VERSE WindowDiff Score: N/A")
            print(f"📊 Result: {result}")
            print(f"📝 Ground Truth: {ground_truth}")
            print(f"📈 VERSE count - Pred: {verse_predictions_count}, GT: {verse_ground_truth_count}")
            print(f"📈 INCOMPLETE_VERSE count - Pred: {incomplete_predictions_count}, GT: {incomplete_ground_truth_count}")

        except Exception as e:
            print(f"❌ Error processing sample {i+1}: {e}")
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
        os.makedirs("results", exist_ok=True)
        output_file = f"results/results_{approach_name}_{len(results)}_samples.jsonl"
        utils.save_results(results, output_file)
        print(f"💾 Results saved to: {output_file}")
    except Exception as e:
        print(f"❌ Error saving results: {e}")
    
    # Summary (existing code)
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

    # ADD THIS NEW SECTION:
    # Calculate and display character-level metrics
    if results:
        char_metrics = calculate_character_level_metrics(results)
        print_character_level_metrics(char_metrics)

if __name__ == "__main__":
    main()