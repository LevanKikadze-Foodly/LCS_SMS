#!/usr/bin/env python3
"""
Bolt Food Cohort-Based SMS Campaign Generator
Generates personalized discount messages based on cohort.
"""

import pandas as pd
import re
from typing import Dict


def clean_phone(phone: str) -> str:
    """
    Remove '+' characters from phone number.
    
    Args:
        phone: Phone number string
        
    Returns:
        Cleaned phone number
    """
    if pd.isna(phone):
        return ""
    return str(phone).replace("+", "")


def extract_cohort_number(cohort: str) -> int:
    """
    Extract numeric cohort value from cohort string.
    Examples: '41-FFD20' -> 41, '42' -> 42, '5' -> 5
    
    Args:
        cohort: Cohort string (can be '41-FFD20', '42', etc.)
        
    Returns:
        Numeric cohort value or 0 if cannot parse
    """
    if pd.isna(cohort):
        return 0
    
    # Try to extract the first number from the string
    match = re.match(r'^(\d+)', str(cohort))
    if match:
        return int(match.group(1))
    return 0


def get_discount_text(cohort_num: int, language: str = 'en') -> str:
    """
    Get discount text based on cohort number and language.
    
    Args:
        cohort_num: Numeric cohort value
        language: 'ka' for Georgian, 'en' for English
        
    Returns:
        Discount text in specified language
    """
    if language == 'ka':
        # Georgian discount text
        if cohort_num == 41:
            return "20% ფასდაკლება"
        elif cohort_num in [42, 5]:
            return "15% ფასდაკლება"
        elif cohort_num == 6:
            return "10% ფასდაკლება"
        else:
            return "10% ფასდაკლება"
    else:
        # English discount text
        if cohort_num == 41:
            return "20% food discount"
        elif cohort_num in [42, 5]:
            return "15% food discount"
        elif cohort_num == 6:
            return "10% food discount"
        else:
            return "10% food discount"


def generate_message(cohort_num: int) -> str:
    """
    Generate personalized SMS message based on cohort.
    
    Args:
        cohort_num: Numeric cohort value
        
    Returns:
        Complete SMS message
    """
    georgian_discount = get_discount_text(cohort_num, 'ka')
    english_discount = get_discount_text(cohort_num, 'en')
    
    # Georgian part with discount
    georgian_text = f"შენ Bolt Food-სგან საჩუქარი გაქვს: {georgian_discount} და უფასო მიტანა! გამოიყენე შეთავაზება 31 დეკემბრამდე Bolt Food-ის რჩეული რესტორნებიდან შეკვეთისას."
    
    # English part with discount
    english_text = f"You have a gift from Bolt Food: {english_discount} and free delivery! Enjoy this special deal until December 31 and order your favorite dish from Bolt Food's restaurants. https://boltfood.onelink.me/gEr4/x1irdgt2"
    
    return f"{georgian_text}\n{english_text}"


def process_csv(input_file: str, output_file: str = None, test_mode: bool = False, sample_size: int = 10):
    """
    Process CSV file with cohort-based message generation.
    
    Args:
        input_file: Path to input CSV
        output_file: Path to output CSV (optional)
        test_mode: If True, only process sample_size rows and show preview
        sample_size: Number of rows to process in test mode
    """
    # Read CSV
    print(f"Reading {input_file}...")
    df = pd.read_csv(input_file, encoding='utf-8')
    
    print(f"Loaded {len(df)} rows")
    print(f"Columns: {list(df.columns)}")
    
    # Test mode: only process first N rows
    if test_mode:
        print(f"\n{'='*80}")
        print(f"TEST MODE: Processing first {sample_size} rows")
        print(f"{'='*80}\n")
        df_sample = df.head(sample_size).copy()
    else:
        df_sample = df.copy()
    
    # Store original phone for preview
    df_sample['original_phone'] = df_sample['Phone'].copy()
    
    # Clean phone numbers (remove '+')
    print("Cleaning phone numbers...")
    df_sample['Phone'] = df_sample['Phone'].apply(clean_phone)
    
    # Extract cohort number
    print("Extracting cohort numbers...")
    df_sample['cohort_num'] = df_sample['Cohort'].apply(extract_cohort_number)
    
    # Generate messages
    print("Generating messages...")
    df_sample['message'] = df_sample['cohort_num'].apply(generate_message)
    
    # Preview in test mode
    if test_mode:
        print("\n" + "="*120)
        print("PREVIEW TABLE")
        print("="*120)
        
        # Create preview DataFrame
        preview_df = df_sample[[
            'Distinct ID', 
            'original_phone', 
            'Phone',
            'Cohort',
            'cohort_num'
        ]].copy()
        
        # Add truncated message for display
        preview_df['message_preview'] = df_sample['message'].apply(
            lambda x: x[:80] + "..." if len(x) > 80 else x
        )
        
        # Print with better formatting
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.max_colwidth', 50)
        print(preview_df.to_string(index=False))
        print("="*120)
        
        # Show full message examples for different cohorts
        print("\nFULL MESSAGE EXAMPLES BY COHORT:")
        print("="*120)
        
        unique_cohorts = df_sample['cohort_num'].unique()
        for cohort in sorted(unique_cohorts):
            example = df_sample[df_sample['cohort_num'] == cohort].iloc[0]
            print(f"\nCohort {cohort} (from '{example['Cohort']}'):")
            print("-" * 80)
            print(example['message'])
            print("-" * 80)
        
        # Statistics
        print("\nCOHORT DISTRIBUTION:")
        print("="*120)
        cohort_counts = df_sample['cohort_num'].value_counts().sort_index()
        for cohort, count in cohort_counts.items():
            discount = get_discount_text(cohort, 'en')
            print(f"  Cohort {cohort}: {count} rows → {discount}")
        print("="*120)
        
        return df_sample
    
    # Prepare output DataFrame
    output_df = df_sample[[
        'Distinct ID',
        'Cohort', 
        'Phone',
        'message'
    ]].copy()
    
    # Save to CSV if output file specified
    if output_file:
        print(f"\nSaving to {output_file}...")
        output_df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"✓ Saved {len(output_df)} rows to {output_file}")
        
        # Statistics
        print("\nFINAL STATISTICS:")
        print("="*80)
        cohort_counts = df_sample['cohort_num'].value_counts().sort_index()
        for cohort, count in cohort_counts.items():
            discount = get_discount_text(cohort, 'en')
            print(f"  Cohort {cohort}: {count} rows → {discount}")
        print("="*80)
    
    return output_df


def main():
    """Main execution function."""
    import sys
    
    input_file = "numbers.csv"
    output_file = "output.csv"
    
    # Check if file exists
    try:
        with open(input_file, 'r'):
            pass
    except FileNotFoundError:
        print(f"Error: {input_file} not found!")
        return
    
    print("="*80)
    print("BOLT FOOD COHORT-BASED SMS CAMPAIGN GENERATOR")
    print("="*80)
    print()
    
    # Step 1: Run test on first 10 rows
    print("STEP 1: Running test on first 10 rows...\n")
    test_df = process_csv(input_file, test_mode=True, sample_size=10)
    
    # Ask for confirmation
    print("\n" + "="*80)
    response = input("\nTest completed. Proceed with full processing? (yes/no): ")
    if response.lower() != 'yes':
        print("Processing cancelled.")
        return
    
    # Step 2: Process full dataset
    print("\n" + "="*80)
    print("STEP 2: Processing full dataset...\n")
    output_df = process_csv(input_file, output_file=output_file, test_mode=False)
    
    print("\n✓ Pipeline completed successfully!")
    print(f"  Input:  {input_file}")
    print(f"  Output: {output_file}")


if __name__ == "__main__":
    main()
