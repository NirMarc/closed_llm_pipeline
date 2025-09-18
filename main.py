import os
import warnings
import random
from pathlib import Path
import traceback
from eval_tools.production_windowdiff import evaluate_verse_extraction_windowdiff
import utils
from utils import calculate_character_level_metrics, print_character_level_metrics
from pathlib import Path
import json

# Suppress Google Cloud warnings  
os.environ["GRPC_VERBOSITY"] = "ERROR"
os.environ["GLOG_minloglevel"] = "2"
warnings.filterwarnings("ignore", category=UserWarning, module="google.*")

def main():
    # Load API keys first
    try:
        utils.set_env_vars("keys.yaml")
        print("🔑 API keys loaded from keys.yaml")
    except:
        print("⚠️ No keys.yaml found, assuming API keys are set")
    
    scores = [] # To store evaluation scores

    # Load configuration
    config = utils.load_config()
    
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
    json_dir_name = "1_jsonlified"
    if config.get('use_post_process', False):
        print("Using post-processed data")
        json_dir_name = json_dir_name + "_post_processed"
    json_dir = Path(os.path.join(data_dir, json_dir_name))  # Ensure data_dir is a Path object for easier manipulation

    samples = []
    try:
        # Iterate over all .jsonl files in the directory
        for file in json_dir.glob('*.jsonl'):
            samples.extend(utils.read_jsonl(file))
            print(f"✅ Loaded {len(samples)} samples from {len(list(json_dir.glob('*.jsonl')))} files in {json_dir}")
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
            for element in predictions:
                element.append(utils.get_metre_classifications(element[1]))
            cur_score = evaluate_verse_extraction_windowdiff(predictions=predictions, ground_truth=ground_truth, source_text=input_text, window_size=3)

            result_string = response.content if hasattr(response, 'content') else str(response)
            
            result = utils.parse_result_to_dict(result_string)  # Convert to dict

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

    # ADD THIS NEW SECTION:
    # Calculate and display character-level metrics
    if results:
        char_metrics = calculate_character_level_metrics(results)
        print_character_level_metrics(char_metrics)

if __name__ == "__main__":
    main()