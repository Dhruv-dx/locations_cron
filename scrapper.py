import time
import re
import os
import traceback
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from collections import defaultdict

# URLs to scrape - add more URLs here as needed
URLS_TO_SCRAPE = [
    'https://chuzefitness.com/gym-locations/ca/birdcage/',
'https://chuzefitness.com/gym-locations/ca/florin-rd/',
'https://chuzefitness.com/gym-locations/ca/stockton/',
'https://chuzefitness.com/gym-locations/ca/stockdale-plaza/',
'https://chuzefitness.com/gym-locations/ca/temple-city/',
'https://chuzefitness.com/gym-locations/ca/la-verne/',
'https://chuzefitness.com/gym-locations/ca/rancho-cucamonga/',
'https://chuzefitness.com/gym-locations/ca/fontana/',
'https://chuzefitness.com/gym-locations/ca/san-bernardino/',
'https://chuzefitness.com/gym-locations/ca/cudahy/',
'https://chuzefitness.com/gym-locations/ca/rialto/',
'https://chuzefitness.com/gym-locations/ca/fullerton/',
'https://chuzefitness.com/gym-locations/ca/anaheim/',
'https://chuzefitness.com/gym-locations/ca/corona/',
'https://chuzefitness.com/gym-locations/ca/cypress/',
'https://chuzefitness.com/gym-locations/ca/garden-grove/',
'https://chuzefitness.com/gym-locations/ca/escondido/',
'https://chuzefitness.com/gym-locations/ca/encinitas/',
'https://chuzefitness.com/gym-locations/ca/santee/',
'https://chuzefitness.com/gym-locations/ca/san-diego-mission-valley/',
'https://chuzefitness.com/gym-locations/ca/la-mesa/',
'https://chuzefitness.com/gym-locations/ca/national-city/',
'https://chuzefitness.com/gym-locations/ca/chula-vista/',
'https://chuzefitness.com/gym-locations/co/loveland/',
'https://chuzefitness.com/gym-locations/co/broomfield/',
'https://chuzefitness.com/gym-locations/co/thornton/',
'https://chuzefitness.com/gym-locations/co/westminster/',
'https://chuzefitness.com/gym-locations/co/aurora/',
'https://chuzefitness.com/gym-locations/co/south-monaco/',
'https://chuzefitness.com/gym-locations/co/englewood/',
'https://chuzefitness.com/gym-locations/co/littleton/',
'https://chuzefitness.com/gym-locations/co/highlands-ranch/',
'https://chuzefitness.com/gym-locations/az/tucson-mall/',
'https://chuzefitness.com/gym-locations/az/grant-craycroft/',
'https://chuzefitness.com/gym-locations/az/22nd-kolb/',
'https://chuzefitness.com/gym-locations/az/ajo-16th/',
'https://chuzefitness.com/gym-locations/nm/coors-paseo/',
'https://chuzefitness.com/gym-locations/nm/albuquerque-winrock-town-center/',
'https://chuzefitness.com/gym-locations/nm/coors-central/',
'https://chuzefitness.com/gym-locations/tx/el-paso-transmountain/',
'https://chuzefitness.com/gym-locations/tx/el-paso-resler/',
'https://chuzefitness.com/gym-locations/tx/el-paso-mega-lee-trevino/',
'https://chuzefitness.com/gym-locations/fl/monument/',
'https://chuzefitness.com/gym-locations/fl/northside/',
'https://chuzefitness.com/gym-locations/fl/jacksonville-beach/',
'https://chuzefitness.com/gym-locations/fl/merrill-road/',
'https://chuzefitness.com/gym-locations/fl/st-johns-bluff/',
'https://chuzefitness.com/gym-locations/fl/point-meadows/',
'https://chuzefitness.com/gym-locations/fl/baymeadows/',
'https://chuzefitness.com/gym-locations/fl/san-jose/',
'https://chuzefitness.com/gym-locations/fl/westside/',
'https://chuzefitness.com/gym-locations/fl/mandarin/',
'https://chuzefitness.com/gym-locations/fl/oakleaf/',
'https://chuzefitness.com/gym-locations/fl/st-augustine/',
'https://chuzefitness.com/gym-locations/fl/gainesville/',
'https://chuzefitness.com/gym-locations/nm/juan-tabo/',
'https://chuzefitness.com/gym-locations/ga/brunswick/'
]

def get_driver():
    """Initialize Chrome driver with optimized options."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,3000")
    options.add_argument("--ignore-certificate-errors")
    options.add_argument("--allow-insecure-localhost")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)

    try:
        driver = webdriver.Chrome(options=options)
        return driver
    except Exception as e:
        raise Exception(f"Failed to initialize Chrome driver: {e}")

def smart_click(driver, element):
    """Scroll into view and click with fallback."""
    for action in [lambda: (driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element), time.sleep(0.5), element.click()), 
                   lambda: driver.execute_script("arguments[0].click();", element)]:
        try:
            action()
            time.sleep(1.5)
            return
        except Exception:
            continue

def safe_extract(driver, xpath, context=None, multiple=False, elements=False):
    """Safely extract text/elements using XPath with unified approach."""
    try:
        source = context or driver
        if multiple or elements:
            elems = source.find_elements(By.XPATH, xpath)
            if elements:
                return elems
            return [elem.text.strip() for elem in elems if elem.text.strip()]
        else:
            return source.find_element(By.XPATH, xpath).text.strip()
    except Exception:
        return [] if (multiple or elements) else None

def trigger_holiday_hours_tooltip(driver, gym_info_section):
    """Try to trigger holiday hours tooltip with multiple strategies."""
    holiday_data = None
    
    # Strategy 1: Look for holiday hours trigger elements
    trigger_selectors = [
        ".//span[contains(text(),'View Holiday Hours')]",".//a[contains(text(),'View Holiday Hours')]",".//div[contains(text(),'Holiday')]", ".//button[contains(text(),'Holiday')]", ".//span[contains(@class,'holiday')]", ".//div[contains(@class,'holiday')]"]
    
    for selector in trigger_selectors:
        try:
            triggers = gym_info_section.find_elements(By.XPATH, selector)
            for trigger in triggers:
                if trigger.is_displayed():
                    driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('mouseover', {bubbles: true}));", trigger)
                    time.sleep(1)
                    smart_click(driver, trigger)
                    time.sleep(3)
                    
                    tooltip_selectors = [
                        "//div[contains(@class,'holiday-tooltip')]","//div[contains(@class,'tooltip')]","//div[contains(@class,'hours-tooltip')]", "//div[@style and (contains(@style,'display: block') or contains(@style,'visibility: visible'))]"]
                    
                    for tooltip_sel in tooltip_selectors:
                        try:
                            tooltip_elements = driver.find_elements(By.XPATH, tooltip_sel)
                            for tooltip in tooltip_elements:
                                if tooltip.is_displayed():
                                    tooltip_text = tooltip.get_attribute('textContent') or tooltip.text
                                    if tooltip_text and len(tooltip_text.strip()) > 20:
                                        holiday_data = tooltip_text.strip()
                                        return holiday_data
                        except Exception:
                            continue
        except Exception:
            continue
    
    # Strategy 2: Look for holiday hours in page source
    if not holiday_data:
        try:
            page_source = driver.page_source
            
            # Extract holiday-related content dynamically
            holiday_matches = {}
            holiday_names = ['Labor Day', 'Halloween', 'Thanksgiving', 'Christmas Eve', 'Christmas Day', 
                           "New Year's Eve", "New Year's Day", 'Indigenous Peoples Day', 'Veterans Day']
            
            for holiday_name in holiday_names:
                pattern = rf'{re.escape(holiday_name)}[:\s]*([^<\n]+)'
                match = re.search(pattern, page_source, re.IGNORECASE)
                if match:
                    hours_text = match.group(1).strip()
                    if hours_text and len(hours_text) > 2:
                        clean_hours = re.sub(r'<[^>]+>', '', hours_text)
                        clean_hours = re.sub(r'\s+', ' ', clean_hours).strip()
                        if clean_hours and not clean_hours.isdigit():
                            holiday_matches[holiday_name] = clean_hours
            
            if holiday_matches:
                holiday_data = '\n'.join(f"{holiday}: {hours}" for holiday, hours in holiday_matches.items())
            

        except Exception:
            pass
    
    return holiday_data

def trigger_kids_club_tooltip(driver, gym_info_section):
    """Try to trigger kids club hours tooltip with proper validation."""
    kids_data = None
    
    # Check if kids club hours are available
    page_text = gym_info_section.text.lower()
    has_kids_club = any(indicator in page_text for indicator in [
        'view kids club hours', 'kids club hours', 'view kids club',
        'kids club', 'childcare hours', 'children hours'
    ])
    
    if not has_kids_club:
        return None
    
    # Strategy 1: Look for kids club trigger elements
    trigger_selectors = [
        ".//div[contains(@class,'kids-club-hours')]",".//span[contains(text(),'Kids Club')]", ".//div[contains(text(),'Kids Club')]",".//button[contains(text(),'Kids')]",".//div[contains(@class,'kids-club')]",".//span[contains(@class,'kids-club')]",".//a[contains(text(),'Kids Club')]",".//div[contains(text(),'Children')]",".//span[contains(text(),'Childcare')]", ".//div[contains(@class,'childcare')]"]
    
    for selector in trigger_selectors:
        try:
            triggers = gym_info_section.find_elements(By.XPATH, selector)
            for trigger in triggers:
                if trigger.is_displayed():
                    driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('mouseover', {bubbles: true}));", trigger)
                    time.sleep(1)
                    smart_click(driver, trigger)
                    time.sleep(2)
                    
                    exact_xpath = ".//div[@class='kids-club-hours-container']//div[@class='kids-club-tooltip']"
                    try:
                        kids_elements = driver.find_elements(By.XPATH, exact_xpath)
                        for kids_elem in kids_elements:
                            if kids_elem.is_displayed():
                                kids_text = kids_elem.get_attribute('textContent') or kids_elem.text
                                if kids_text and len(kids_text) > 10:
                                    kids_data = kids_text
                                    return kids_data
                    except Exception:
                        pass
                    
                    fallback_selectors = [
                        ".//div[@class='kids-club-tooltip']",".//div[contains(@class,'kids') and contains(@class,'tooltip')]",".//div[contains(.,'Kids Club') and contains(.,'hours')]",".//div[contains(@class,'tooltip') and contains(.,'Kids')]", ".//div[contains(@class,'tooltip') and contains(.,'children')]", ".//div[contains(@class,'popup') and contains(.,'Kids')]"]
                    
                    for kids_sel in fallback_selectors:
                        try:
                            kids_elements = driver.find_elements(By.XPATH, kids_sel)
                            for kids_elem in kids_elements:
                                if kids_elem.is_displayed():
                                    kids_text = kids_elem.get_attribute('textContent') or kids_elem.text
                                    if kids_text and len(kids_text) > 10:
                                        kids_data = kids_text
                                        return kids_data
                        except:
                            continue
        except:
            continue

def scrape_gym_info(driver):
    """Extract gym information using exact specified XPaths."""
    gym_info_xpath = "//div[@class='container']//div[@class='header-content']"
    try:
        gym_info_section = driver.find_element(By.XPATH, gym_info_xpath)
    except:
        return {
            "name": None,"address": None,"phone": None,"hours": [], "holiday_hours": None,"kids_club_hours": None}
   
    # Extract gym information
    gym_name = safe_extract(driver, ".//h1", gym_info_section)
    address = safe_extract(driver, ".//div[@class='address info-item']", gym_info_section)
    if address:
        address = ' '.join(address.split())
    phone = safe_extract(driver, ".//div[@class='phone-number info-item']", gym_info_section)
    hours_elements = safe_extract(driver, ".//div[@class='open-hours info-item']//p", gym_info_section, multiple=True)
    
    # Parse hours
    parsed_hours = {}
    for hour_text in hours_elements:
        lines = hour_text.split('\n')
        for line in lines:
            if ':' in line:
                parts = line.split(':', 1)
                if len(parts) == 2:
                    day = parts[0].strip().upper()
                    time_range = parts[1].strip()
                    parsed_hours[day] = time_range
    
    # Extract holiday hours and kids club hours
    holiday_hours = trigger_holiday_hours_tooltip(driver, gym_info_section)
    kids_club_hours = trigger_kids_club_tooltip(driver, gym_info_section)
    
    return {
        "name": gym_name, "address": address,"phone": phone,"hours": parsed_hours,"holiday_hours": holiday_hours,"kids_club_hours": kids_club_hours}

def scrape_membership_plans(driver):
    """Extract membership plans using exact specified XPaths with enhanced detection."""
    membership_xpaths = [
        "//section[@class='membership_plans']","//section[contains(@class,'membership_plans')]","//section[contains(@class,'membership')]"]
    
    membership_section = None
    for xpath in membership_xpaths:
        try:
            membership_section = driver.find_element(By.XPATH, xpath)
            break
        except:
            continue
    
    if not membership_section:
        return {
            "section_found": False,"table_found": False, "toggles": [],"plans": {},"amenities": {}}
    
    # Find the table
    try:
        table = membership_section.find_element(By.TAG_NAME, "table")
        table_found = True
    except:
        return {
            "section_found": True,"table_found": False,"toggles": [],"plans": {},"amenities": {}}

    # Use exact XPath selectors for membership toggles
    twelve_month_toggle = None
    month_to_month_toggle = None
    
    try:
        # Find 12-month commitment toggle (active span)
        twelve_month_elements = membership_section.find_elements(By.XPATH, ".//table[@class='membership-table']//span[@class='toggle-label active']")
        if twelve_month_elements:
            twelve_month_toggle = twelve_month_elements[0]
    except:
        pass
    
    try:
        # Find month-to-month commitment toggle (non-active span)
        month_to_month_elements = membership_section.find_elements(By.XPATH, ".//table[@class='membership-table']//span[@class='toggle-label']")
        if month_to_month_elements:
            # Filter out the active one to get the non-active toggle
            for element in month_to_month_elements:
                if 'active' not in (element.get_attribute('class') or ''):
                    month_to_month_toggle = element
                    break
    except:
        pass
    
    # Build commitment toggles list
    commitment_toggles = []
    if twelve_month_toggle and month_to_month_toggle:
        commitment_toggles = [("12-Month Commitment", twelve_month_toggle), ("Month-to-Month", month_to_month_toggle)]
    elif twelve_month_toggle:
        commitment_toggles = [("12-Month Commitment", twelve_month_toggle)]
    elif month_to_month_toggle:
        commitment_toggles = [("Month-to-Month", month_to_month_toggle)]
    else:
        # Fallback to original detection method if specific selectors don't work
        toggle_patterns = [
            ".//div[contains(@class,'toggle-container')]//button", 
            ".//div[contains(@class,'membership-toggle')]//button",
            ".//button[contains(text(),'12-Month') or contains(text(),'Month-to-Month')]",
            ".//ul[contains(@class,'nav')]//button", 
            ".//div[contains(@class,'tabs')]//button"
        ]
        
        found_toggles = []
        for pattern in toggle_patterns:
            try:
                elements = membership_section.find_elements(By.XPATH, pattern)
                for element in elements:
                    if element.is_displayed():
                        text = element.text.strip()
            except:
                continue
        
        # Find toggles by type as fallback
        twelve_month_fallback = next((elem for text, elem in found_toggles if ('12' in text.lower() and 'month' in text.lower()) or 'annual' in text.lower()), None)
        month_to_month_fallback = next((elem for text, elem in found_toggles if 'month' in text.lower() and '12' not in text.lower()), None)
        
        if twelve_month_fallback and month_to_month_fallback:
            commitment_toggles = [("12-Month Commitment", twelve_month_fallback), ("Month-to-Month", month_to_month_fallback)]
        elif twelve_month_fallback:
            commitment_toggles = [("12-Month Commitment", twelve_month_fallback)]
        elif month_to_month_fallback:
            commitment_toggles = [("Month-to-Month", month_to_month_fallback)]
        else:
            try:
                fallback_candidates = membership_section.find_elements(By.XPATH, ".//button | .//span[@role='button'] | .//div[@role='button']")
                fallback_elements = [(text.strip(), candidate) for candidate in fallback_candidates if candidate.is_displayed() 
                                   and (text := candidate.text.strip()) and len(text) < 50 
                                   and not any(skip in text.lower() for skip in ['join', 'sign up', 'contact'])]
                commitment_toggles = fallback_elements[:2] if fallback_elements else [("Available Plans", None)]
            except:
                commitment_toggles = [("Available Plans", None)]

    plans_data = {}
    amenities = defaultdict(dict)

    amenities_extracted = False

    for label, toggle in commitment_toggles:
        if toggle:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", toggle)
            time.sleep(1)
            
            current_class = toggle.get_attribute('class') or ''
            aria_selected = toggle.get_attribute('aria-selected') or 'false'
            is_already_active = ('active' in current_class.lower() or 
                               'selected' in current_class.lower() or 
                               aria_selected.lower() == 'true')
            
            if not is_already_active:
                try:
                    click_successful = False
                    
                    try:
                        toggle.click()
                        click_successful = True
                    except:
                        pass
                    
                    if not click_successful:
                        try:
                            driver.execute_script("arguments[0].click();", toggle)
                            click_successful = True
                        except:
                            pass
                    
                    if not click_successful:
                        try:
                            driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('click', {bubbles: true}));", toggle)
                            click_successful = True
                        except:
                            pass
                    
                    if click_successful:
                        time.sleep(3)
                    else:
                        continue
                        
                except Exception:
                    continue
                
            # Wait for content to load
            time.sleep(3)

        # Extract plan details
        try:
            names = table.find_elements(By.XPATH, ".//h5[contains(@class,'plan-name')]")
            if not names:
                names = table.find_elements(By.XPATH, ".//h5")
            
            price_elements = table.find_elements(By.XPATH, ".//h2[contains(@class,'plan-price')]")
            if not price_elements:
                price_elements = table.find_elements(By.XPATH, ".//h2[contains(text(),'$')]")
            
            promos = table.find_elements(By.XPATH, ".//p[contains(@class,'offer-expires')]")
            if not promos:
                promos = table.find_elements(By.XPATH, ".//p[contains(text(),'expires') or contains(text(),'Expires')]")
            
            join_buttons = table.find_elements(By.XPATH, ".//a[@class='btn chuze-yellow it join-btn']")
            
            plans_data[label] = []
            for i, name_elem in enumerate(names):
                price_text = ""
                join_url = ""
                additional_details = []
                
                if i < len(price_elements):
                    raw_price = price_elements[i].text.strip()
                    clean_price = raw_price.replace('\n', ' ').strip()
                    
                    price_matches = re.findall(r'\$(\d+\.?\d*)', clean_price)
                    if price_matches:
                        main_price = price_matches[0]
                        if '.' not in main_price:
                            main_price += '.99'
                        
                        price_text = f"${main_price}/mo"
                    else:
                        price_text = clean_price
                
                if i < len(join_buttons):
                    join_url = join_buttons[i].get_attribute('href') or ""
                
                # Extract plan-specific content
                
                try:
                    # Look for plan-specific content in pricing columns
                    plan_cards = membership_section.find_elements(By.XPATH, ".//div[contains(@class,'plan-card') or contains(@class,'membership-card') or contains(@class,'pricing-card')]")
                    
                    if plan_cards and i < len(plan_cards):
                        plan_card = plan_cards[i]
                        card_text = plan_card.text.strip()
                        
                        if card_text:
                            lines = card_text.split('\n')
                            for line in lines:
                                line = line.strip()
                                if line and len(line) > 1:
                                    if (any(keyword in line.lower() for keyword in ['enrollment', 'annual', 'fee', 'get', 'special', 'bonus', 'free', 'weeks']) or
                                        'expires' in line.lower()):
                                        additional_details.append(line)
                    
                    # Try to find pricing content in the plan column structure
                    try:
                        column_content = membership_section.find_elements(By.XPATH, f".//table//td[{i+2}] | .//div[contains(@class,'column')][{i+1}] | .//div[contains(@class,'plan')][{i+1}]")
                        
                        for column in column_content:
                            column_html = column.get_attribute('innerHTML') or ''
                            if 'icon-check' in column_html or 'icon-cross' in column_html:
                                continue
                                
                            column_text = column.text.strip()
                            if column_text:
                                lines = column_text.split('\n')
                                for line in lines:
                                    line = line.strip()
                                    if line and len(line) > 1 and line not in additional_details:
                                        if (any(keyword in line.lower() for keyword in ['enrollment', 'annual', 'fee', 'get', 'special', 'bonus', 'free', 'weeks']) or
                                            'expires' in line.lower()):
                                            additional_details.append(line)
                    except:
                        pass
        
                    # Fallback search if limited content found
                    if len(additional_details) < 2:
                        all_text = membership_section.text
                        lines = all_text.split('\n')
                        
                        plan_name = name_elem.text.strip().upper()
                        found_plan_section = False
                        
                        for j, line in enumerate(lines):
                            line = line.strip()
                            
                            if plan_name.lower() in line.lower():
                                found_plan_section = True
                                continue
                            
                            if found_plan_section and line:
                                if (any(keyword in line.lower() for keyword in ['get', 'enrollment', 'annual', 'expires']) and
                                    len(line) < 50 and line not in additional_details):
                                    additional_details.append(line)
                                    
                                other_plans = ['BASIC', 'PREMIUM', 'MORE', 'CHUZE MAX']
                                if any(other_plan in line.upper() for other_plan in other_plans if other_plan != plan_name):
                                    break
                    
                    # Remove duplicates
                    additional_details = list(dict.fromkeys(additional_details))
                    
                except Exception:
                    pass

                plan_data = {
                    "name": name_elem.text.strip().upper(),"price": price_text,"promo": promos[i].text.strip() if i < len(promos) else "","additional_details": additional_details, "join_url": join_url}
                
                plans_data[label].append(plan_data)
                
        except Exception:
            plans_data[label] = []

        # Extract amenities matrix only once
        if not amenities_extracted:
            try:
                amenity_rows = []
                
                try:
                    amenity_rows = table.find_elements(By.XPATH, ".//tbody//tr")
                except:
                    pass
                
                if not amenity_rows:
                    try:
                        amenity_rows = table.find_elements(By.XPATH, ".//tr")
                    except:
                        pass
                
                if not amenity_rows:
                    amenities_extracted = True
                    continue
                
                processed_amenities = set()
                
                for row_idx, row in enumerate(amenity_rows):
                    try:
                        cols = row.find_elements(By.TAG_NAME, "td")
                        if len(cols) < 2:
                            continue
                        
                        amenity_cell = cols[0]
                        amenity = amenity_cell.text.strip()
                        
                        if not amenity or amenity.lower() in ['basic', 'premium', 'more', 'membership type', 'plan']:
                            continue
                        
                        if amenity in processed_amenities:
                            continue
                            
                        processed_amenities.add(amenity)
                        
                        # Process each tier column
                        actual_tiers = []
                        if len(cols) >= 5:
                            actual_tiers = ['Basic', 'Premium', 'More', 'ChuzeMax']
                        elif len(cols) >= 4:
                            actual_tiers = ['Basic', 'Premium', 'More']
                        elif len(cols) >= 3:
                            actual_tiers = ['Basic', 'Premium']
                        elif len(cols) >= 2:
                            actual_tiers = ['Basic']
                        
                        for idx, tier in enumerate(actual_tiers):
                            try:
                                col_idx = idx + 1
                                if col_idx >= len(cols):
                                    amenities[tier][amenity] = 'unknown'
                                    continue
                                
                                cell = cols[col_idx]
                                html = cell.get_attribute('innerHTML').lower()
                                cell_text = cell.text.strip()
                                
                                has_check = any(pattern in html for pattern in [
                                    'icon-check', 'fa-check', 'checkmark', '✓', 'check-yes', 
                                    'icon-tick', 'success', 'included'
                                ])
                                
                                has_cross = any(pattern in html for pattern in [
                                    'icon-cross', 'fa-times', 'fa-x', '✗', 'cross', 'not-included',
                                    'icon-close', 'exclude'
                                ])
                                
                                text_yes = any(pattern in cell_text.lower() for pattern in ['yes', 'included', 'available'])
                                text_no = any(pattern in cell_text.lower() for pattern in ['no', 'not included', 'unavailable'])
                                text_addon = any(pattern in cell_text.lower() for pattern in ['+', 'add-on', 'addon', 'additional'])
                                
                                # Special handling for ChuzeMax
                                if tier == 'ChuzeMax':
                                    if 'smoothie' in amenity.lower() or 'blend' in amenity.lower() or 'chuze blend' in amenity.lower():
                                        amenities[tier][amenity] = 'add-on'
                                    elif has_check or text_yes or (not has_cross and not text_no and not text_addon):
                                        amenities[tier][amenity] = 'yes'
                                    elif text_addon or '+' in cell_text:
                                        amenities[tier][amenity] = 'add-on'
                                    else:
                                        amenities[tier][amenity] = 'yes'
                                else:
                                    if has_check or text_yes:
                                        amenities[tier][amenity] = 'yes'
                                    elif has_cross or text_no:
                                        amenities[tier][amenity] = 'no'
                                    elif text_addon or '+' in cell_text:
                                        amenities[tier][amenity] = 'add-on'
                                    else:
                                        if cell_text and len(cell_text) < 50:
                                            cleaned_text = cell_text.replace('+', 'add-on')
                                            amenities[tier][amenity] = cleaned_text
                                        else:
                                            amenities[tier][amenity] = 'unknown'
                                        
                            except Exception:
                                amenities[tier][amenity] = 'unknown'
                    
                    except Exception:
                        continue
                
                amenities_extracted = True
                
            except Exception:
                amenities_extracted = True

    return {
        "section_found": True,
        "table_found": table_found,
        "toggles": [label for label, _ in commitment_toggles],
        "plans": plans_data,
        "amenities": dict(amenities)
    }

def scrape_animated_numbers(driver):
    """Extract animated numbers section using flexible XPath."""
    section_xpaths = [
        "//section[@class='animated-numbers aos-init aos-animate']",
        "//section[contains(@class,'animated-numbers')]",
        "//section[@class='animated-numbers']"
    ]
    
    section = None
    
    for xpath in section_xpaths:
        try:
            section = driver.find_element(By.XPATH, xpath)
            break
        except:
            continue
    
    if not section:
        try:
            numbers_divs = driver.find_elements(By.XPATH, "//div[@class='numbers']")
            if numbers_divs:
                numbers_div = numbers_divs[0]
                section = numbers_div.find_element(By.XPATH, "./ancestor::section[1]")
            else:
                return {"exists": False}
        except Exception:
            return {"exists": False}
    
    # Scroll to trigger animations
    driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", section)
    time.sleep(3)
    
    try:
        # Extract content
        heading = safe_extract(driver, ".//div[@class='content']//h3", section) or safe_extract(driver, ".//h3", section)
        side_heading = safe_extract(driver, ".//div[@class='content']//h2", section) or safe_extract(driver, ".//h2", section)
        content = safe_extract(driver, ".//div[@class='content']//p", section, multiple=True) or safe_extract(driver, ".//p", section, multiple=True)
        
        # Extract stats
        stats = []
        stats_descriptions = []
        
        try:
            single_numbers = section.find_elements(By.XPATH, ".//div[contains(@class,'single-number')]")
            
            for i, single_num in enumerate(single_numbers):
                try:
                    whole_number_div = single_num.find_element(By.XPATH, ".//div[@class='whole-number']")
                    
                    number = ""
                    try:
                        number_elem = whole_number_div.find_element(By.XPATH, ".//span[contains(@class,'number')]")
                        number = number_elem.text.strip()
                        
                        if not number:
                            data_number = number_elem.get_attribute('data-number')
                            if data_number:
                                number = data_number
                    except:
                        continue
                    
                    postfix = ""
                    try:
                        postfix_elem = whole_number_div.find_element(By.XPATH, ".//span[@class='postfix']")
                        postfix = postfix_elem.text.strip()
                    except:
                        pass
                    
                    plus = ""
                    try:
                        plus_elem = whole_number_div.find_element(By.XPATH, ".//span[@class='plus']")
                        plus = plus_elem.text.strip()
                    except:
                        pass
                    
                    if number:
                        complete_stat = f"{number}{postfix}{plus}"
                        stats.append(complete_stat)
                    
                    try:
                        desc_elem = single_num.find_element(By.XPATH, ".//div[@class='number-description']//p")
                        if desc_elem:
                            description = desc_elem.text.strip()
                            stats_descriptions.append(description)
                        else:
                            stats_descriptions.append("")
                    except:
                        stats_descriptions.append("")
                        
                except Exception:
                    continue
                    
        except Exception:
            pass
        
        # Fallback methods if needed
        if not stats:
            try:
                whole_numbers = section.find_elements(By.XPATH, ".//div[@class='whole-number']")
                
                for i, whole_num in enumerate(whole_numbers):
                    stat_text = whole_num.text.strip()
                    if stat_text:
                        stats.append(stat_text)
                
                desc_elements = section.find_elements(By.XPATH, ".//div[@class='number-description']//p")
                for desc_elem in desc_elements:
                    desc_text = desc_elem.text.strip()
                    if desc_text:
                        stats_descriptions.append(desc_text)
                            
            except Exception:
                pass
        
        # Ensure matching arrays
        while len(stats_descriptions) < len(stats):
            stats_descriptions.append("")
        
        return {
            "exists": True,"heading": heading,"side_heading": side_heading, "content": content, "stats": stats,"stats_descriptions": stats_descriptions}
    
    except Exception:
        return {"exists": False}

def scrape_section(driver, config):
    """Generic section scraper based on configuration."""
    try:
        driver.find_element(By.XPATH, config['section_xpath'])
        result = {"exists": True}
        
        for key, xpath_config in config['extracts'].items():
            if isinstance(xpath_config, dict):
                result[key] = safe_extract(driver, xpath_config['xpath'], multiple=xpath_config.get('multiple', False))
            else:
                result[key] = safe_extract(driver, xpath_config)
        
        return result
    except Exception:
        return {"exists": False}

def scrape_virtual_tour(driver):
    return scrape_section(driver, {
        'section_xpath': "//section[@class='virtual-tour-gallery']",
        'extracts': {
            'heading': "//section[@class='virtual-tour-gallery']//div[@class='content']//h2",
            'content': {'xpath': "//section[@class='virtual-tour-gallery']//div[@class='content']//p", 'multiple': True},
            'tour_button': "//section[@class='virtual-tour-gallery']//div[@class='content']//div[@class='btn toggle-tour active']",
            'gallery_button': "//section[@class='virtual-tour-gallery']//div[@class='content']//div[@class='btn toggle-gallery']"
        }
    })

def scrape_kids_club(driver):
    return scrape_section(driver, {
        'section_xpath': "//div[@class='slide slick-slide slick-current slick-active']",
        'extracts': {
            'heading': "//div[@class='slide slick-slide slick-current slick-active']//div[@class='content']//h2",
            'tagline': "//div[@class='slide slick-slide slick-current slick-active']//div[@class='content']//h3",
            'content': {'xpath': "//div[@class='slide slick-slide slick-current slick-active']//div[@class='content']//p", 'multiple': True}
        }
    })

def scrape_more_about(driver):
    return scrape_section(driver, {
        'section_xpath': "//section[@class='content']//div[@class='container']",
        'extracts': {
            'headings1': {'xpath': "//section[@class='content']//div[@class='container']//h2", 'multiple': True},
            'headings2': {'xpath': "//section[@class='content']//div[@class='container']//span[@class='chuze-blue']", 'multiple': True},
            'content': {'xpath': "//section[@class='content']//div[@class='container']//p", 'multiple': True}
        }
    })

def scrape_below_content(driver):
    return scrape_section(driver, {
        'section_xpath': "//section[@class='content']",
        'extracts': {
            'headings': {'xpath': "//section[@class='content']//div[@class='container']//h1", 'multiple': True},
            'taglines': {'xpath': "//div[contains(@style, 'padding: 20px')]", 'multiple': True},
            'content': {'xpath': "//section[@class='content']//div[@class='container']//p", 'multiple': True}
        }
    })

def scrape_desk_only_content(driver):
    """Extract desk-only content section using exact XPath."""
    for xpath in ["//section[@class='content ']//div[@class='container']//div[@class='desk-only']",
                  "//section[@class='content']//div[@class='container']//div[@class='desk-only']",
                  "//div[@class='desk-only']", "//section[contains(@class,'content')]//div[@class='desk-only']"]:
        try:
            desk_section = driver.find_element(By.XPATH, xpath)
            section_text = desk_section.text.strip()
            return {
                "exists": True,
                "content": [section_text] if section_text else [],
                "headings": [h.text.strip() for h in safe_extract(driver, ".//h1 | .//h2 | .//h3 | .//h4 | .//h5 | .//h6", desk_section, elements=True) if h.text.strip()],
                "paragraphs": [p.text.strip() for p in safe_extract(driver, ".//p", desk_section, elements=True) if p.text.strip()] or 
                             [d.text.strip() for d in safe_extract(driver, ".//div", desk_section, elements=True) if d.text.strip() and len(d.text.strip()) > 10]
            }
        except Exception:
            continue
    return {"exists": False}

def scrape_try_7_day_pass(driver):
    """Extract 'try a 7 day pass' link if available using enhanced detection."""
    try:
        # Primary XPath as specified by user
        primary_xpath = "//section[@class='content']//div[@class='container']//p//a"
        
        # Additional fallback XPaths for comprehensive detection
        link_xpaths = [
            primary_xpath,
            "//section[@class='content']//a",
            "//div[@class='container']//p//a",
            "//p//a",
            "//a[contains(text(), '7') and (contains(text(), 'day') or contains(text(), 'Day'))]",
            "//a[contains(text(), 'free') and (contains(text(), 'pass') or contains(text(), 'trial'))]",
            "//a[contains(text(), 'try') and (contains(text(), 'pass') or contains(text(), 'trial'))]"
        ]
        
        # Enhanced detection patterns
        seven_day_patterns = ['7 day', 'seven day', '7-day', 'seven-day', '7day']
        
        for xpath in link_xpaths:
            try:
                link_elements = driver.find_elements(By.XPATH, xpath)
                
                for link_elem in link_elements:
                    try:
                        link_text = link_elem.text.strip()
                        link_url = link_elem.get_attribute('href') or ""
                        
                        if link_text and link_url:
                            link_text_lower = link_text.lower()
                            url_lower = link_url.lower()
                            
                            # Check for 7-day specific patterns
                            has_seven_day = any(pattern in link_text_lower for pattern in seven_day_patterns)
                            has_trial = any(pattern in link_text_lower for pattern in ['trial', 'pass', 'free'])
                            url_has_trial = any(pattern.replace(' ', '-') in url_lower for pattern in ['7-day', 'trial', 'pass', 'free'])
                            
                            if has_seven_day or (has_trial and ('7' in link_text or 'day' in link_text_lower)) or url_has_trial:
                                return {
                                    "exists": True,
                                    "url": link_url,
                                    "text": link_text
                                }
                    except Exception:
                        continue
                        
            except Exception:
                continue
        
        return {"exists": False}
    except Exception:
        return {"exists": False}

def scrape_faqs(driver):
    """Extract FAQ section using exact XPath with proper question-answer pairing."""
    try:
        faq_section = driver.find_element(By.XPATH, "//section[@class='faqs']")
        faq_heading = safe_extract(driver, "//div[@class='title']//h1")
        faq_openers = safe_extract(driver, "//section[@class='faqs']//div[@class='faq-opener']", elements=True)
        
        questions, answers = [], []
        for opener in faq_openers:
            try:
                question_text = opener.text.strip()
                if question_text:
                    questions.append(question_text)
                    smart_click(driver, opener)
                    try:
                        parent = opener.find_element(By.XPATH, "./parent::*")
                        answer_paragraphs = parent.find_elements(By.XPATH, ".//p[not(ancestor::div[@class='faq-opener'])]")
                        answer_text = " ".join([p.text.strip() for p in answer_paragraphs if p.text.strip() and p.text.strip() != question_text])
                        answers.append(answer_text or "Answer not available")
                    except:
                        answers.append("Answer not available")
            except Exception:
                continue
        
        if not questions:
            questions = safe_extract(driver, "//section[@class='faqs']//p", multiple=True)
            answers = ["Answer not available"] * len(questions)
        
        return {"exists": True, "heading": faq_heading, "questions": questions, "answers": answers}
    except Exception:
        return {"exists": False}

def clean_text(text):
    """Clean and format text content."""
    if not text:
        return ""
    
    # Remove excessive whitespace and normalize
    text = ' '.join(text.split())
    
    # Remove unwanted patterns in one pass
    unwanted_pattern = r'(?i)(SELECT PLAN|JOIN NOW|VIRTUAL TOUR\s*IMAGE GALLERY|\$\d+\.\d+\s*/mo\s*\$\d+\.\d+\s*/mo|Expires on \d+/\d+/\d+|as low as \$\d+\.\d+|starting at \$\d+\.\d+|from \$\d+\.\d+|^in\s+[A-Za-z\s]+,\s*[A-Z]{2}$)'
    text = re.sub(unwanted_pattern, '', text)
    
    # Replace common substitutions and normalize
    text = text.replace(' + ', ' add-on ').replace('+', 'add-on')
    
    return ' '.join(text.split())

def extract_location_name(url):
    """Extract location name from URL for filename."""
    try:
        parts = url.strip('/').split('/')
        idx = parts.index('gym-locations')
        return f"chuze_fitness_{parts[idx + 2]}" if idx + 2 < len(parts) else "chuze_fitness_location"
    except:
        return "chuze_fitness_location"

def parse_holiday_hours(holiday_text):
    """Parse holiday hours text into structured format."""
    if not holiday_text:
        return {}
    
    holidays, current_holiday = {}, None
    holiday_names = ['Labor Day', 'Halloween', 'Thanksgiving', 'Christmas Eve', 'Christmas Day', 
                     "New Year's Eve", "New Year's Day", 'Indigenous Peoples Day', 'Veterans Day']
    
    for line in holiday_text.split('\n'):
        line = line.strip()
        if not line:
            continue
        
        for holiday in holiday_names:
            if holiday in line:
                if ':' in line:
                    parts = line.split(':', 1)
                    if len(parts) == 2:
                        hours = re.sub(r'\s*-?\s*Regular Hours\s*-?\s*', '', parts[1].strip())
                        holidays[holiday] = hours or 'Regular Hours'
                else:
                    current_holiday = holiday
                break
        else:
            if current_holiday and line:
                hours = re.sub(r'\s*-?\s*Regular Hours\s*-?\s*', '', line)
                holidays[current_holiday] = hours or 'Regular Hours'
                current_holiday = None
    
    return holidays

def parse_kids_club_hours_text(text):
    """Parse kids club hours text and return formatted lines."""
    text = text.strip()
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    
    # Try structured parsing first
    parts = re.split(r'\b(' + '|'.join(days) + r')\b', text)
    parts = [p.strip() for p in parts if p.strip()]
    
    current_day, formatted_hours = None, []
    for part in parts:
        if part in days:
            current_day = part
        elif current_day and part:
            formatted_line = parse_kids_club_hours_line(current_day, part)
            if formatted_line:
                formatted_hours.append(formatted_line)
            current_day = None
    
    # Fallback to line-by-line approach
    if not formatted_hours:
        for line in text.split('\n'):
            line = line.strip()
            if line and any(day in line for day in days):
                formatted_line = parse_kids_club_hours_line(line)
                if formatted_line:
                    formatted_hours.append(formatted_line)
    
    return formatted_hours

def parse_kids_club_hours_line(day_or_line, hours_text=None):
    """Parse and format kids club hours for a specific day or full line."""
    if hours_text is None:
        # Called with full line - fallback mode
        line = day_or_line.strip()
        day_match = re.match(r'^(\w+)\s+', line)
        if day_match:
            day = day_match.group(1)
            hours_text = line[len(day):].strip()
        else:
            return line
    else:
        # Called with separate day and hours
        day = day_or_line
        hours_text = hours_text.strip()
    
    # Handle cases with both morning and evening
    if 'Morning:' in hours_text and 'Evening:' in hours_text:
        parts = hours_text.split('Evening:')
        if len(parts) == 2:
            morning_part = parts[0].replace('Morning:', '').strip()
            evening_part = parts[1].strip()
            return f"{day}: {morning_part} & {evening_part}"
    
    # Handle cases with only morning
    elif 'Morning:' in hours_text:
        morning_part = hours_text.replace('Morning:', '').strip()
        return f"{day}: {morning_part}"
    
    # Handle simple cases like "Closed"
    elif 'Closed' in hours_text:
        return f"{day}: Closed"
    
    # Default case - return the formatted text
    elif hours_text:
        return f"{day}: {hours_text}"
    
    return None

def format_amenity_line(amenity):
    """Format amenity name and description on a single line."""
    if '\n' in amenity:
        lines = amenity.split('\n', 1)
        return f"{lines[0].strip()} - {lines[1].strip()}" if len(lines) == 2 else amenity
    return amenity

def write_markdown(data, url, output_dir):
    """Write the scraped data into a markdown file matching the exact format."""
    
    # Generate filename with location_ prefix and _cleaned suffix
    location_name = extract_location_name(url)
    # Remove the chuze_fitness_ prefix since we'll add location_ prefix
    if location_name.startswith('chuze_fitness_'):
        location_name = location_name[14:]  # Remove 'chuze_fitness_' prefix
    filename = os.path.join(output_dir, f"location_chuze_fitness_{location_name}_cleaned.md")
    
    with open(filename, 'w', encoding='utf-8') as f:
        # Title
        gym_name = data['gym_info']['name'] or "Chuze Fitness Location"
        f.write(f"# {gym_name}\n\n")
        
        # Basic Information
        f.write("##  Basic Information\n")
        f.write(f"- **Name**: {gym_name}\n")
        
        if data['gym_info']['address']:
            f.write(f"- **Address**: {data['gym_info']['address']}\n")
        
        if data['gym_info']['phone']:
            f.write(f"- **Phone**: {data['gym_info']['phone']}\n")
        
        f.write(f"- **Website**: [{gym_name}]({url})\n")
        f.write("- **Join Now**: [Join Now](https://chuzefitness.com/membership/join-now/)\n\n")
        
        # Operating Hours
        f.write("##  Operating Hours\n")
        if data['gym_info']['hours']:
            for day, hours in data['gym_info']['hours'].items():
                f.write(f"- **{day}**: {hours}\n")
        f.write("\n")
        
        # Holiday Hours
        if data['gym_info']['holiday_hours']:
            holiday_dict = parse_holiday_hours(data['gym_info']['holiday_hours'])
            if holiday_dict:  # Only write if we have actual holiday data
                f.write("###  Holiday Hours\n")
            for holiday, hours in holiday_dict.items():
                f.write(f"- **{holiday}**: {hours}\n")
            f.write("\n")
        
        # Kids Club Hours
        if data['gym_info']['kids_club_hours']:
            kids_hours_text = data['gym_info']['kids_club_hours']
            if isinstance(kids_hours_text, str):
                cleaned_hours = clean_text(kids_hours_text)
                if cleaned_hours:
                    f.write("###  Kids Club Hours\n")
                    if ':' in cleaned_hours and any(day in cleaned_hours.upper() for day in ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']):
                        parsed_hours = parse_kids_club_hours_text(cleaned_hours)
                        for formatted_line in parsed_hours:
                            f.write(f"- **{formatted_line}**\n")
                    else:
                        f.write(f"- **Hours**: {cleaned_hours}\n")
            f.write("\n")
        
        # Membership Plans
        f.write("##  Membership Plans\n\n")
        
        if data['membership']['plans']:
            for plan_type, plans in data['membership']['plans'].items():
                f.write(f"## {plan_type}\n\n")
                
                for plan in plans:
                    # Format membership tier name
                    tier_name = plan['name'].replace(' MEMBERSHIP', '').title()
                    
                    # Determine commitment plan suffix based on plan_type
                    if '12' in plan_type.lower() or 'commitment' in plan_type.lower():
                        commitment_suffix = " (12 month commitment plan)"
                    elif 'month' in plan_type.lower():
                        commitment_suffix = " (Month-to-Month commitment plan)"
                    else:
                        commitment_suffix = ""
                    
                    f.write(f"### {tier_name} Membership{commitment_suffix}\n\n")
                    
                    # Parse additional details to separate different types of info
                    enrollment_fee = ""
                    annual_fee = ""
                    promotional_text = ""
                    expiration_date = ""
                    
                    # Extract expiration from promo first
                    if plan['promo'] and 'expires' in plan['promo'].lower():
                        exp_match = re.search(r'expires on (\d+/\d+/\d+)', plan['promo'], re.IGNORECASE)
                        if exp_match:
                            expiration_date = exp_match.group(1)
                    
                    # Parse additional details
                    if 'additional_details' in plan and plan['additional_details']:
                        for detail in plan['additional_details']:
                            detail = detail.strip()
                            if not detail:
                                continue
                                
                            detail_lower = detail.lower()
                            
                            # Check for promotional text first (like "Get $4 Enrollment!")
                            if any(keyword in detail_lower for keyword in ['get', 'special', 'bonus', 'free', 'weeks']):
                                promotional_text = detail
                            
                            # Check for expiration in additional details if not found in promo
                            elif 'expires' in detail_lower and not expiration_date:
                                exp_match = re.search(r'expires on (\d+/\d+/\d+)', detail, re.IGNORECASE)
                                if exp_match:
                                    expiration_date = exp_match.group(1)
                            
                            # Check for enrollment fee (but not promotional text about enrollment)
                            elif 'enrollment' in detail_lower and not any(promo_word in detail_lower for promo_word in ['get', 'special', 'bonus']):
                                if '$' in detail:
                                    # Extract the fee amount
                                    fee_match = re.search(r'\$(\d+\.?\d*)', detail)
                                    if fee_match:
                                        enrollment_fee = f"${fee_match.group(1)} Enrollment"
                                    else:
                                        enrollment_fee = detail
                                else:
                                    enrollment_fee = detail
                            
                            # Check for annual fee
                            elif 'annual' in detail_lower and 'fee' in detail_lower:
                                if '$' in detail:
                                    # Extract the fee amount
                                    fee_match = re.search(r'\$(\d+\.?\d*)', detail)
                                    if fee_match:
                                        annual_fee = f"${fee_match.group(1)} Annual Fee"
                                    else:
                                        annual_fee = detail
                                else:
                                    annual_fee = detail
                    
                    # Format price line according to specified structure
                    if plan['price']:
                        price_line = f"* Price: {plan['price']}"
                        if expiration_date:
                            price_line += f" (expires on {expiration_date})"
                        f.write(f"{price_line}\n")
                    
                    # Add enrollment fee if found
                    if enrollment_fee:
                        f.write(f"* {enrollment_fee}\n")
                    
                    # Add annual fee if found
                    if annual_fee:
                        f.write(f"* {annual_fee}\n")
                    
                    # Add promotional text if found
                    if promotional_text:
                        f.write(f"* {promotional_text}\n")
                    
                    # Add join button link
                    if plan.get('join_url'):
                        f.write(f"* [Join Now]({plan['join_url']})\n")
                    
                    f.write("\n")
                    
                    # Add amenities for this tier - map plan names to tier keys
                    tier_key = None
                    tier_name_lower = tier_name.lower()
                    
                    # Map different plan names to amenity tiers
                    if any(keyword in tier_name_lower for keyword in ['basic']) and 'max' not in tier_name_lower:
                        tier_key = 'Basic'
                    elif any(keyword in tier_name_lower for keyword in ['premium']):
                        tier_key = 'Premium'  
                    elif any(keyword in tier_name_lower for keyword in ['max', 'chuze max']):
                        tier_key = 'ChuzeMax'
                    elif any(keyword in tier_name_lower for keyword in ['more']):
                        tier_key = 'More'
                    
                    if data['membership']['amenities'] and tier_key and tier_key in data['membership']['amenities']:
                        f.write(f"#### {tier_name} Membership Amenities{commitment_suffix}:\n\n")
                        
                        for amenity, status in data['membership']['amenities'][tier_key].items():
                            # Format amenity name and description on a single line
                            formatted_amenity = format_amenity_line(amenity)
                            # Capitalize Yes/No for better formatting
                            if status.lower() == 'yes':
                                status = 'Yes'
                            elif status.lower() == 'no':
                                status = 'No'
                            f.write(f"* {formatted_amenity}: {status}\n")
                        f.write("\n")
        
        # Add disclaimer and 7-day pass link
        f.write("**Note**: *Clubs that have an IR studio do not offer yoga classes in our Group Fitness Studio. Amenities and membership plans may vary by club.*\n\n")
        
        # Enhanced 7-day pass link display
        if data['try_7_day_pass']['exists']:
            f.write(f"[{data['try_7_day_pass']['text']}]({data['try_7_day_pass']['url']})\n\n")
        
        
        # Desk-only content section (if exists)
        if data['desk_only_content']['exists']:
            f.write("##  Additional Information\n\n")
            
            for heading in data['desk_only_content']['headings'] or []:
                if heading:
                    f.write(f"### {clean_text(heading)}\n")
            
            for content in data['desk_only_content']['content'] or []:
                if content:
                    f.write(f"{clean_text(content)}\n\n")
            
            for paragraph in data['desk_only_content']['paragraphs'] or []:
                if paragraph:
                    f.write(f"{clean_text(paragraph)}\n\n")
        
        # More About Section
        if data['more_about']['exists']:
            f.write(f"##  More About {gym_name}\n\n")
            
            # Combine all headings and content
            all_headings = (data['more_about']['headings1'] or []) + (data['more_about']['headings2'] or [])
            all_content = data['more_about']['content'] or []
            
            # Interleave headings and content
            for i, heading in enumerate(all_headings):
                if heading:
                    f.write(f"### {clean_text(heading)}\n")
                    # Try to find corresponding content
                    if i < len(all_content) and all_content[i]:
                        f.write(f"{clean_text(all_content[i])}\n\n")
                    else:
                        f.write("\n")
            
            # Add remaining content without headings
            remaining_content = all_content[len(all_headings):]
            for content in remaining_content:
                if content:
                    f.write(f"{clean_text(content)}\n\n")
        
        # Additional content sections (if exists)
        if data['below_content']['exists']:
            # Track unique content to avoid duplicates
            unique_below_content = []
            below_headings = data['below_content']['headings'] or []
            new_content_found = False
            
            for content in data['below_content']['content'] or []:
                if content:
                    cleaned = clean_text(content)
                    # Check if this content is significantly different from what we've already written
                    if len(cleaned) > 30:
                        is_duplicate = False
                        for existing in (data['more_about']['content'] or []):
                            if existing and abs(len(cleaned) - len(clean_text(existing))) < 20:
                                # Likely duplicate content
                                is_duplicate = True
                                break
                        if not is_duplicate:
                            unique_below_content.append(cleaned)
                            new_content_found = True
            
            if new_content_found and unique_below_content:
                f.write("##  Additional Information\n\n")
                
                for i, heading in enumerate(below_headings):
                    if heading and i < len(unique_below_content):
                        f.write(f"### {clean_text(heading)}\n")
                        f.write(f"{unique_below_content[i]}\n\n")
                
                # Add remaining content without specific headings
                remaining_content = unique_below_content[len(below_headings):]
                for content in remaining_content:
                    f.write(f"{content}\n\n")
        
        # Statistics (if animated numbers exist)
        if data['animated_numbers']['exists']:
            f.write("##  Statistics\n\n")
            
            if data['animated_numbers']['side_heading']:
                f.write(f"### {data['animated_numbers']['side_heading']}\n")
            
            if data['animated_numbers']['heading']:
                f.write(f"**{data['animated_numbers']['heading']}**\n\n")
            
            for content in data['animated_numbers']['content'] or []:
                f.write(f"{content}\n\n")
            
            if data['animated_numbers']['stats']:
                f.write("#### Key Statistics\n")
                stats = data['animated_numbers']['stats']
                descriptions = data['animated_numbers']['stats_descriptions'] or []
                
                for i, stat in enumerate(stats):
                    desc = descriptions[i] if i < len(descriptions) else ""
                    f.write(f"- **{stat}** {desc}\n")
                f.write("\n")
            
        
        # Virtual Tour (if exists)
        if data['virtual_tour']['exists']:
            f.write("##  Virtual Tour & Gallery\n\n")
            
            if data['virtual_tour']['heading']:
                f.write(f"### {data['virtual_tour']['heading']}\n")
            
            for content in data['virtual_tour']['content'] or []:
                f.write(f"{content}\n\n")
            
            f.write("#### Available Options\n")
            if data['virtual_tour']['tour_button']:
                f.write(f"- **Virtual Tour**: {data['virtual_tour']['tour_button']}\n")
            if data['virtual_tour']['gallery_button']:
                f.write(f"- **Image Gallery**: {data['virtual_tour']['gallery_button']}\n")
            f.write("\n---\n\n")
        
        # Kids Club (if exists)
        if data['kids_club']['exists']:
            f.write("##  Kids Club\n\n")
            
            if data['kids_club']['heading']:
                f.write(f"### {data['kids_club']['heading']}\n")
            
            if data['kids_club']['tagline']:
                f.write(f"**{data['kids_club']['tagline']}**\n\n")
            
            for content in data['kids_club']['content'] or []:
                f.write(f"{content}\n\n")
        
        # FAQs (if exists)
        if data['faqs']['exists']:
            f.write("##  Frequently Asked Questions\n\n")
            
            if data['faqs']['heading']:
                f.write(f"### {data['faqs']['heading']}\n\n")
            
            questions = data['faqs']['questions'] or []
            answers = data['faqs']['answers'] or []
            
            # Track processed questions to avoid duplicates
            processed_questions = set()
            
            for i, question in enumerate(questions):
                if question:
                    clean_question = clean_text(question)
                    # Skip if we've already processed this question or a very similar one
                    if clean_question and clean_question not in processed_questions:
                        # Check for very similar questions (simple similarity check)
                        is_duplicate = False
                        for existing_q in processed_questions:
                            if abs(len(clean_question) - len(existing_q)) < 10:
                                # Basic similarity check
                                common_words = set(clean_question.lower().split()) & set(existing_q.lower().split())
                                if len(common_words) > len(clean_question.split()) * 0.7:  # 70% word overlap
                                    is_duplicate = True
                                    break
                        
                        if not is_duplicate:
                            # Format question as heading (### style)
                            f.write(f"### {clean_question}\n\n")
                            # Format answer as regular paragraph
                            answer = answers[i] if i < len(answers) else "Answer not available"
                            clean_answer = clean_text(answer) if answer else "Answer not available"
                            f.write(f"{clean_answer}\n\n")
                            processed_questions.add(clean_question)
        
        # Add static Join Now link at the end of every file
        f.write("## Join Now\n\n")
        f.write("[Join Now](https://chuzefitness.com/membership/join-now/)!\n\n")
        f.write("---\n")

def main():
    """Main function to orchestrate the scraping process for multiple URLs."""
    driver = None
    
    try:
        # Create output directory with current date
        current_date = datetime.now().strftime("%d-%m-%y")
        output_dir = f"chuze_fitness_location_{current_date}"
        
        # Create directory if it doesn't exist
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            print(f"Created output directory: {output_dir}")
        
        # Initialize driver once for all URLs
        driver = get_driver()
        
        for i, url in enumerate(URLS_TO_SCRAPE, 1):
            print(f"\n{'='*60}")
            print(f"SCRAPING LOCATION {i}/{len(URLS_TO_SCRAPE)}")
            
            try:
                driver.get(url)
                
                # Wait for page to load
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                time.sleep(5)
                
                # Extract all sections using exact XPaths
                data = {
                    'gym_info': scrape_gym_info(driver),
                    'membership': scrape_membership_plans(driver),
                    'animated_numbers': scrape_animated_numbers(driver),
                    'virtual_tour': scrape_virtual_tour(driver),
                    'kids_club': scrape_kids_club(driver),
                    'more_about': scrape_more_about(driver),
                    'desk_only_content': scrape_desk_only_content(driver),
                    'try_7_day_pass': scrape_try_7_day_pass(driver),
                    'below_content': scrape_below_content(driver),
                    'faqs': scrape_faqs(driver),
                }
                
                # Write to markdown
                write_markdown(data, url, output_dir)
                
                print(f"[SUCCESS] Scraping completed for location {i}")
            except Exception as e:
                print(f"[ERROR] Error scraping {url}: {e}")
                continue
        
        print(f"Successfully processed {len(URLS_TO_SCRAPE)} locations")
    except Exception as e:
        print(f"Error during scraping: {e}")
        traceback.print_exc()
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    main()