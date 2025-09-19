import time
import re
import os
from datetime import datetime
from typing import List, Dict, Optional, Any
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class Fit19_scrapper:
    """Utility functions and constants."""
    
    # Holiday keywords for extraction
    HOLIDAY_KEYWORDS = [
        'Easter', 'Memorial Day', 'Independence Day', 'Labor Day', 'Halloween', 
        'Thanksgiving', 'Black Friday', 'Christmas', 'Christmas Eve', 
        'Christmas Day', 'New Year', 'New Year\'s Day', 'New Year\'s Eve'
    ]
    
    # URLs to scrape
    URLS_TO_SCRAPE = [
        "https://www.fit19.com/locations/american-canyon",
        "https://www.fit19.com/locations/claremont",
        "https://www.fit19.com/locations/newark",
        "https://www.fit19.com/locations/camarillo",
        "https://www.fit19.com/locations/chatsworth",
        "https://www.fit19.com/locations/covina",
        "https://www.fit19.com/locations/daly-city",
        "https://www.fit19.com/locations/danville",
        "https://www.fit19.com/locations/dublin",
        "https://www.fit19.com/locations/eagle-rock",
        "https://www.fit19.com/locations/hayward",
        "https://www.fit19.com/locations/livermore",
        "https://www.fit19.com/locations/mira-loma",
        "https://www.fit19.com/locations/moorpark",
        "https://www.fit19.com/locations/moreno-valley",
        "https://www.fit19.com/locations/morgan-hill",
        "https://www.fit19.com/locations/newbury-park",
        "https://www.fit19.com/locations/oakland",
        "https://www.fit19.com/locations/oxnard",
        "https://www.fit19.com/locations/perris",
        "https://www.fit19.com/locations/rancho-cucamonga",
        "https://www.fit19.com/locations/redlands",
        "https://www.fit19.com/locations/rialto",
        "https://www.fit19.com/locations/river-vale",
        "https://www.fit19.com/locations/san-bruno",
        "https://www.fit19.com/locations/santa-barbara",
        "https://www.fit19.com/locations/sylmar",
        "https://www.fit19.com/locations/thousand-oaks",
        "https://www.fit19.com/locations/west-covina",
        "https://www.fit19.com/locations/yucaipa"
    ]
    
    @staticmethod
    def safe_extract(driver, xpath: str, attribute: Optional[str] = None, 
                    multiple: bool = False, context=None) -> Any:
        """Universal extraction function for text, attributes, and multiple elements."""
        try:
            element_source = context if context else driver
            if multiple:
                elements = element_source.find_elements(By.XPATH, xpath)
                if attribute:
                    return [elem.get_attribute(attribute) for elem in elements if elem.get_attribute(attribute)]
                else:
                    return [elem.text.strip() for elem in elements if elem.text.strip()]
            else:
                element = element_source.find_element(By.XPATH, xpath)
                if attribute:
                    return element.get_attribute(attribute)
                else:
                    return element.text.strip()
        except Exception:
            return [] if multiple else None
    
    @staticmethod
    def check_section_exists(driver, xpath: str) -> bool:
        """Check if a section exists on the page."""
        try:
            return driver.find_element(By.XPATH, xpath) is not None
        except Exception:
            return False
    
    @staticmethod
    def clean_address(address_text: str) -> Optional[str]:
        """Clean and format address properly."""
        if not address_text:
            return None
        cleaned = re.sub(r'\s+', ' ', address_text.strip())
        return re.sub(r'Get Directions', '', cleaned).strip()
    
    @staticmethod
    def remove_duplicates_preserve_order(items: List[str]) -> List[str]:
        """Remove duplicates from list while preserving order."""
        unique_items = []
        seen = set()
        for item in items:
            normalized = ' '.join(item.split()).lower()
            if normalized not in seen:
                unique_items.append(item)
                seen.add(normalized)
        return unique_items
    
    @staticmethod
    def extract_location_name(url: str) -> str:
        """Extract location name from URL for filename."""
        try:
            parts = url.strip('/').split('/')
            if 'locations' in parts:
                idx = parts.index('locations')
                if idx + 1 < len(parts):
                    return parts[idx + 1]
        except:
            pass
        return "location"
    
    @staticmethod
    def extract_city_from_address(address: str) -> str:
        """Extract city and state from address for title."""
        if not address:
            return "LOCATION"
        
        parts = [part.strip() for part in address.split(',')]
        
        if len(parts) >= 3:
            city = parts[1].strip()
            state = parts[2].strip().split()[0]
            return f"{city.upper()}, {state.upper()}"
        elif len(parts) >= 2:
            city = parts[-2].strip()
            state = parts[-1].strip().split()[0]
            return f"{city.upper()}, {state.upper()}"
        
        return "LOCATION"


class WebDriverManager:
    """Manages Chrome WebDriver initialization and configuration."""
    
    def __init__(self):
        self.driver = None
    
    def get_driver(self) -> webdriver.Chrome:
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
        options.add_argument("--disable-web-security")
        options.add_argument("--disable-features=VizDisplayCompositor")
        options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        try:
            self.driver = webdriver.Chrome(options=options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            return self.driver
        except Exception as e:
            raise Exception(f"Failed to initialize Chrome driver: {e}")
    
    def wait_for_dynamic_content(self, location_name: str) -> bool:
        """Wait for location-specific content to load with optimized retry logic."""
        try:
            wait = WebDriverWait(self.driver, 30)
            wait.until(EC.presence_of_element_located((By.XPATH, "//div[@class='membership-options']")))
            wait.until(EC.presence_of_element_located((By.XPATH, "//li[contains(@class,'plan-preview')]")))
            
            for attempt in range(10):
                join_links = self.driver.find_elements(By.XPATH, "//a[contains(@href,'join-now')]")
                if join_links:
                    for link in join_links:
                        href = link.get_attribute('href')
                        if href and location_name.lower() in href.lower():
                            return True
                time.sleep(2)
            return False
        except Exception:
            return False
    
    def quit(self):
        """Quit the WebDriver."""
        if self.driver:
            self.driver.quit()


class GymInfoExtractor:
    """Extracts basic gym information including contact details and hours."""
    
    def __init__(self, driver):
        self.driver = driver
    
    def extract(self) -> Dict[str, Any]:
        """Extract gym information using consolidated extraction."""
        gym_info = {
            "name": Fit19_scrapper.safe_extract(self.driver, "//div[@class='page-section__body']//h1"),
            "address": Fit19_scrapper.clean_address(Fit19_scrapper.safe_extract(self.driver, "//div[@class='local-box__info']//div[@class='local-box__info-contact']//p[@class='address']")),
            "phone": Fit19_scrapper.safe_extract(self.driver, "//div[@class='local-box__info']//div[@class='local-box__info-contact']//p[@class='phone']"),
            "hours": Fit19_scrapper.safe_extract(self.driver, "//div[@class='local-box__info-hours']//div[@class='gym-hours']//p", multiple=True),
            "holiday_hours": [],
            "join_now_url": Fit19_scrapper.safe_extract(self.driver, "//div[@class='local-box__buttons']//span[@class='hs-cta-node button--square']//a[@class='button button--ghost join-cta']", "href"),
            "free_pass_url": None
        }
        
        # Extract holiday hours
        gym_info["holiday_hours"] = self._extract_holiday_hours()
        
        # Extract free pass URL
        gym_info["free_pass_url"] = self._extract_free_pass_url()
        
        return gym_info
    
    def _extract_holiday_hours(self) -> List[str]:
        """Extract holiday hours with enhanced logic."""
        holiday_buttons = [
            "//div[contains(text(), 'Holiday Hours') or contains(text(), 'View Holiday')]",
            "//a[contains(text(), 'Holiday Hours') or contains(text(), 'View Holiday')]",
            "//button[contains(text(), 'Holiday Hours') or contains(text(), 'View Holiday')]",
            "//*[contains(@class, 'holiday') and contains(text(), 'Hours')]",
            "//*[contains(@class, 'holiday') and contains(text(), 'View')]"
        ]
        
        for button_xpath in holiday_buttons:
            try:
                elements = self.driver.find_elements(By.XPATH, button_xpath)
                for elem in elements:
                    if elem.is_displayed():
                        self.driver.execute_script("arguments[0].click();", elem)
                        time.sleep(1)
                        
                        holiday_content = self._extract_holiday_content()
                        if holiday_content:
                            cleaned_hours = self._process_holiday_content(holiday_content)
                            if cleaned_hours:
                                return Fit19_scrapper.remove_duplicates_preserve_order(cleaned_hours)[:15]
            except:
                continue
        
        # Fallback: try direct extraction without clicking
        return self._extract_holiday_hours_fallback()
    
    def _extract_holiday_content(self) -> List[str]:
        """Extract holiday content from various selectors."""
        content_xpaths = [
            "//aside[@id='holiday-hours']//div[@class='holiday-hours__text']//p",
            "//div[@class='holiday-hours__text']//p",
            "//div[@class='tooltip__content']//p",
            "//div[@class='tooltip__content']//div",
            "//div[contains(@class, 'holiday-hours')]//p[not(contains(text(), 'View'))]",
            "//*[contains(@class, 'tooltip')]//p[not(contains(text(), 'View'))]",
            "//div[contains(@class, 'popup')]//p",
            "//*[contains(@class, 'overlay')]//p",
            "//div[contains(@class, 'modal')]//p"
        ]
        
        holiday_content = []
        for content_xpath in content_xpaths:
            if 'holiday-hours__text' in content_xpath:
                elements = self.driver.find_elements(By.XPATH, content_xpath)
                for elem in elements:
                    inner_html = elem.get_attribute('innerHTML')
                    if inner_html:
                        processed_html = inner_html.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
                        text_content = re.sub(r'<[^>]+>', '', processed_html)
                        text_content = re.sub(r'[ \t]+', ' ', text_content).strip()
                        if text_content and len(text_content) > 10:
                            holiday_content.append(text_content)
            else:
                content = Fit19_scrapper.safe_extract(self.driver, content_xpath, multiple=True)
                holiday_content.extend([c for c in content if c and len(c) > 5 and "View" not in c])
        
        # Also try to get complete tooltip content
        complete_content_xpaths = [
            "//div[@class='tooltip__content']",
            "//div[contains(@class, 'popup-content')]",
            "//div[contains(@class, 'modal-content')]"
        ]
        
        for complete_xpath in complete_content_xpaths:
            complete_text = Fit19_scrapper.safe_extract(self.driver, complete_xpath)
            if complete_text and len(complete_text) > 30:
                lines = complete_text.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and len(line) > 5 and any(word in line for word in ['Day', 'Open', 'Close', 'Closed', 'Easter', 'Memorial', 'Independence', 'Labor', 'Thanksgiving', 'Christmas', 'New Year']):
                        holiday_content.append(line)
        
        return holiday_content
    
    def _process_holiday_content(self, holiday_content: List[str]) -> List[str]:
        """Process and clean holiday content."""
        cleaned_hours = []
        
        for item in holiday_content:
            item = item.strip()
            
            # Skip unwanted content
            if any(skip in item.lower() for skip in ['jarvis avenue', 'newark, ca', 'get directions', 'mon-', 'tue-', 'wed-', 'thu-', 'fri-', 'sat-', 'sun-']):
                continue
            
            # Skip regular gym hours format
            if re.match(r'^(mon|tue|wed|thu|fri|sat|sun).*:\s*\d+', item, re.IGNORECASE):
                continue
            
            # Special handling for newline-separated holiday content
            if '\n' in item:
                processed_hours = self._process_multiline_holiday_content(item, cleaned_hours)
                cleaned_hours.extend(processed_hours)
            else:
                # Original logic for single-line items
                found_holiday = next((h for h in Fit19_scrapper.HOLIDAY_KEYWORDS if h.lower() in item.lower()), None)
                if found_holiday and any(time_word in item for time_word in ['Open', 'Close', 'Closed', 'AM', 'PM']):
                    cleaned = ' '.join(item.split())
                    if len(cleaned) > 10 and cleaned not in cleaned_hours:
                        cleaned_hours.append(cleaned)
        
        return cleaned_hours
    
    def _process_multiline_holiday_content(self, content: str, existing_hours: List[str]) -> List[str]:
        """Process multiline holiday content."""
        lines = content.split('\n')
        current_holiday = ""
        open_time = ""
        close_time = ""
        processed_hours = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Enhanced holiday name detection
            found_holiday = self._detect_holiday_name(line, existing_hours)
            
            if found_holiday:
                # If we have a previous complete holiday, add it
                if current_holiday and (open_time or close_time):
                    holiday_entry = f"{current_holiday} {open_time} {close_time}".strip()
                    if len(holiday_entry) > 5 and holiday_entry not in processed_hours:
                        processed_hours.append(holiday_entry)
                
                # Start new holiday
                current_holiday = found_holiday
                open_time = ""
                close_time = ""
            elif 'open' in line.lower() and any(char.isdigit() for char in line):
                open_time = line
            elif 'close' in line.lower() and (any(char.isdigit() for char in line) or 'closed' in line.lower()):
                close_time = line
            elif line.lower() == 'closed':
                close_time = 'Closed'
                # If we have Christmas and it's closed, it's Christmas Day
                if current_holiday == 'Christmas Eve' and close_time == 'Closed':
                    current_holiday = 'Christmas Day'
        
        # Add the last holiday if complete
        if current_holiday and (open_time or close_time):
            holiday_entry = f"{current_holiday} {open_time} {close_time}".strip()
            if len(holiday_entry) > 5 and holiday_entry not in processed_hours:
                processed_hours.append(holiday_entry)
        
        return processed_hours
    
    def _detect_holiday_name(self, line: str, existing_hours: List[str]) -> Optional[str]:
        """Detect holiday name from line with enhanced logic."""
        line_lower = line.lower()
        
        # Specific holiday matching
        if 'easter' in line_lower:
            return 'Easter'
        elif 'christmas eve' in line_lower:
            return 'Christmas Eve'
        elif 'christmas day' in line_lower:
            return 'Christmas Day'
        elif 'christmas' in line_lower:
            christmas_eve_exists = any("Christmas Eve" in h for h in existing_hours)
            return 'Christmas Day' if christmas_eve_exists else 'Christmas Eve'
        elif "new year's eve" in line_lower or 'new years eve' in line_lower:
            return "New Year's Eve"
        elif "new year's day" in line_lower or 'new years day' in line_lower:
            return "New Year's Day"
        elif 'new year' in line_lower:
            ny_eve_exists = any("New Year's Eve" in h for h in existing_hours)
            return "New Year's Day" if ny_eve_exists else "New Year's Eve"
        else:
            # Use keyword matching for other holidays
            return next((h for h in Fit19_scrapper.HOLIDAY_KEYWORDS if h.lower() in line_lower), None)
    
    def _extract_holiday_hours_fallback(self) -> List[str]:
        """Fallback method to extract holiday hours without clicking."""
        fallback_xpaths = [
            "//aside[@id='holiday-hours']//div[@class='holiday-hours__text']//p",
            "//div[@class='holiday-hours__text']//p",
            "//div[@class='holiday-hours holiday-hours--active']//aside[@class='holiday-hours__tooltip']//div[@class='holiday-hours__text']//p",
            "//div[@class='holiday-hours']//div[@class='holiday-hours__text']//p",
            "//div[contains(@class, 'holiday-hours')]//div[contains(@class, 'tooltip')]//p",
            "//div[contains(@class, 'holiday-hours')]//aside//p",
            "//aside[contains(@class, 'holiday-hours')]//p",
            "//div[@class='holiday-hours']//p[not(contains(text(), 'View'))]"
        ]
        
        for xpath in fallback_xpaths:
            if 'holiday-hours__text' in xpath:
                elements = self.driver.find_elements(By.XPATH, xpath)
                fallback_content = []
                for elem in elements:
                    inner_html = elem.get_attribute('innerHTML')
                    if inner_html:
                        processed_html = inner_html.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
                        text_content = re.sub(r'<[^>]+>', '', processed_html)
                        text_content = re.sub(r'[ \t]+', ' ', text_content).strip()
                        if text_content and len(text_content) > 10:
                            fallback_content.append(text_content)
                    else:
                        text = elem.text.strip()
                        if text and len(text) > 10:
                            fallback_content.append(text)
                
                if fallback_content:
                    cleaned_hours = []
                    for content in fallback_content:
                        processed_hours = self._process_multiline_holiday_content(content, cleaned_hours)
                        cleaned_hours.extend(processed_hours)
                    
                    if cleaned_hours:
                        return Fit19_scrapper.remove_duplicates_preserve_order(cleaned_hours)[:15]
            else:
                holiday_text = Fit19_scrapper.safe_extract(self.driver, xpath, multiple=True)
                if holiday_text:
                    cleaned_hours = []
                    for text in holiday_text:
                        if text and len(text) > 10 and "View" not in text:
                            has_holiday = any(keyword.lower() in text.lower() for keyword in Fit19_scrapper.HOLIDAY_KEYWORDS)
                            has_time_info = any(time_word in text for time_word in ['Open', 'Close', 'Closed', 'AM', 'PM', 'am', 'pm', ':'])
                            
                            if has_holiday or has_time_info:
                                cleaned = ' '.join(text.split())
                                if len(cleaned) > 10 and cleaned not in cleaned_hours:
                                    cleaned_hours.append(cleaned)
                    
                    if cleaned_hours:
                        return Fit19_scrapper.remove_duplicates_preserve_order(cleaned_hours)[:15]
        
        return []
    
    def _extract_free_pass_url(self) -> Optional[str]:
        """Extract free pass URL."""
        free_pass_selectors = [
            "//span[@class='hs-cta-node button--square']//a[@class='button popup offer-cta']",
            "//a[@class='button popup offer-cta']",
            "//a[contains(@class, 'offer-cta')]"
        ]
        
        for selector in free_pass_selectors:
            url = Fit19_scrapper.safe_extract(self.driver, selector, "href")
            if url:
                return url
        
        return None


class VaultExtractor:
    """Extracts vault section information."""
    
    def __init__(self, driver):
        self.driver = driver
    
    def extract(self) -> Dict[str, Any]:
        """Extract vault section if available."""
        vault_data = {"exists": False, "heading": None, "side_content": None, "main_content": [], "facilities": [], "learn_more_url": None}
        
        vault_selectors = [
            "//div[@class='container container--base']//div[@class='page-section__body']//div[@class='text twocol__right ']",
            "//div[contains(@class, 'twocol__right')]",
            "//section[contains(@class, 'vault')]"
        ]
        
        if any(Fit19_scrapper.check_section_exists(self.driver, selector) for selector in vault_selectors):
            vault_data["exists"] = True
            base_xpath = "//div[@class='container container--base']//div[@class='page-section__body']//div[@class='text twocol__right']"
            vault_data.update({
                "heading": Fit19_scrapper.safe_extract(self.driver, f"{base_xpath}//h2"),
                "side_content": Fit19_scrapper.safe_extract(self.driver, f"{base_xpath}//h3"),
                "main_content": Fit19_scrapper.safe_extract(self.driver, f"{base_xpath}//p", multiple=True),
                "facilities": Fit19_scrapper.safe_extract(self.driver, f"{base_xpath}//ul[@class='two-columns']//li", multiple=True),
                "learn_more_url": Fit19_scrapper.safe_extract(self.driver, f"{base_xpath}//a", "href")
            })
        
        return vault_data


class DescriptionExtractor:
    """Extracts gym description and amenities."""
    
    def __init__(self, driver):
        self.driver = driver
    
    def extract(self) -> Dict[str, Any]:
        """Extract gym description section avoiding vault and manager content."""
        description_data = {"heading": None, "content": [], "amenities": []}
        
        all_headings = Fit19_scrapper.safe_extract(self.driver, "//div[@class='container container--base']//div[@class='page-section__body']//h2", multiple=True)
        for heading in all_headings:
            if heading and not any(word in heading.upper() for word in ['VAULT', 'MANAGER', 'MEET OUR']):
                description_data["heading"] = heading
                break
        
        # Filter content excluding vault and manager sections
        all_paragraphs = Fit19_scrapper.safe_extract(self.driver, "//div[@class='container container--base']//div[@class='page-section__body']//p", multiple=True)
        vault_content = set(Fit19_scrapper.safe_extract(self.driver, "//div[@class='text twocol__right ']//p", multiple=True))
        manager_content = set(Fit19_scrapper.safe_extract(self.driver, "//div[@class='managers-list__manager-info']//p", multiple=True))
        
        for paragraph in all_paragraphs:
            if (paragraph and paragraph not in vault_content and paragraph not in manager_content and
                not any(phrase in paragraph.lower() for phrase in ['club manager', 'meet our', 'fitness journey began'])):
                    description_data["content"].append(paragraph)
        
        description_data["amenities"] = Fit19_scrapper.safe_extract(self.driver, "//div[@class='container container--base']//div[@class='page-section__body']//div[@class='twocol__amenities']//ul[@class='amenities-list two-columns']//li", multiple=True)
        
        return description_data


class MembershipExtractor:
    """Extracts membership plans with toggle support and enhanced fee extraction."""
    
    def __init__(self, driver):
        self.driver = driver
    
    def extract(self) -> Dict[str, Any]:
        """Extract membership plans with toggle support and enhanced fee extraction."""
        membership_data = {"exists": False, "commitments": {}, "disclaimer": None}
        
        try:
            membership_section = self.driver.find_element(By.XPATH, "//div[@class='membership-options']")
            self.driver.execute_script("arguments[0].scrollIntoView();", membership_section)
            
            # Extract disclaimer note
            membership_data["disclaimer"] = self._extract_disclaimer()
            
            # Check for commitment toggle
            commitment_toggles = self.driver.find_elements(By.XPATH, "//fieldset[@class='membership-options__commitment']//label")
            
            if commitment_toggles:
                # Handle toggle-based membership plans
                self._extract_toggle_based_plans(commitment_toggles, membership_data)
            else:
                # Fallback to original logic for non-toggle plans
                self._extract_default_plans(membership_data)
                
        except:
            pass
        
        return membership_data
    
    def _extract_disclaimer(self) -> Optional[str]:
        """Extract disclaimer note from membership options."""
        disclaimer_text = Fit19_scrapper.safe_extract(self.driver, "//small[@class='membership-options__disclaimer']")
        return disclaimer_text.strip() if disclaimer_text else None
    
    def _extract_toggle_based_plans(self, commitment_toggles: List, membership_data: Dict[str, Any]):
        """Extract plans with commitment toggles."""
        for toggle in commitment_toggles:
            try:
                # Click the toggle to switch commitment type
                self.driver.execute_script("arguments[0].click();", toggle)
                time.sleep(2)
                
                # Extract commitment type from toggle text
                commitment_text = toggle.text.strip()
                if not commitment_text:
                    commitment_text = "Default Commitment"
                
                # SWAP THE COMMITMENT TYPES - the titles are currently incorrect
                if "12" in commitment_text.lower() and "month" in commitment_text.lower():
                    actual_commitment_type = "Month-to-Month"
                elif "month" in commitment_text.lower():
                    actual_commitment_type = "12-Month Commitment"
                else:
                    actual_commitment_type = commitment_text
                
                # Extract plans for this commitment type
                plans = self.driver.find_elements(By.XPATH, "//div[@class='membership-options']//li[contains(@class,'plan-preview')]")
                if not plans:
                    plans = self.driver.find_elements(By.XPATH, "//div[@class='membership-options']//li")
                
                commitment_plans = []
                
                for i, plan in enumerate(plans, 1):
                    plan_data = self._extract_single_plan(plan, i, actual_commitment_type)
                    if self._validate_plan(plan_data):
                        commitment_plans.append(plan_data)
                
                if commitment_plans:
                    membership_data["commitments"][actual_commitment_type] = commitment_plans
                    membership_data["exists"] = True
                    
            except:
                continue
    
    def _extract_default_plans(self, membership_data: Dict[str, Any]):
        """Extract plans without commitment toggles."""
        plans = self.driver.find_elements(By.XPATH, "//div[@class='membership-options']//li[contains(@class,'plan-preview')]")
        if not plans:
            plans = self.driver.find_elements(By.XPATH, "//div[@class='membership-options']//li")
        
        if plans:
            membership_data["exists"] = True
            default_plans = []
            
            for i, plan in enumerate(plans, 1):
                plan_data = self._extract_single_plan(plan, i, "Default")
                if self._validate_plan(plan_data):
                    default_plans.append(plan_data)
            
            if default_plans:
                membership_data["commitments"]["Default"] = default_plans
    
    def _extract_single_plan(self, plan, plan_number: int, commitment_type: str) -> Dict[str, Any]:
        """Extract data for a single membership plan."""
        plan_data = {
            "heading": None, "sub_heading": None, "descriptor": None, "pricing": None,
            "striked_price": None, "enrollment_fee": None, "enrollment_description": None,
            "annual_fee": None, "fees_description": None, "offer_expire": None, "select_membership_url": None,
            "commitment_type": commitment_type,
            "amenities": {"amenities_list": [], "amenities_tooltips": [], "amenities_urls": []}
        }
        
        plan_text = plan.text
        
        # Extract plan name
        plan_data["heading"] = self._extract_plan_name(plan, plan_number)
        
        # Extract sub-heading and descriptor
        self._extract_plan_metadata(plan, plan_text, plan_data)
        
        # Extract pricing information
        self._extract_pricing_info(plan, plan_text, plan_data)
        
        # Extract join link
        self._extract_join_link(plan, plan_data)
        
        # Extract amenities
        self._extract_amenities(plan, plan_data)
        
        return plan_data
    
    def _extract_plan_name(self, plan, plan_number: int) -> str:
        """Extract plan name from various selectors."""
        name_selectors = [".//h3", ".//h2", ".//h4"]
        for selector in name_selectors:
            try:
                name_elem = plan.find_element(By.XPATH, selector)
                name = name_elem.text.strip()
                if name and len(name) > 0 and name not in ['What\'s included?', 'Select This Membership']:
                    if len(name) >= 3 or name.lower() in ['premium', 'basic', 'standard', 'plus', 'pro']:
                        return name
            except:
                continue
        
        return f"Plan {plan_number}"
    
    def _extract_plan_metadata(self, plan, plan_text: str, plan_data: Dict[str, Any]):
        """Extract sub-heading and descriptor."""
        if "All Access + The Vault" in plan_text:
            plan_data["sub_heading"] = "All Access + The Vault"
        elif "All Access" in plan_text:
            plan_data["sub_heading"] = "All Access"
        
        # Extract sub-headline from plan-preview__header
        try:
            sub_headline_elem = plan.find_element(By.XPATH, ".//div[@class='plan-preview__header']//p")
            sub_headline_text = sub_headline_elem.text.strip()
            if sub_headline_text:
                plan_data["sub_heading"] = sub_headline_text
        except:
            pass
        
        if "Most Popular" in plan_text:
            plan_data["descriptor"] = "Most Popular!"
        elif "Best Value" in plan_text:
            plan_data["descriptor"] = "Best Value!"
    
    def _extract_pricing_info(self, plan, plan_text: str, plan_data: Dict[str, Any]):
        """Extract all pricing-related information."""
        # Extract pricing
        pricing_patterns = [
            r'\$(\d{1,3}(?:\.\d{2})?)\s*/\s*monthly',
            r'(\$\d{1,3}(?:\.\d{2})?)\s*/\s*mo(?:nth)?',
            r'\$(\d{1,3}(?:\.\d{2})?)\s*per\s*month'
        ]
        
        for pattern in pricing_patterns:
            match = re.search(pattern, plan_text, re.IGNORECASE)
            if match:
                price = match.group(1)
                if not price.startswith('$'):
                    price = f"${price}"
                plan_data["pricing"] = f"{price} /mo"
                break
        
        # Extract striked price
        try:
            recurring_base_elem = plan.find_element(By.XPATH, ".//div[@class='plan-preview__recurring-base']")
            base_html = recurring_base_elem.get_attribute('innerHTML')
            if base_html:
                del_match = re.search(r'<del>\$(\d{1,3}(?:\.\d{2})?)</del>', base_html)
                if del_match:
                    plan_data["striked_price"] = f"~~${del_match.group(1)}~~"
        except:
            pass
        
        # Extract enrollment fee
        enrollment_patterns = [
            r'~~\$(\d{1,3}(?:\.\d{2})?)~~\s*\$(\d{1,3}(?:\.\d{2})?)\s*to\s*Join',
            r'\$(\d{1,3}(?:\.\d{2})?)\s*to\s*Join'
        ]
        
        for pattern in enrollment_patterns:
            match = re.search(pattern, plan_text, re.IGNORECASE)
            if match:
                if len(match.groups()) == 2:
                    plan_data["enrollment_fee"] = f"~~${match.group(1)}~~ ${match.group(2)} to Join!"
                else:
                    plan_data["enrollment_fee"] = f"${match.group(1)} to Join!"
                break
        
        # Extract fees section content
        self._extract_fees_description(plan, plan_data)
        
        # Extract offer expiration
        expire_match = re.search(r'Offer expires (\d{1,2}/\d{1,2}/\d{2,4})', plan_text, re.IGNORECASE)
        if expire_match:
            plan_data["offer_expire"] = f"expires on {expire_match.group(1)}"
    
    def _extract_fees_description(self, plan, plan_data: Dict[str, Any]):
        """Extract fees description with HTML processing."""
        try:
            fees_elem = plan.find_element(By.XPATH, ".//div[@class='plan-preview__fees']//div[@class='plan-preview__price-description']")
            fees_html = fees_elem.get_attribute('innerHTML')
            if fees_html:
                processed_html = fees_html.replace('<del>', '~~').replace('</del>', '~~')
                fees_text = re.sub(r'<[^>]+>', '', processed_html)
                fees_text = ' '.join(fees_text.split()).strip()
                # Filter out the normally~~$24.99~~ line
                if fees_text and not re.match(r'^normally~~\$\d+\.\d+~~$', fees_text.strip()):
                    plan_data["fees_description"] = fees_text
                    
                    # Extract annual fee if present
                    annual_patterns = [
                        r'\$(\d{1,3}(?:\.\d{2})?)\s*Annual\s*Fee',
                        r'Annual\s*Fee.*?\$(\d{1,3}(?:\.\d{2})?)',
                        r'\$(\d{1,3}(?:\.\d{2})?)\s*per\s*year'
                    ]
                    for pattern in annual_patterns:
                        match = re.search(pattern, fees_text, re.IGNORECASE)
                        if match:
                            plan_data["annual_fee"] = f"${match.group(1)} Annual Fee"
                            break
        except:
            pass
        
        # Extract additional fees content from recurring-base
        try:
            recurring_fees_elem = plan.find_element(By.XPATH, ".//div[@class='plan-preview__fees']//div[@class='plan-preview__recurring-base']")
            recurring_fees_html = recurring_fees_elem.get_attribute('innerHTML')
            if recurring_fees_html:
                processed_html = recurring_fees_html.replace('<del>', '~~').replace('</del>', '~~')
                recurring_fees_text = re.sub(r'<[^>]+>', '', processed_html)
                recurring_fees_text = ' '.join(recurring_fees_text.split()).strip()
                # Filter out the normally~~$24.99~~ line
                if recurring_fees_text and not re.match(r'^normally~~\$\d+\.\d+~~$', recurring_fees_text.strip()):
                    if plan_data.get("fees_description"):
                        plan_data["fees_description"] += f" {recurring_fees_text}"
                    else:
                        plan_data["fees_description"] = recurring_fees_text
            else:
                recurring_fees_text = recurring_fees_elem.text.strip()
                # Filter out the normally~~$24.99~~ line
                if recurring_fees_text and not re.match(r'^normally~~\$\d+\.\d+~~$', recurring_fees_text.strip()):
                    if plan_data.get("fees_description"):
                        plan_data["fees_description"] += f" {recurring_fees_text}"
                    else:
                        plan_data["fees_description"] = recurring_fees_text
        except:
            pass
    
    def _extract_join_link(self, plan, plan_data: Dict[str, Any]):
        """Extract join/select membership link."""
        link_selectors = [
            ".//a[contains(text(),'Select This Membership')]",
            ".//a[contains(@href,'join-now')]",
            ".//a[contains(text(),'Join')]"
        ]
        
        for selector in link_selectors:
            try:
                link_elem = plan.find_element(By.XPATH, selector)
                link = link_elem.get_attribute('href')
                if link:
                    plan_data["select_membership_url"] = link
                    break
            except:
                continue
    
    def _extract_amenities(self, plan, plan_data: Dict[str, Any]):
        """Extract amenities for the plan."""
        details_elements = plan.find_elements(By.XPATH, ".//details")
        for details in details_elements:
            try:
                if not details.get_attribute("open"):
                    summary = details.find_element(By.XPATH, ".//summary")
                    self.driver.execute_script("arguments[0].click();", summary)
                
                amenity_items = details.find_elements(By.XPATH, ".//li")
                for amenity_elem in amenity_items:
                    try:
                        # Check for tooltip
                        has_tooltip = None
                        try:
                            has_tooltip = amenity_elem.find_element(By.CLASS_NAME, "tooltip")
                        except:
                            pass
                        
                        if has_tooltip:
                            self._extract_tooltip_amenity(has_tooltip, plan_data)
                        else:
                            self._extract_regular_amenity(amenity_elem, plan_data)
                    except:
                        continue
            except:
                continue
    
    def _extract_tooltip_amenity(self, has_tooltip, plan_data: Dict[str, Any]):
        """Extract amenity with tooltip."""
        try:
            button_elem = has_tooltip.find_element(By.CLASS_NAME, "tooltip__toggle")
            self.driver.execute_script("arguments[0].click();", button_elem)
            time.sleep(0.1)
            
            amenity_name = button_elem.text.strip()
            tooltip_text = ""
            
            try:
                tooltip_content_div = has_tooltip.find_element(By.XPATH, ".//div[@class='tooltip__content']//div")
                innerHTML = tooltip_content_div.get_attribute("innerHTML")
                if innerHTML:
                    tooltip_text = re.sub(r'<[^>]+>', ' ', innerHTML).strip()
                    tooltip_text = ' '.join(tooltip_text.split())
            except:
                pass
            
            link_url = Fit19_scrapper.safe_extract(has_tooltip, ".//a", "href")
                
            if amenity_name:
                if link_url and tooltip_text:
                    formatted_amenity = f"[{amenity_name}]({link_url}): {tooltip_text}"
                elif tooltip_text:
                    formatted_amenity = f"{amenity_name}: {tooltip_text}"
                elif link_url:
                    formatted_amenity = f"[{amenity_name}]({link_url})"
                else:
                    formatted_amenity = amenity_name
                
                if not any(skip in formatted_amenity.lower() for skip in ['learn more', 'what\'s included']):
                    plan_data["amenities"]["amenities_list"].append(formatted_amenity)
                    plan_data["amenities"]["amenities_urls"].append(link_url or "")
        except:
            pass
        finally:
            try:
                self.driver.execute_script("arguments[0].click();", button_elem)
            except:
                pass
    
    def _extract_regular_amenity(self, amenity_elem, plan_data: Dict[str, Any]):
        """Extract regular amenity without tooltip."""
        amenity_text = amenity_elem.text.strip()
        if amenity_text and len(amenity_text) > 2:
            if not any(skip in amenity_text.lower() for skip in ['learn more', 'what\'s included']):
                amenity_url = Fit19_scrapper.safe_extract(amenity_elem, ".//a", "href")
                formatted_amenity = f"[{amenity_text}]({amenity_url})" if amenity_url else amenity_text
                plan_data["amenities"]["amenities_list"].append(formatted_amenity)
                plan_data["amenities"]["amenities_urls"].append(amenity_url or "")
    
    def _validate_plan(self, plan_data: Dict[str, Any]) -> bool:
        """Validate that the plan has sufficient data."""
        has_pricing = plan_data["pricing"] or plan_data["enrollment_fee"]
        has_meaningful_name = plan_data["heading"] and not plan_data["heading"].startswith("Plan ")
        has_amenities = len(plan_data["amenities"]["amenities_list"]) >= 2
        has_join_link = plan_data["select_membership_url"]
        
        return (has_pricing or plan_data["descriptor"] or 
                (has_meaningful_name and (has_amenities or has_join_link)) or
                (plan_data["sub_heading"] and plan_data["amenities"]["amenities_list"]))


class ManagerExtractor:
    """Extracts manager section information."""
    
    def __init__(self, driver):
        self.driver = driver
    
    def extract(self) -> Dict[str, Any]:
        """Extract manager section with streamlined detection."""
        manager_data = {"exists": False, "managers": []}
        
        manager_xpaths = [
            "//section[@id='managers']//div[@class='managers-list']//div[@class='managers-list__manager-info']",
            "//section[@id='managers']//div[contains(@class,'manager-info')]",
            "//div[@id='managers']//div[contains(@class,'manager')]",
            "//*[@id='managers']//*[contains(@class,'manager')]"
        ]
        
        manager_elements = []
        for xpath in manager_xpaths:
            try:
                elements = self.driver.find_elements(By.XPATH, xpath)
                if elements:
                    manager_elements = elements
                    break
            except:
                continue
        
        if not manager_elements:
            return manager_data
        
        manager_data["exists"] = True
        
        for manager_element in manager_elements:
            try:
                manager_info = self._extract_single_manager(manager_element)
                if manager_info['name'] or (manager_info['title_and_about'] and len(manager_info['title_and_about']) > 10):
                    manager_data["managers"].append(manager_info)
            except:
                continue
        
        if not manager_data["managers"]:
            manager_data["exists"] = False
        
        return manager_data
    
    def _extract_single_manager(self, manager_element) -> Dict[str, str]:
        """Extract information for a single manager."""
        manager_info = {}
        
        # Extract manager name
        name_selectors = [".//h4", ".//h3", ".//h2"]
        manager_name = ""
        for selector in name_selectors:
            try:
                name_elem = manager_element.find_element(By.XPATH, selector)
                name_text = name_elem.text.strip()
                if name_text and len(name_text) < 50:
                    if not any(generic in name_text.lower() for generic in ['meet our', 'manager', 'about']):
                        manager_name = name_text
                        break
            except:
                continue
        
        manager_info['name'] = manager_name
        
        # Extract description
        p_texts = Fit19_scrapper.safe_extract(self.driver, ".//p", multiple=True, context=manager_element)
        meaningful_p_texts = []
        
        for p_text in p_texts:
            if (p_text and len(p_text.strip()) > 20 and 
                p_text.strip() != manager_info['name'] and
                not any(skip in p_text.lower() for skip in ['meet our', 'contact', 'phone:', 'email:']) and
                p_text.strip() not in ['Club Manager', 'General Manager']):
                meaningful_p_texts.append(p_text.strip())
        
        if not meaningful_p_texts:
            # Fallback to full text extraction
            manager_full_text = manager_element.text.strip()
            if manager_full_text and len(manager_full_text) > 50:
                lines = [line.strip() for line in manager_full_text.split('\n') if line.strip()]
                for line in lines:
                    if (len(line) > 30 and line != manager_info['name'] and
                        line not in ['Club Manager', 'General Manager'] and
                        'fitness journey' in line.lower()):
                        meaningful_p_texts.append(line)
        
        manager_info['title_and_about'] = " ".join(meaningful_p_texts) if meaningful_p_texts else ""
        
        return manager_info


class PassExtractor:
    """Extracts 3-day pass section information."""
    
    def __init__(self, driver):
        self.driver = driver
    
    def extract(self) -> Dict[str, Any]:
        """Extract 3-day pass section if available."""
        pass_data = {"exists": False, "heading": None, "description": [], "signup_url": None}
        
        pass_selectors = [
            "//div[@class='page-section__body']//div[@class='cta-banner__left text--medium']",
            "//div[contains(@class, 'cta-banner')]"
        ]
        
        if any(Fit19_scrapper.check_section_exists(self.driver, selector) for selector in pass_selectors):
                pass_data["exists"] = True
                pass_data["heading"] = Fit19_scrapper.safe_extract(self.driver, "//div[@class='page-section__body']//div[@class='cta-banner__left text--medium']//h2")
                pass_data["description"] = Fit19_scrapper.safe_extract(self.driver, "//div[@class='page-section__body']//div[@class='cta-banner__left text--medium']//p", multiple=True)
            
                signup_selectors = [
                "//div[@class='page-section__body']//div[@class='cta-banner__right']//a",
                    "//a[@class='button popup offer-cta']"
            ]
        
                for selector in signup_selectors:
                    signup_url = Fit19_scrapper.safe_extract(self.driver, selector, "href")
                    if signup_url:
                        pass_data["signup_url"] = signup_url
                        break
        
        return pass_data


class DataValidator:
    """Validates extracted data for location-specific content."""
    
    @staticmethod
    def validate_extracted_data(data: Dict[str, Any], location_name: str) -> bool:
        """Validate that extracted data is location-specific, not template data."""
        if data.get('membership', {}).get('exists') and data['membership'].get('commitments'):
            for commitment_type, plans in data['membership']['commitments'].items():
                for plan in plans:
                    join_url = plan.get('select_membership_url', '')
                    if join_url:
                        join_url_lower = join_url.lower()
                        river_vale_patterns = ['river-vale', 'river+vale', 'river%20vale', 'rivervale']
                        if any(pattern in join_url_lower for pattern in river_vale_patterns):
                            return False
        return True


class MarkdownWriter:
    """Handles markdown file generation and formatting."""
    
    def __init__(self):
        self.current_date = datetime.now().strftime("%d-%m-%y")
        self.output_dir = f"fit19_location_{self.current_date}"
    
    def write_markdown(self, data: Dict[str, Any], url: str) -> str:
        """Write the scraped data into a markdown file matching the exact campbell.md format."""
        os.makedirs(self.output_dir, exist_ok=True)
        
        location_name = Fit19_scrapper.extract_location_name(url)
        filename = f"location_{location_name}_cleaned.md"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            self._write_header(f, data, url, location_name)
            self._write_location_details(f, data)
            self._write_gym_timings(f, data)
            self._write_vault_section(f, data)
            self._write_about_club(f, data)
            self._write_amenities(f, data)
            self._write_membership_plans(f, data)
            self._write_manager_information(f, data)
            self._write_three_day_pass(f, data)
        
        return filepath
    
    def _write_header(self, f, data: Dict[str, Any], url: str, location_name: str):
        """Write the markdown header."""
        if data['gym_info'].get('name'):
            f.write(f"# {data['gym_info']['name']}\n\n")
        elif data['gym_info']['address']:
            city_name = Fit19_scrapper.extract_city_from_address(data['gym_info']['address'])
            f.write(f"# {city_name}\n\n")
        else:
            f.write(f"# {location_name.upper()}\n\n")
        
        f.write(f"**URL:** {url}\n\n")
    
    def _write_location_details(self, f, data: Dict[str, Any]):
        """Write location details section."""
        f.write("## Location Details\n")
        f.write("- **Club Type:** Fitness Club\n")
        
        if data['gym_info']['address']:
            f.write(f"- **Address:** {data['gym_info']['address']}\n")
            encoded_address = data['gym_info']['address'].replace(' ', '+').replace(',', ',')
            f.write(f"- **Google Maps:** [Get Directions](https://www.google.com/maps/dir/Current+Location/{encoded_address})\n")
        
        if data['gym_info']['phone']:
            f.write(f"- **Phone:** {data['gym_info']['phone']}\n")
        
        if data['gym_info']['join_now_url']:
            f.write(f"- **[Join Now]({data['gym_info']['join_now_url']})**\n")
        
        pass_url = data['gym_info']['free_pass_url'] or (data['three_day_pass']['signup_url'] if data['three_day_pass']['exists'] else None)
        if pass_url:
            f.write(f"- **[Free 3-Day Gym Pass]({pass_url})**\n")
        
        f.write("\n")
    
    def _write_gym_timings(self, f, data: Dict[str, Any]):
        """Write gym timings section."""
        f.write("## Gym Timings\n\n")
        f.write("### Gym Hours\n\n")
        
        if data['gym_info']['hours']:
            if isinstance(data['gym_info']['hours'], list):
                for hour in data['gym_info']['hours']:
                    f.write(f"- {hour}\n")
            else:
                f.write(f"- {data['gym_info']['hours']}\n")
            f.write("\n")
        
        if data['gym_info']['holiday_hours']:
            f.write("### Holiday Hours\n\n")
            if isinstance(data['gym_info']['holiday_hours'], list):
                for hour in data['gym_info']['holiday_hours']:
                    f.write(f"- {hour}\n")
            else:
                f.write(f"- {data['gym_info']['holiday_hours']}\n")
            f.write("\n")
    
    def _write_vault_section(self, f, data: Dict[str, Any]):
        """Write vault section."""
        if data['vault_section']['exists']:
            f.write("## Vault Information\n")
            if data['vault_section']['heading']:
                f.write(f"{data['vault_section']['heading']}\n")
            if data['vault_section']['side_content']:
                f.write(f"{data['vault_section']['side_content']}\n")
            for content in data['vault_section']['main_content']:
                f.write(f"{content}\n")
            if data['vault_section']['facilities']:
                for facility in data['vault_section']['facilities']:
                    f.write(f"- {facility}\n")
            if data['vault_section']['learn_more_url']:
                f.write(f"[Learn More]({data['vault_section']['learn_more_url']})\n")
            f.write("\n")
    
    def _write_about_club(self, f, data: Dict[str, Any]):
        """Write about the club section."""
        if data['gym_description']['heading'] or data['gym_description']['content']:
            f.write("## About the Club\n")
            if data['gym_description']['heading']:
                f.write(f"{data['gym_description']['heading']}\n")
            for content in data['gym_description']['content']:
                f.write(f"{content}\n")
            f.write("\n")
    
    def _write_amenities(self, f, data: Dict[str, Any]):
        """Write amenities section."""
        if data['gym_description']['amenities']:
            f.write("## Amenities\n")
            for amenity in data['gym_description']['amenities']:
                f.write(f"- {amenity}\n")
            f.write("\n")
    
    def _write_membership_plans(self, f, data: Dict[str, Any]):
        """Write membership plans section."""
        if data['membership']['exists'] and data['membership']['commitments']:
            f.write("## Membership Plans\n\n")
            for commitment_type, plans in data['membership']['commitments'].items():
                # Format commitment type for display
                if commitment_type.lower() in ['12-month', '12 month', '12-month commitment']:
                    display_commitment = "12-Month Commitment"
                elif commitment_type.lower() in ['month-to-month', 'month to month', 'month-to-month commitment']:
                    display_commitment = "Month-to-Month"
                else:
                    display_commitment = commitment_type
                
                f.write(f"## {display_commitment}\n\n")
                for plan in plans:
                    self._write_plan_details(f, plan, "")
            
            # Write disclaimer after membership plans
            if data['membership'].get('disclaimer'):
                f.write(f"**Note:** {data['membership']['disclaimer']}\n\n")
    
    def _write_plan_details(self, f, plan: Dict[str, Any], indent: str):
        """Write individual plan details following the new format."""
        if plan['heading']:
            # Write plan heading with commitment type
            commitment_type = plan.get('commitment_type', 'Default')
            f.write(f"{indent}### {plan['heading']} ({commitment_type} commitment plan)\n\n")
            
            # Write pricing information
            if plan['pricing']:
                expire_text = f" ({plan['offer_expire']})" if plan.get('offer_expire') else ""
                f.write(f"{indent}* Price: {plan['pricing']}{expire_text}\n")
            
            # Write sub-heading if available
            if plan.get('sub_heading'):
                f.write(f"{indent}* {plan['sub_heading']}\n")
            
            # Write enrollment fee
            if plan['enrollment_fee']:
                f.write(f"{indent}* {plan['enrollment_fee']}\n")
            
            # Write annual fee
            if plan['annual_fee']:
                f.write(f"{indent}* {plan['annual_fee']}\n")
            
            # Write enrollment description if available
            if plan.get('enrollment_description'):
                f.write(f"{indent}* {plan['enrollment_description']}\n")
            
            # Write join link
            if plan['select_membership_url']:
                f.write(f"{indent}* [Join Now]({plan['select_membership_url']})\n")
            
            # Write amenities section
            if plan['amenities']['amenities_list']:
                f.write(f"\n{indent}#### {plan['heading']} Amenities ({commitment_type} commitment plan):\n\n")
                for amenity in plan['amenities']['amenities_list']:
                    f.write(f"{indent}{amenity}\n")
            
            f.write("\n")
    
    def _write_manager_information(self, f, data: Dict[str, Any]):
        """Write manager information section."""
        if data['manager_section']['exists']:
            f.write("## Manager Information\n")
            if data['manager_section']['managers']:
                for manager in data['manager_section']['managers']:
                    if manager.get('name'):
                        f.write(f"- **{manager['name']}**\n")
                    if manager.get('title_and_about'):
                        f.write(f"  - {manager['title_and_about']}\n")
            else:
                f.write("- No manager information available\n")
            f.write("\n")
    
    def _write_three_day_pass(self, f, data: Dict[str, Any]):
        """Write 3-day guest pass section."""
        if data['three_day_pass']['exists']:
            f.write("## 3-Day Guest Pass\n")
            if data['three_day_pass']['heading']:
                f.write(f"{data['three_day_pass']['heading']}\n\n")
            if data['three_day_pass']['description']:
                for desc in data['three_day_pass']['description']:
                    f.write(f"{desc}\n\n")
            if data['three_day_pass']['signup_url']:
                f.write(f"[Sign Up for Free 3-Day Pass]({data['three_day_pass']['signup_url']})\n\n")


class Fit19Scraper:
    """Main scraper class that orchestrates the entire scraping process."""
    
    def __init__(self):
        self.driver_manager = WebDriverManager()
        self.driver = None
        self.markdown_writer = MarkdownWriter()
    
    def scrape_all_locations(self):
        """Main function to orchestrate the scraping process for multiple URLs."""
        try:
            self.driver = self.driver_manager.get_driver()
            
            for url in Fit19_scrapper.URLS_TO_SCRAPE:
                try:
                    self._scrape_single_location(url)
                except Exception as e:
                    print(f"Error processing {url}: {e}")
                    continue
           
        except Exception as e:
            print(f"Error initializing driver: {e}")
        finally:
            self.driver_manager.quit()
    
    def _scrape_single_location(self, url: str):
        """Scrape a single location URL."""
        self.driver.get(url)
        location_name = Fit19_scrapper.extract_location_name(url)
        
        WebDriverWait(self.driver, 15).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        self.driver_manager.wait_for_dynamic_content(location_name)
        
        # Initialize extractors
        gym_extractor = GymInfoExtractor(self.driver)
        vault_extractor = VaultExtractor(self.driver)
        description_extractor = DescriptionExtractor(self.driver)
        membership_extractor = MembershipExtractor(self.driver)
        manager_extractor = ManagerExtractor(self.driver)
        pass_extractor = PassExtractor(self.driver)
        
        # Extract all data
        data = {
            'gym_info': gym_extractor.extract(),
            'vault_section': vault_extractor.extract(),
            'gym_description': description_extractor.extract(),
            'membership': membership_extractor.extract(),
            'manager_section': manager_extractor.extract(),
            'three_day_pass': pass_extractor.extract()
        }
        
        # Validate and re-extract if needed
        if not DataValidator.validate_extracted_data(data, location_name):
            self.driver.refresh()
            time.sleep(5)
            WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            self.driver_manager.wait_for_dynamic_content(location_name)
            membership_extractor = MembershipExtractor(self.driver)
            data['membership'] = membership_extractor.extract()
        
        # Write to markdown
        self.markdown_writer.write_markdown(data, url)


def main():
    """Main entry point for the scraper."""
    scraper = Fit19Scraper()
    scraper.scrape_all_locations()


if __name__ == "__main__":
    main()
