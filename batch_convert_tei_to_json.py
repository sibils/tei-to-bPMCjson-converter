#!/usr/bin/env python3
"""
Batch TEI to BiodiversityPMC JSON Converter

Converts all TEI files in a directory along with their metadata JSON files

Usage:
    python batch_convert_tei_to_json.py
"""

import os
import sys
from pathlib import Path
import subprocess

# Directories
METADATA_DIR = Path("/tmp/metadata/metadata")
TEI_DIR = Path("/tmp/tei/tei")
OUTPUT_DIR = Path("/tmp/biodiversity_json")
CONVERTER_SCRIPT = Path("/home/claude/tei_to_biodiversity_json.py")

def main():
    # Create output directory
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # Find all TEI files
    tei_files = sorted(TEI_DIR.glob("*.xml"))
    
    print("="*70)
    print("Batch TEI to BiodiversityPMC JSON Converter")
    print("="*70)
    print(f"TEI files found: {len(tei_files)}")
    print(f"Output directory: {OUTPUT_DIR}")
    print()
    
    successful = 0
    failed = 0
    skipped = 0
    
    for i, tei_file in enumerate(tei_files, 1):
        # Extract Work ID from filename (e.g., W176565291.xml -> W176565291)
        work_id = tei_file.stem
        
        metadata_file = METADATA_DIR / f"{work_id}.json"
        output_file = OUTPUT_DIR / f"{work_id}.json"
        
        # Check if metadata exists
        if not metadata_file.exists():
            print(f"[{i}/{len(tei_files)}] {work_id}: ⚠️  No metadata file, skipping")
            skipped += 1
            continue
        
        # Check if output already exists
        if output_file.exists():
            print(f"[{i}/{len(tei_files)}] {work_id}: ⏭️  Already exists, skipping")
            skipped += 1
            continue
        
        # Convert
        try:
            result = subprocess.run(
                ["python3", str(CONVERTER_SCRIPT), str(metadata_file), str(tei_file), str(output_file)],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                print(f"[{i}/{len(tei_files)}] {work_id}: ✓")
                successful += 1
            else:
                print(f"[{i}/{len(tei_files)}] {work_id}: ✗ Error")
                print(f"  {result.stderr[:100]}")
                failed += 1
        
        except subprocess.TimeoutExpired:
            print(f"[{i}/{len(tei_files)}] {work_id}: ✗ Timeout")
            failed += 1
        except Exception as e:
            print(f"[{i}/{len(tei_files)}] {work_id}: ✗ {str(e)[:50]}")
            failed += 1
    
    print()
    print("="*70)
    print("BATCH CONVERSION COMPLETE")
    print("="*70)
    print(f"✅ Successful: {successful}")
    print(f"✗ Failed: {failed}")
    print(f"⏭️  Skipped: {skipped}")
    print(f"📁 Output: {OUTPUT_DIR}")
    print()
    
    if successful > 0:
        print(f"Example output file:")
        example = list(OUTPUT_DIR.glob("*.json"))[0]
        print(f"  {example}")
        print()
        print(f"To view: cat {example} | head -50")


if __name__ == '__main__':
    main()
