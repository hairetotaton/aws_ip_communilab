#!/usr/bin/env python3
"""
Excel to CSV Converter
Converts each sheet in an Excel file to separate CSV files.
"""

import pandas as pd
import os
import sys
from pathlib import Path

def xlsx_to_csv(xlsx_file, output_dir=None):
    """
    Convert each sheet of an Excel file to separate CSV files.
    
    Args:
        xlsx_file (str): Path to the Excel file
        output_dir (str, optional): Output directory for CSV files. Defaults to same directory as Excel file.
    
    Returns:
        list: List of created CSV file paths
    """
    try:
        # Convert to Path object for easier manipulation
        xlsx_path = Path(xlsx_file)
        
        # Check if file exists
        if not xlsx_path.exists():
            raise FileNotFoundError(f"Excel file not found: {xlsx_file}")
        
        # Set output directory
        if output_dir is None:
            output_dir = xlsx_path.parent
        else:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
        
        # Read all sheets from Excel file
        excel_data = pd.read_excel(xlsx_file, sheet_name=None)
        
        created_files = []
        
        # Convert each sheet to CSV
        for sheet_name, df in excel_data.items():
            # Clean sheet name for filename (remove invalid characters)
            clean_name = "".join(c for c in sheet_name if c.isalnum() or c in (' ', '-', '_')).strip()
            clean_name = clean_name.replace(' ', '_')
            
            # Create CSV filename
            csv_filename = f"{xlsx_path.stem}_{clean_name}.csv"
            csv_path = output_dir / csv_filename
            
            # Save to CSV
            df.to_csv(csv_path, index=False, encoding='utf-8')
            created_files.append(str(csv_path))
            
            print(f"✅ Converted sheet '{sheet_name}' → {csv_path}")
        
        print(f"\n📊 Successfully converted {len(created_files)} sheets to CSV")
        return created_files
        
    except Exception as e:
        print(f"❌ Error converting Excel file: {e}")
        return []

def main():
    """Main function for command line usage"""
    if len(sys.argv) < 2:
        print("Usage: python xlsx_to_csv.py <excel_file> [output_directory]")
        print("\nExample:")
        print("  python xlsx_to_csv.py data.xlsx")
        print("  python xlsx_to_csv.py data.xlsx ./csv_output/")
        sys.exit(1)
    
    xlsx_file = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Convert Excel to CSV
    created_files = xlsx_to_csv(xlsx_file, output_dir)
    
    if created_files:
        print("\n📁 Created CSV files:")
        for file_path in created_files:
            print(f"  • {file_path}")
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()