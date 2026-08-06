#!/usr/bin/env python3
"""CLI interface for GEO Auditor."""

import argparse
import sys
from src.pipeline import run_audit
from src.reporting.html_report import generate_html_report
from src.reporting.json_export import export_json


def main():
    parser = argparse.ArgumentParser(
        description="GEO Auditor - AI Visibility Audit Tool"
    )
    parser.add_argument(
        "url",
        help="URL to audit (e.g., https://example.com)"
    )
    parser.add_argument(
        "--output-dir",
        default="output/reports",
        help="Directory to save reports (default: output/reports)"
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Disable LLM-based executive summary"
    )
    
    args = parser.parse_args()
    
    print(f"🔍 Auditing {args.url}...")
    
    try:
        result = run_audit(args.url, use_llm=not args.no_llm)
        
        print(f"\n✅ Audit complete!")
        print(f"   Overall Score: {result.overall_score:.1f}/{result.max_possible_score:.1f}")
        
        # Generate reports
        html_path = generate_html_report(result, output_dir=args.output_dir)
        json_path = export_json(result, output_dir=args.output_dir)
        
        print(f"\n📄 Reports generated:")
        print(f"   HTML: {html_path}")
        print(f"   JSON: {json_path}")
        
        # Print summary
        print(f"\n📊 Summary:")
        print(f"   {result.executive_summary.overall_message}")
        
        if result.errors:
            print(f"\n⚠️  Warnings:")
            for error in result.errors:
                print(f"   - {error}")
        
    except Exception as e:
        print(f"❌ Audit failed: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()