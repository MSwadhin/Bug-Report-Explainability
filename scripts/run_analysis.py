#!/usr/bin/env python3
"""
Master orchestration script for BLEU evaluation analysis pipeline.
Runs all analysis scripts in sequence to generate complete reproducible results.

Usage:
    python3 run_analysis.py [--skip-viz] [--skip-tables] [--skip-report]

Options:
    --skip-viz      Skip visualization generation (faster for testing)
    --skip-tables   Skip table generation
    --skip-report   Skip report generation
"""

import sys
import subprocess
from pathlib import Path
import argparse

SCRIPT_DIR = Path(__file__).parent
SCRIPTS = [
    ('generate_visualizations.py', 'Generating visualizations...'),
    ('generate_tables.py', 'Generating tables...'),
    ('generate_research_report.py', 'Generating research report...'),
]

def run_script(script_name: str, description: str) -> bool:
    """Run a single script and report results."""
    script_path = SCRIPT_DIR / script_name
    
    if not script_path.exists():
        print(f"✗ ERROR: {script_name} not found at {script_path}")
        return False
    
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            check=True,
            capture_output=False
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ ERROR: {script_name} failed with exit code {e.returncode}")
        return False

def main():
    """Main orchestration."""
    parser = argparse.ArgumentParser(
        description='Run complete BLEU evaluation analysis pipeline'
    )
    parser.add_argument('--skip-viz', action='store_true', help='Skip visualization generation')
    parser.add_argument('--skip-tables', action='store_true', help='Skip table generation')
    parser.add_argument('--skip-report', action='store_true', help='Skip report generation')
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("BLEU EVALUATION ANALYSIS PIPELINE")
    print("="*60)
    print(f"Working directory: {SCRIPT_DIR.parent}")
    print("")
    
    skip_flags = {
        'generate_visualizations.py': args.skip_viz,
        'generate_tables.py': args.skip_tables,
        'generate_research_report.py': args.skip_report,
    }
    
    results = []
    for script, desc in SCRIPTS:
        if skip_flags.get(script, False):
            print(f"\n⊘ SKIPPED: {desc}")
            results.append((script, 'SKIPPED'))
        else:
            success = run_script(script, desc)
            results.append((script, 'SUCCESS' if success else 'FAILED'))
    
    print("\n" + "="*60)
    print("PIPELINE SUMMARY")
    print("="*60)
    for script, status in results:
        symbol = "✓" if status == "SUCCESS" else ("⊘" if status == "SKIPPED" else "✗")
        print(f"{symbol} {script:<40} {status}")
    
    failed = sum(1 for _, s in results if s == 'FAILED')
    if failed > 0:
        print(f"\n✗ Pipeline completed with {failed} error(s)")
        return 1
    else:
        print(f"\n✓ Pipeline completed successfully!")
        return 0

if __name__ == "__main__":
    sys.exit(main())
