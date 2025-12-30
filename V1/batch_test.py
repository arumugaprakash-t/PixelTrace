import os
import sys
import glob
import pandas as pd
from pathlib import Path
from tqdm import tqdm

# Setup Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(BASE_DIR, 'backend')
DATASET_DIR = os.path.expanduser("~/Downloads/Dataset")
OUTPUT_FILE = os.path.join(BASE_DIR, "batch_results.xlsx")

# Ensure backend imports work
sys.path.append(BACKEND_DIR)

print(f"Adding {BACKEND_DIR} to path to load engine...")

try:
    from pixel_trace_engine import PixelTraceEngine
    print("Successfully imported PixelTraceEngine.")
except ImportError as e:
    print(f"Error importing engine: {e}")
    sys.exit(1)

def get_images_from_dir(directory):
    """Recursively find all images in a directory."""
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.webp']
    images = []
    for ext in extensions:
        images.extend(glob.glob(os.path.join(directory, '**', ext), recursive=True))
    return images

def main():
    if not os.path.exists(DATASET_DIR):
        print(f"Error: Dataset directory not found at {DATASET_DIR}")
        return

    # Initialize Engine
    print("Initializing Forensic Engine...")
    try:
        engine = PixelTraceEngine()
    except Exception as e:
        print(f"Failed to initialize engine: {e}")
        return

    # Find Images
    print(f"Scanning for images in {DATASET_DIR}...")
    image_paths = get_images_from_dir(DATASET_DIR)
    print(f"Found {len(image_paths)} images.")

    results_data = []

    # Process
    print("Starting Batch Analysis...")
    for img_path in tqdm(image_paths, unit="img"):
        try:
            # Determine Ground Truth from folder structure
            # Assumption: Folder name contains 'Forged' or 'Original'
            path_parts = str(img_path).split(os.sep)
            ground_truth = "Unknown"
            if "forged" in str(img_path).lower():
                ground_truth = "Fake"
            elif "original" in str(img_path).lower() or "real" in str(img_path).lower():
                ground_truth = "Real"

            # Run Scan
            # We redirect stdout to suppress the engine's verbose printing during batch
            # or just let it print if user wants to see progress. 
            # Given tqdm, verbose print might break UI, but let's keep it simple.
            
            # Run Scan with artifacts disabled for speed and storage optimization
            scan_result = engine.run_full_scan(img_path, save_artifacts=False)
            
            summary = scan_result.get('summary', {})
            
            # Record Data
            row = {
                "Image Name": os.path.basename(img_path),
                "Relative Path": os.path.relpath(img_path, DATASET_DIR),
                "Ground Truth": ground_truth,
                "Risk Score (0-100)": summary.get('risk_score', 0),
                "Verdict": summary.get('risk_verdict', 'Error'),
                "Confidence": summary.get('confidence', 'N/A'),
                "AI Score": summary.get('breakdown', {}).get('tier2_ai_detection', 0),
                "Hard Evidence Score": summary.get('breakdown', {}).get('tier1_hard_evidence', 0),
                "Statistical Score": summary.get('breakdown', {}).get('tier3_statistical', 0),
                "Triggers": ", ".join(summary.get('triggers', []))
            }
            results_data.append(row)

        except Exception as e:
            print(f"Failed to analyze {os.path.basename(img_path)}: {e}")
            results_data.append({
                "Image Name": os.path.basename(img_path),
                "Verdict": f"Error: {str(e)}"
            })

    # Save to Excel
    print(f"Saving results to {OUTPUT_FILE}...")
    df = pd.DataFrame(results_data)
    
    # Reorder columns slightly for readability
    cols = ["Image Name", "Ground Truth", "Risk Score (0-100)", "Verdict", "Confidence", "Triggers", "Relative Path"]
    # Add remaining columns
    remaining = [c for c in df.columns if c not in cols]
    df = df[cols + remaining]
    
    df.to_excel(OUTPUT_FILE, index=False)
    print("Done!")

if __name__ == "__main__":
    main()
