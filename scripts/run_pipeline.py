import sys
import logging
import argparse
import subprocess
from pathlib import Path

from src.core.config import PipelineConfig
from src.importing.service import ImportService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="Multi-agent financial transaction OFX import pipeline"
    )
    
    # Input options
    parser.add_argument(
        "--input",
        nargs="*",
        default=[],
        help="OFX file paths or glob patterns (e.g., data/inputs/a.ofx *.ofx)"
    )
    parser.add_argument(
        "--input-dir",
        type=str,
        default=None,
        help="Directory to scan for .ofx files"
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Recursively scan --input-dir for .ofx files"
    )
    
    # Database options
    parser.add_argument(
        "--db",
        type=str,
        default="sqlite:///data/finance.db",
        help="Database connection URL (default: sqlite:///data/finance.db)"
    )
    
    # Deduplication strategy
    parser.add_argument(
        "--on-duplicate",
        choices=["skip", "reimport", "fail"],
        default="skip",
        help="Strategy for handling already-imported files: skip (default), reimport, or fail"
    )
    
    # Classification options
    parser.add_argument(
        '--classify',
        action='store_true',
        default=True,
        help="Run classification after import (default: True, use --no-classify to disable)"
    )
    parser.add_argument(
        '--no-classify',
        dest='classify',
        action='store_false',
        help="Skip classification step"
    )
    parser.add_argument(
        '--classifier',
        choices=['llama', 'ml'],
        default='llama',
        help="Classifier to use: 'llama' (GenAI local, default) or 'ml' (trained models)"
    )
    
    args = parser.parse_args()
    
    try:
        # Resolve configuration
        config = PipelineConfig.from_cli_args(
            input_args=args.input if args.input else None,
            input_dir=args.input_dir,
            recursive=args.recursive,
            on_duplicate=args.on_duplicate,
            db_url=args.db,
        )
        
        logger.info(f"Pipeline config: {len(config.input_files)} file(s), "
                   f"db={config.db_url}, on_duplicate={config.on_duplicate}")
        
        # Initialize and run import service
        service = ImportService(config.db_url)
        summary = service.import_files(config.input_files, config.on_duplicate)
        
        # Print summary
        print("\n" + "=" * 60)
        print("✅ IMPORT COMPLETED")
        print("=" * 60)
        print(f"Batch ID:              {summary.batch_id}")
        print(f"Files imported:        {summary.files_imported}")
        print(f"Files skipped:         {summary.files_skipped}")
        print(f"Files failed:          {summary.files_failed}")
        print(f"Transactions inserted: {summary.transactions_inserted}")
        print(f"Transactions skipped:  {summary.transactions_skipped}")
        
        if summary.errors:
            print(f"\nErrors:")
            for error in summary.errors:
                print(f"  - {error}")
        
        print("=" * 60)
        
        # Step 2: Classify transactions (if enabled and transactions were imported)
        if args.classify and summary.transactions_inserted > 0:
            print("\n" + "=" * 60)
            
            if args.classifier == 'llama':
                print("🦙 RUNNING LLAMA CLASSIFICATION (GenAI)")
                print("=" * 60)
                
                try:
                    classify_script = Path(__file__).parent / "classify_with_llama.py"
                    result = subprocess.run(
                        [sys.executable, str(classify_script)],
                        capture_output=True,
                        text=True,
                        check=True
                    )
                    print(result.stdout)
                    print("✅ Llama classification completed successfully")
                    print("=" * 60)
                except subprocess.CalledProcessError as e:
                    print(f"⚠️ Llama classification failed: {e}")
                    print(f"Stderr: {e.stderr}")
                    print("=" * 60)
                    # Don't fail the whole pipeline if classification fails
                    
            else:  # args.classifier == 'ml'
                print("🤖 RUNNING ML CLASSIFICATION")
                print("=" * 60)
                
                try:
                    classify_script = Path(__file__).parent / "classify_with_ml.py"
                    result = subprocess.run(
                        [sys.executable, str(classify_script)],
                        capture_output=True,
                        text=True,
                        check=True
                    )
                    print(result.stdout)
                    print("✅ ML classification completed successfully")
                    print("=" * 60)
                except subprocess.CalledProcessError as e:
                    print(f"⚠️ ML classification failed: {e}")
                    print(f"Stderr: {e.stderr}")
                    print("=" * 60)
                    # Don't fail the whole pipeline if classification fails
                    
        elif args.classify and summary.transactions_inserted == 0:
            print("\nℹ️ No new transactions to classify")
        
        sys.exit(summary.exit_code())
    
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        print(f"\n❌ Error: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
