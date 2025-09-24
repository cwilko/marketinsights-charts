#!/usr/bin/env python3
"""
Bond ID Extraction Prototype

This script demonstrates how to extract bond identifiers (Currency | ISIN | Short Code)
from Hargreaves Lansdown bond pages based on the investigation findings.

Pattern: "GBP | GB00BZ1NTB69 | BZ1NTB6"
- Currency: Always GBP for these pages
- ISIN: 12-character identifier from bond name text  
- Short Code: Extracted from bond link URL
"""

import time
import platform
import os
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

def setup_chrome_options():
    """Configure Chrome options for extraction."""
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox") 
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--remote-debugging-port=9227")
    return options

def get_chrome_service():
    """Get Chrome service for local development environment."""
    try:
        system_paths = [
            '/usr/local/bin/chromedriver',
            '/opt/homebrew/bin/chromedriver',
            '/usr/bin/chromedriver'
        ]
        
        for path in system_paths:
            if os.path.exists(path):
                print(f"Using ChromeDriver from: {path}")
                return Service(path)
        
        print("Using ChromeDriver from PATH")
        return Service()
        
    except Exception as e:
        print(f"Chrome service setup error: {e}")
        return Service()

def extract_bond_identifiers(bond_name_text, bond_link_url):
    """
    Extract bond identifiers from bond name text and link URL.
    
    Args:
        bond_name_text: Full text from the bond name cell
        bond_link_url: URL of the bond name link
        
    Returns:
        dict: Contains currency_code, isin, short_code, and combined_id
    """
    identifiers = {
        'currency_code': None,
        'isin': None,
        'short_code': None,
        'combined_id': None
    }
    
    # Extract Currency Code (always GBP for these pages)
    currency_match = re.search(r'\b(GBP|USD|EUR)\b', bond_name_text)
    if currency_match:
        identifiers['currency_code'] = currency_match.group(1)
    else:
        identifiers['currency_code'] = 'GBP'  # Default for HL UK pages
    
    # Extract ISIN (12 characters: 2 letters + 10 alphanumeric)
    isin_match = re.search(r'\b[A-Z]{2}[A-Z0-9]{10}\b', bond_name_text)
    if isin_match:
        identifiers['isin'] = isin_match.group(0)
    
    # Extract Short Code from URL
    # URL format: https://www.hl.co.uk/shares/shares-search-results/{SHORT_CODE}
    if bond_link_url:
        url_parts = bond_link_url.split('/')
        if len(url_parts) > 0:
            short_code = url_parts[-1]  # Last part of URL
            if re.match(r'^[A-Z0-9]{6,10}$', short_code):  # Validate format
                identifiers['short_code'] = short_code
    
    # Create combined ID if all parts are available
    if identifiers['currency_code'] and identifiers['isin'] and identifiers['short_code']:
        identifiers['combined_id'] = f"{identifiers['currency_code']} | {identifiers['isin']} | {identifiers['short_code']}"
    
    return identifiers

def demonstrate_extraction(url, page_name):
    """Demonstrate bond ID extraction for a specific HL page."""
    print(f"\n{'='*80}")
    print(f"BOND ID EXTRACTION DEMO: {page_name}")
    print(f"URL: {url}")
    print(f"{'='*80}")
    
    driver = None
    
    try:
        # Setup Chrome
        chrome_options = setup_chrome_options()
        service = get_chrome_service()
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        print(f"Loading page: {url}")
        driver.get(url)
        time.sleep(8)
        
        # Find table rows
        rows = driver.find_elements(By.CSS_SELECTOR, "table tr")
        print(f"Found {len(rows)} total table rows")
        
        if len(rows) <= 1:
            print("No data rows found")
            return
        
        # Extract identifiers from first 10 bonds
        extracted_bonds = []
        
        print(f"\n{'='*60}")
        print("BOND ID EXTRACTION RESULTS")
        print(f"{'='*60}")
        
        for i, row in enumerate(rows[1:11]):  # First 10 data rows
            try:
                cells = row.find_elements(By.TAG_NAME, "td")
                
                if len(cells) < 4:
                    continue
                
                # Get bond name and link from first cell
                bond_name_cell = cells[0]
                bond_name_text = bond_name_cell.text.strip()
                
                try:
                    bond_link = bond_name_cell.find_element(By.TAG_NAME, "a")
                    bond_link_url = bond_link.get_attribute("href")
                    bond_display_name = bond_link.text.strip()
                except:
                    bond_link_url = None
                    bond_display_name = bond_name_text
                
                # Extract all identifiers
                identifiers = extract_bond_identifiers(bond_name_text, bond_link_url)
                
                print(f"\n--- BOND {i+1}: {bond_display_name} ---")
                print(f"Full Cell Text: {bond_name_text}")
                print(f"Link URL: {bond_link_url}")
                print(f"Extracted Identifiers:")
                print(f"  Currency Code: {identifiers['currency_code']}")
                print(f"  ISIN: {identifiers['isin']}")
                print(f"  Short Code: {identifiers['short_code']}")
                
                if identifiers['combined_id']:
                    print(f"  🎯 COMBINED ID: {identifiers['combined_id']}")
                else:
                    print(f"  ❌ Missing data for complete ID")
                
                # Store for summary
                bond_data = {
                    'display_name': bond_display_name,
                    'identifiers': identifiers,
                    'complete': bool(identifiers['combined_id'])
                }
                extracted_bonds.append(bond_data)
                
            except Exception as e:
                print(f"Error processing bond {i+1}: {e}")
                continue
        
        # Summary statistics
        print(f"\n{'='*60}")
        print(f"EXTRACTION SUMMARY FOR {page_name}")
        print(f"{'='*60}")
        
        total_bonds = len(extracted_bonds)
        complete_ids = len([b for b in extracted_bonds if b['complete']])
        currency_found = len([b for b in extracted_bonds if b['identifiers']['currency_code']])
        isin_found = len([b for b in extracted_bonds if b['identifiers']['isin']])
        short_code_found = len([b for b in extracted_bonds if b['identifiers']['short_code']])
        
        print(f"Total bonds processed: {total_bonds}")
        print(f"Complete IDs extracted: {complete_ids}/{total_bonds} ({complete_ids/total_bonds*100:.1f}%)")
        print(f"Currency codes found: {currency_found}/{total_bonds}")
        print(f"ISINs found: {isin_found}/{total_bonds}")
        print(f"Short codes found: {short_code_found}/{total_bonds}")
        
        # Show complete IDs
        if complete_ids > 0:
            print(f"\n📋 COMPLETE BOND IDs EXTRACTED:")
            for bond in extracted_bonds:
                if bond['complete']:
                    print(f"  {bond['display_name']}: {bond['identifiers']['combined_id']}")
        
        return extracted_bonds
        
    except Exception as e:
        print(f"Demonstration error: {e}")
        import traceback
        traceback.print_exc()
        return []
        
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass

def main():
    """Main demonstration function."""
    print("Bond ID Extraction Prototype")
    print("=" * 80)
    print("Demonstrating extraction of bond identifiers from HL pages")
    print("Target format: Currency | ISIN | Short Code")
    print("=" * 80)
    
    # Pages to demonstrate
    demo_pages = [
        ("https://www.hl.co.uk/shares/corporate-bonds-gilts/bond-prices/uk-gilts", "UK Government Gilts"),
        ("https://www.hl.co.uk/shares/corporate-bonds-gilts/bond-prices/uk-index-linked-gilts", "UK Index-Linked Gilts"),
        ("https://www.hl.co.uk/shares/corporate-bonds-gilts/bond-prices/gbp-bonds", "GBP Corporate Bonds")
    ]
    
    all_results = {}
    
    for url, page_name in demo_pages:
        try:
            results = demonstrate_extraction(url, page_name)
            all_results[page_name] = results
            time.sleep(5)  # Delay between pages
            
        except Exception as e:
            print(f"Failed to process {page_name}: {e}")
            all_results[page_name] = []
    
    # Final summary across all pages
    print(f"\n{'='*80}")
    print("COMPREHENSIVE EXTRACTION SUMMARY")
    print(f"{'='*80}")
    
    total_bonds = 0
    total_complete = 0
    
    for page_name, results in all_results.items():
        complete_count = len([r for r in results if r['complete']])
        total_bonds += len(results)
        total_complete += complete_count
        
        print(f"\n{page_name}:")
        print(f"  Bonds processed: {len(results)}")
        print(f"  Complete IDs: {complete_count}")
        
        if complete_count > 0:
            success_rate = complete_count / len(results) * 100 if results else 0
            print(f"  Success rate: {success_rate:.1f}%")
    
    print(f"\n📊 OVERALL STATISTICS:")
    print(f"Total bonds processed: {total_bonds}")
    print(f"Total complete IDs extracted: {total_complete}")
    if total_bonds > 0:
        overall_success = total_complete / total_bonds * 100
        print(f"Overall success rate: {overall_success:.1f}%")
    
    print(f"\n{'='*80}")
    print("IMPLEMENTATION RECOMMENDATIONS")
    print(f"{'='*80}")
    
    print("✅ EXTRACTION METHOD CONFIRMED:")
    print("1. Currency Code: Extract from bond text (or default to 'GBP')")
    print("2. ISIN: Regex pattern [A-Z]{2}[A-Z0-9]{10} from bond name text")
    print("3. Short Code: Last part of bond link URL")
    print("4. Combined ID: Format as 'Currency | ISIN | Short Code'")
    
    print(f"\n🔧 COLLECTOR INTEGRATION:")
    print("1. Add extraction logic to all three HL collectors")
    print("2. Add new database fields: bond_isin, bond_short_code, currency_code")
    print("3. Update database schema for all bond tables")
    print("4. Test with live data collection")
    
    print(f"\nDemonstration completed at: {datetime.now()}")

if __name__ == "__main__":
    main()