#!/usr/bin/env python3
"""
Corporate bond analysis script to examine yield calculations and data from the source page.
This script analyzes the corporate bonds page to understand yield calculations and data quality.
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
    """Configure Chrome options for headless scraping."""
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox") 
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--remote-debugging-port=9225")
    return options

def get_chrome_service():
    """Get Chrome service for local development environment."""
    try:
        # Try to use system Chrome driver
        system_paths = [
            '/usr/local/bin/chromedriver',  # Common Homebrew location on macOS
            '/opt/homebrew/bin/chromedriver',  # M1 Mac Homebrew location
            '/usr/bin/chromedriver'  # Linux system location
        ]
        
        for path in system_paths:
            if os.path.exists(path):
                print(f"Using ChromeDriver from: {path}")
                return Service(path)
        
        # Fallback to PATH
        print("Using ChromeDriver from PATH")
        return Service()
        
    except Exception as e:
        print(f"Chrome service setup error: {e}")
        return Service()

def parse_bond_data(row, i):
    """Parse bond data from a table row and return detailed information."""
    try:
        cells = row.find_elements(By.TAG_NAME, "td")
        
        if len(cells) < 5:
            return None
        
        # Extract bond name
        try:
            bond_name_element = cells[0].find_element(By.TAG_NAME, "a")
            bond_name = bond_name_element.text.strip()
        except:
            return None
            
        if not bond_name:
            return None
        
        # Extract company name (first part before newline)
        company_name = bond_name.split('\n')[0] if bond_name else "Unknown"
        
        # Extract coupon rate from column 1
        coupon_text = cells[1].text.strip() if len(cells) > 1 else ""
        coupon_match = re.search(r'([0-9]+\.?[0-9]*)', coupon_text)
        coupon_rate = float(coupon_match.group(1)) if coupon_match else None
        
        # Extract maturity from column 2
        maturity_text = cells[2].text.strip() if len(cells) > 2 else ""
        
        # Extract price from column 3
        price_text = cells[3].text.strip() if len(cells) > 3 else ""
        price_match = re.search(r'([0-9]+\.?[0-9]*)', price_text)
        clean_price = float(price_match.group(1)) if price_match else None
        
        # Check if tradeable
        actions_cell = cells[4]
        action_elements = actions_cell.find_elements(By.TAG_NAME, "a") + actions_cell.find_elements(By.TAG_NAME, "button")
        
        is_tradeable = True
        disabled_reason = ""
        for element in action_elements:
            element_title = element.get_attribute("title") or ""
            if "not available" in element_title.lower():
                is_tradeable = False
                disabled_reason = element_title
                break
        
        return {
            'row': i,
            'bond_name': bond_name,
            'company_name': company_name,
            'coupon_text': coupon_text,
            'coupon_rate': coupon_rate,
            'maturity_text': maturity_text,
            'price_text': price_text,
            'clean_price': clean_price,
            'is_tradeable': is_tradeable,
            'disabled_reason': disabled_reason
        }
        
    except Exception as e:
        return {'row': i, 'error': str(e)}

def analyze_yield_calculations():
    """Analyze corporate bonds page focusing on yield calculations and data."""
    
    url = "https://www.hl.co.uk/shares/corporate-bonds-gilts/bond-prices/gbp-bonds"
    driver = None
    
    try:
        # Setup Chrome
        chrome_options = setup_chrome_options()
        service = get_chrome_service()
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        print(f"Loading corporate bonds page: {url}")
        driver.get(url)
        
        # Wait for page to load
        time.sleep(10)
        
        # Find all table rows
        rows = driver.find_elements(By.CSS_SELECTOR, "table tr")
        print(f"Found {len(rows)} total table rows")
        
        if len(rows) == 0:
            print("ERROR: No table rows found - page may not have loaded properly")
            return
        
        # Analyze header structure
        if len(rows) > 0:
            header_cells = rows[0].find_elements(By.TAG_NAME, "th")
            if not header_cells:
                header_cells = rows[0].find_elements(By.TAG_NAME, "td")
            
            headers = [cell.text.strip() for cell in header_cells]
            print(f"\\nTable headers: {headers}")
        
        bonds_data = []
        tradeable_count = 0
        non_tradeable_count = 0
        
        print("\\nAnalyzing bonds and yield data...")
        
        # Process each data row (skip header)
        for i, row in enumerate(rows[1:], 1):
            bond_data = parse_bond_data(row, i)
            
            if bond_data and 'error' not in bond_data:
                bonds_data.append(bond_data)
                
                if bond_data['is_tradeable']:
                    tradeable_count += 1
                else:
                    non_tradeable_count += 1
        
        print(f"\\n=== ANALYSIS SUMMARY ===")
        print(f"Total bonds found: {len(bonds_data)}")
        print(f"Tradeable bonds: {tradeable_count}")
        print(f"Non-tradeable bonds: {non_tradeable_count}")
        
        # Show examples of yield calculation data
        print(f"\\n=== YIELD CALCULATION DATA (First 10 Tradeable Bonds) ===")
        tradeable_bonds = [b for b in bonds_data if b['is_tradeable']]
        
        for bond in tradeable_bonds[:10]:
            print(f"\\nBond {bond['row']}: {bond['company_name']}")
            print(f"  Full name: {bond['bond_name'][:60]}...")
            print(f"  Coupon: {bond['coupon_text']} (parsed: {bond['coupon_rate']}%)")
            print(f"  Maturity: {bond['maturity_text']}")
            print(f"  Price: {bond['price_text']} (parsed: {bond['clean_price']})")
            
            # Highlight potential yield calculation issues
            issues = []
            if bond['coupon_rate'] is None:
                issues.append("No coupon rate found")
            if bond['clean_price'] is None:
                issues.append("No price found")
            if 'n/a' in bond['maturity_text'].lower():
                issues.append("N/A maturity")
            
            if issues:
                print(f"  ⚠️  Issues: {', '.join(issues)}")
        
        # Show examples of non-tradeable bonds
        print(f"\\n=== NON-TRADEABLE BONDS (First 5) ===")
        non_tradeable_bonds = [b for b in bonds_data if not b['is_tradeable']]
        
        for bond in non_tradeable_bonds[:5]:
            print(f"\\nBond {bond['row']}: {bond['company_name']}")
            print(f"  Reason: {bond['disabled_reason']}")
            print(f"  Coupon: {bond['coupon_text']}")
            print(f"  Maturity: {bond['maturity_text']}")
            print(f"  Price: {bond['price_text']}")
        
        # Data quality analysis
        print(f"\\n=== DATA QUALITY ANALYSIS ===")
        
        missing_coupon = len([b for b in bonds_data if b['coupon_rate'] is None])
        missing_price = len([b for b in bonds_data if b['clean_price'] is None])
        na_maturity = len([b for b in bonds_data if 'n/a' in b['maturity_text'].lower()])
        
        print(f"Bonds missing coupon rate: {missing_coupon}")
        print(f"Bonds missing price: {missing_price}")
        print(f"Bonds with N/A maturity: {na_maturity}")
        
        # Price range analysis
        valid_prices = [b['clean_price'] for b in bonds_data if b['clean_price'] is not None]
        valid_coupons = [b['coupon_rate'] for b in bonds_data if b['coupon_rate'] is not None]
        
        if valid_prices:
            print(f"\\nPrice range: {min(valid_prices):.2f} - {max(valid_prices):.2f}")
            print(f"Average price: {sum(valid_prices)/len(valid_prices):.2f}")
        
        if valid_coupons:
            print(f"Coupon range: {min(valid_coupons):.2f}% - {max(valid_coupons):.2f}%")
            print(f"Average coupon: {sum(valid_coupons)/len(valid_coupons):.2f}%")
        
        # Show bonds with zero prices
        zero_price_bonds = [b for b in bonds_data if b['clean_price'] == 0.0]
        print(f"\\n=== BONDS WITH 0.00 PRICE ({len(zero_price_bonds)} found) ===")
        
        for bond in zero_price_bonds:
            print(f"\\nBond {bond['row']}: {bond['company_name']}")
            print(f"  Full name: {bond['bond_name'][:80]}...")
            print(f"  Coupon: {bond['coupon_text']} (parsed: {bond['coupon_rate']}%)")
            print(f"  Maturity: {bond['maturity_text']}")
            print(f"  Price: {bond['price_text']} (parsed: {bond['clean_price']})")
            print(f"  Tradeable: {bond['is_tradeable']}")
            if not bond['is_tradeable']:
                print(f"  Reason: {bond['disabled_reason']}")
        
        # Search for specific company bonds
        print(f"\\n=== CO-OPERATIVE GROUP LTD BONDS ===")
        coop_bonds = [b for b in bonds_data if 'co-operative' in b['company_name'].lower() or 'co-operative' in b['bond_name'].lower()]
        
        if not coop_bonds:
            print("No Co-operative Group Ltd bonds found")
        else:
            print(f"Found {len(coop_bonds)} Co-operative Group bonds:")
            
            for bond in coop_bonds:
                print(f"\\n--- Bond {bond['row']}: {bond['company_name']} ---")
                print(f"Full name: {bond['bond_name']}")
                print(f"Coupon: {bond['coupon_text']} (parsed: {bond['coupon_rate']}%)")
                print(f"Maturity: {bond['maturity_text']}")
                print(f"Price: {bond['price_text']} (parsed: {bond['clean_price']})")
                print(f"Tradeable: {'Yes' if bond['is_tradeable'] else 'No'}")
                
                if not bond['is_tradeable']:
                    print(f"Non-tradeable reason: {bond['disabled_reason']}")
                
                # Yield calculation analysis
                if bond['is_tradeable'] and bond['coupon_rate'] is not None and bond['clean_price'] is not None and bond['clean_price'] > 0:
                    print(f"\\n📊 YIELD CALCULATION ANALYSIS:")
                    
                    coupon_rate = bond['coupon_rate'] / 100  # Convert to decimal
                    clean_price = bond['clean_price']
                    maturity_text = bond['maturity_text']
                    
                    print(f"  • Coupon Rate: {bond['coupon_rate']}% annually")
                    print(f"  • Clean Price: {clean_price}")
                    print(f"  • Maturity: {maturity_text}")
                    
                    # Parse maturity date for proper calculations
                    try:
                        if 'n/a' not in maturity_text.lower():
                            # Parse the full date for accurate calculations
                            from datetime import datetime
                            import re
                            
                            # Try to parse full date (e.g., "22 December 2025")
                            date_match = re.match(r'(\d{1,2})\s+(\w+)\s+(\d{4})', maturity_text)
                            if date_match:
                                day, month_name, year = date_match.groups()
                                month_map = {
                                    'january': 1, 'february': 2, 'march': 3, 'april': 4,
                                    'may': 5, 'june': 6, 'july': 7, 'august': 8,
                                    'september': 9, 'october': 10, 'november': 11, 'december': 12
                                }
                                month = month_map.get(month_name.lower())
                                if month:
                                    maturity_date = datetime(int(year), month, int(day))
                                    settlement_date = datetime.now()
                                    days_to_maturity = (maturity_date - settlement_date).days
                                    years_to_maturity = days_to_maturity / 365.25
                                    
                                    print(f"  • Days to Maturity: {days_to_maturity}")
                                    print(f"  • Years to Maturity: {years_to_maturity:.3f}")
                                    
                                    # Calculate accrued interest (assuming annual coupon frequency for Co-op bonds)
                                    # For annual coupons, assume last payment was on anniversary of maturity date
                                    last_coupon_date = datetime(settlement_date.year - 1, month, int(day))
                                    if last_coupon_date > settlement_date:
                                        last_coupon_date = datetime(settlement_date.year - 2, month, int(day))
                                    
                                    # Determine face value for accrued interest calculation
                                    face_value_for_accrued = 1.0 if clean_price < 2.0 else 100.0
                                    
                                    days_since_coupon = (settlement_date - last_coupon_date).days
                                    days_in_coupon_period = 365  # Annual coupon
                                    # Accrued interest as percentage of face value
                                    accrued_interest_rate = (days_since_coupon / days_in_coupon_period) * bond['coupon_rate']
                                    # Convert to same units as price
                                    accrued_interest = accrued_interest_rate * (face_value_for_accrued / 100)
                                    
                                    dirty_price = clean_price + accrued_interest
                                    
                                    print(f"\\n💰 ACCRUED INTEREST CALCULATION:")
                                    print(f"  • Last Coupon Date (estimated): {last_coupon_date.strftime('%d %B %Y')}")
                                    print(f"  • Days Since Last Coupon: {days_since_coupon}")
                                    print(f"  • Accrued Interest: {accrued_interest:.3f}%")
                                    print(f"  • Dirty Price: {dirty_price:.3f} (Clean + Accrued)")
                                    
                                    # Calculate current yield on clean price
                                    current_yield = (bond['coupon_rate'] / clean_price) * 100
                                    print(f"  • Current Yield: {current_yield:.3f}% (Coupon ÷ Clean Price)")
                                    
                                    # Calculate YTM using dirty price
                                    if years_to_maturity > 0:
                                        face_value = 100  # Par value
                                        annual_coupon = bond['coupon_rate']
                                        
                                        # Determine proper face value (like the collector does)
                                        if clean_price < 2.0:
                                            face_value = 1.0
                                            print(f"  • Face Value: £1.00 (detected from low price)")
                                        else:
                                            face_value = 100.0
                                            print(f"  • Face Value: £100.00 (standard)")
                                        
                                        # Simple YTM approximation using dirty price
                                        capital_gain_loss = (face_value - dirty_price) / years_to_maturity
                                        approx_ytm = (annual_coupon + capital_gain_loss) / ((dirty_price + face_value) / 2)
                                        
                                        print(f"\\n📈 YTM CALCULATION (using dirty price):")
                                        print(f"  • Annual Coupon: {annual_coupon:.3f}%")
                                        print(f"  • Capital Gain/Loss per year: {capital_gain_loss:.3f}%")
                                        print(f"  • Average Investment: {(dirty_price + face_value) / 2:.3f}")
                                        print(f"  • Approximate YTM: {approx_ytm:.3f}%")
                                        
                                        print(f"\\n📝 INTERPRETATION:")
                                        if dirty_price > face_value:
                                            print(f"  • Trading at PREMIUM (dirty: {dirty_price:.3f} > 100)")
                                            print(f"  • YTM ({approx_ytm:.3f}%) < Coupon Rate ({bond['coupon_rate']:.3f}%)")
                                        elif dirty_price < face_value:
                                            print(f"  • Trading at DISCOUNT (dirty: {dirty_price:.3f} < 100)")
                                            print(f"  • YTM ({approx_ytm:.3f}%) > Coupon Rate ({bond['coupon_rate']:.3f}%)")
                                        else:
                                            print(f"  • Trading at PAR (dirty: {dirty_price:.3f} ≈ 100)")
                                            print(f"  • YTM ≈ Coupon Rate")
                                        
                                        # Special note for short-term bonds
                                        if years_to_maturity < 1:
                                            annualized_return = ((face_value + annual_coupon - dirty_price) / dirty_price) * (365.25 / days_to_maturity) * 100
                                            print(f"\\n⏰ SHORT-TERM BOND ANALYSIS:")
                                            print(f"  • Total Return if held to maturity: {((face_value + annual_coupon - dirty_price) / dirty_price) * 100:.3f}%")
                                            print(f"  • Annualized Return: {annualized_return:.3f}%")
                            else:
                                print(f"  • Could not parse maturity date: {maturity_text}")
                    except Exception as e:
                        print(f"  • Error in yield calculations: {str(e)}")
                        import traceback
                        traceback.print_exc()
                
                elif not bond['is_tradeable']:
                    print(f"\\n❌ Cannot calculate yield - bond is not tradeable")
                else:
                    print(f"\\n❌ Cannot calculate yield - missing data (coupon: {bond['coupon_rate']}, price: {bond['clean_price']})")
        
        return bonds_data
        
    except Exception as e:
        print(f"Analysis error: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass

if __name__ == "__main__":
    analyze_yield_calculations()