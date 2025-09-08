"""
Excel/CSV File Converter with Format Detection - Jupyter Version

This script is designed to be run directly in Jupyter Notebook cells.
It detects the format of a given file and attempts to convert it to CSV format
using various methods and encodings, especially for Korean text.
"""

import os
import pandas as pd

def detect_file_type(file_path):
    """
    Detect the file type by examining file signature/magic bytes
    """
    try:
        with open(file_path, "rb") as file:
            header = file.read(16)
            
            # Excel XLSX - ZIP signature
            if header.startswith(b"PK\x03\x04"):
                return "xlsx"
            
            # Excel XLS (OLE) - D0CF11E0A1B11AE1
            elif header.startswith(b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"):
                return "xls"
            
            # CSV with BOM
            elif header.startswith(b"\xEF\xBB\xBF"):
                return "csv-utf8-bom"
            
            # UTF-16 LE BOM
            elif header.startswith(b"\xFF\xFE"):
                return "utf16-le"
            
            # UTF-16 BE BOM
            elif header.startswith(b"\xFE\xFF"):
                return "utf16-be"
            
            # Could be a plain text file (CSV) without BOM
            # Try to check if it looks like CSV
            content_sample = file.read(100)  # Read a bit more
            if b"," in content_sample or b";" in content_sample or b"\t" in content_sample:
                if all(b > 0x1F or b == 0x09 or b == 0x0A or b == 0x0D for b in content_sample):
                    # If all characters are printable or tabs/newlines
                    return "csv-unknown"
            
            return "unknown"
    except Exception as e:
        print(f"Error during file type detection: {e}")
        return "unknown"


def try_read_excel(file_path):
    """
    Attempt to read the file as an Excel file
    """
    try:
        # Try openpyxl (for XLSX)
        df = pd.read_excel(file_path, engine="openpyxl")
        print("Successfully read file as XLSX with openpyxl")
        return df, True
    except Exception as e:
        print(f"openpyxl failed: {e}")
        
        try:
            # Try xlrd (for XLS)
            df = pd.read_excel(file_path, engine="xlrd")
            print("Successfully read file as XLS with xlrd")
            return df, True
        except Exception as e:
            print(f"xlrd failed: {e}")
            
    return None, False


def try_read_csv(file_path):
    """
    Attempt to read the file as a CSV with various encodings
    """
    encodings = [
        "utf-8", "utf-8-sig", "euc-kr", "cp949",
        "latin1", "iso-8859-1", "ascii"
    ]
    
    separators = [",", ";", "\t"]
    
    for encoding in encodings:
        for sep in separators:
            try:
                df = pd.read_csv(file_path, encoding=encoding, sep=sep)
                # Check if dataframe seems valid (has multiple columns and rows)
                if df.shape[0] > 0 and df.shape[1] > 1:
                    print(f"Successfully read as CSV with encoding: {encoding}, separator: '{sep}'")
                    return df, True
            except Exception as e:
                pass  # Try next encoding/separator
    
    print("Failed to read file as CSV with any common encoding")
    return None, False


def try_read_text_file(file_path):
    """
    Attempt to open as a generic text file with various encodings
    """
    encodings = [
        "utf-8", "utf-8-sig", "euc-kr", "cp949", 
        "latin1", "iso-8859-1", "utf-16", "utf-16-le", "utf-16-be"
    ]
    
    content = None
    successful_encoding = None
    
    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding) as file:
                content = file.read(1000)  # Read a sample
                successful_encoding = encoding
                print(f"Successfully read as text file with encoding: {encoding}")
                # If we reached here, we found a working encoding
                break
        except Exception:
            pass
    
    return content, successful_encoding


def convert_file(input_file, output_file=None, encoding="utf-8-sig"):
    """
    Main conversion function that tries multiple methods
    
    Parameters:
    -----------
    input_file : str
        Path to the input file
    output_file : str, optional
        Path to the output CSV file. If None, uses the same name as input but with .csv extension
    encoding : str, optional
        Encoding to use for the output CSV file, default is utf-8-sig
        
    Returns:
    --------
    pandas.DataFrame or None
        The dataframe if conversion was successful, None otherwise
    """
    if not os.path.isfile(input_file):
        print(f"Error: Input file '{input_file}' does not exist.")
        return None
    
    if output_file is None:
        base_name = os.path.splitext(input_file)[0]
        output_file = f"{base_name}.csv"
    
    print(f"\n--- Starting conversion: {input_file} -> {output_file} ---")
    
    # Step 1: Detect file type
    file_type = detect_file_type(input_file)
    print(f"Detected file type: {file_type}")
    
    # Step 2: Try appropriate reading method based on detected type
    success = False
    df = None
    
    if file_type in ["xlsx", "xls"]:
        df, success = try_read_excel(input_file)
    
    elif file_type in ["csv-utf8-bom", "csv-unknown", "utf16-le", "utf16-be"]:
        df, success = try_read_csv(input_file)
    
    # If above methods failed, try brute force approach
    if not success:
        print("Trying alternative approaches...")
        
        # Try Excel again in case detection was wrong
        df, success = try_read_excel(input_file)
        
        # Try CSV with various encodings/separators
        if not success:
            df, success = try_read_csv(input_file)
        
        # As a last resort, try to read as text and show a sample
        if not success:
            content, text_encoding = try_read_text_file(input_file)
            if content and text_encoding:
                print("\nFile content sample (may contain encoding issues):")
                print("-" * 50)
                print(content[:500])
                print("-" * 50)
                print(f"The file appears to be a text file with encoding: {text_encoding}")
                print("It might require manual inspection or specialized handling.")
    
    # Step 3: Write to CSV if successful
    if success and df is not None:
        try:
            df.to_csv(output_file, index=False, encoding=encoding)
            print(f"\nSuccessfully converted to CSV: {output_file}")
            print(f"Used encoding: {encoding}")
            
            # Show dataframe info
            print("\nDataFrame Info:")
            print(f"Shape: {df.shape[0]} rows × {df.shape[1]} columns")
            print("\nFirst few rows:")
            print(df.head(3))
            
            return df
        except Exception as e:
            print(f"Error writing CSV file: {e}")
    
    print("\n*** Conversion failed ***")
    return None


# Example of how to use this in a Jupyter notebook:
"""
# Import the converter
from file_converter_jupyter import convert_file

# Convert your file
df = convert_file("evaluation.xlsx", "evaluation.csv", "euc-kr")

# If successful, df will contain the pandas DataFrame
if df is not None:
    # You can work directly with the dataframe
    display(df.head())
"""