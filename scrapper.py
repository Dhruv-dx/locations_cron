import os
import time
from datetime import datetime
from pathlib import Path
from firecrawl import FirecrawlApp
from openai import OpenAI
from dotenv import load_dotenv
from tqdm import tqdm

# Load environment variables
load_dotenv()

# Initialize clients
firecrawl = FirecrawlApp(api_key=os.getenv("FIRECRAWL_API_KEY"))
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# URLs to scrape - add more URLs here as needed
URLS_TO_SCRAPE = [
    "https://www.fitathletic.com/choose-your-plan/?club=30180",
    "https://www.fitathletic.com/choose-your-plan/?club=30184",
    "https://www.fitathletic.com/choose-your-plan/?club=30183"
]

# Club ID to name mapping
CLUB_MAPPING = {
    "30180": "east-village",
    "30183": "little-italy", 
    "30184": "mission-beach"
}

def scrape_url_with_firecrawl(url):
    """Scrape a single URL using Firecrawl."""
    try:
        print(f"Scraping: {url}")
        
        # Try with minimal parameters first
        result = firecrawl.scrape(url=url)
        
        print(f"Debug - Result type: {type(result)}")
        
        # Handle Document object (Pydantic model)
        if result:
            try:
                # Try to access markdown content directly from the Document object
                if hasattr(result, 'markdown') and result.markdown:
                    content = result.markdown
                    print(f"Found content in 'markdown' attribute ({len(content)} characters)")
                    return content
                elif hasattr(result, 'content') and result.content:
                    content = result.content
                    print(f"Found content in 'content' attribute ({len(content)} characters)")
                    return content
                else:
                    # If the object has a dict method, convert to dict
                    if hasattr(result, 'dict'):
                        result_dict = result.dict()
                        print(f"Document attributes: {list(result_dict.keys())}")
                        
                        if 'markdown' in result_dict and result_dict['markdown']:
                            content = result_dict['markdown']
                            print(f"Found content in dict 'markdown' key ({len(content)} characters)")
                            return content
                        elif 'content' in result_dict and result_dict['content']:
                            content = result_dict['content']
                            print(f"Found content in dict 'content' key ({len(content)} characters)")
                            return content
                        else:
                            print(f"Available attributes in Document: {list(result_dict.keys())}")
                            # Print sample of each attribute
                            for key, value in list(result_dict.items())[:5]:
                                print(f"  {key}: {type(value)} - {str(value)[:100] if isinstance(value, str) else str(value)}")
                    else:
                        # Try to access common attributes
                        attrs = [attr for attr in dir(result) if not attr.startswith('_')]
                        print(f"Available attributes: {attrs[:10]}")
                        
                return None
                        
            except Exception as attr_error:
                print(f"Error accessing Document attributes: {str(attr_error)}")
                return None
        else:
            print(f"Warning: No result returned from Firecrawl")
            return None
            
    except Exception as e:
        print(f"Error scraping {url}: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def clean_markdown(content, url):
    """Clean and restructure raw markdown content using GPT-4."""
    
    # Extract club name from URL for heading
    club_name = "location"
    if 'club=' in url:
        club_id = url.split('club=')[1].split('&')[0]
        club_name = CLUB_MAPPING.get(club_id, f"club_{club_id}")
    
    prompt = f"""
    Extract ONLY membership plans and pricing from this content ({url}).
    
    Start with the heading: # {club_name}-membership-plans
    
    For each plan, include the club name in uppercase in the plan heading like: ## PLAN NAME AT {club_name.upper().replace('-', ' ')}

    **INCLUDE ONLY:**
    - Membership plan names (format each plan heading as "## {club_name} PLAN NAME")
    - Plan prices 
    - Plan duration (monthly/annual)
    - Enrollment fees (CONDITIONAL: Include enrollment fee line ONLY IF a specific dollar amount is clearly stated like "$0", "$25", "$50" etc. If no enrollment fee is mentioned or if it's unclear, DO NOT include any enrollment fee line at all)
    - Membership signup URLs and links related to purchasing plans

    **EXCLUDE EVERYTHING ELSE:**
    - Navigation, footers, general website links
    - Contact info, addresses, hours
    - Social media, careers, events
    - Amenities, classes, services
    - Any non-pricing/non-membership content

    **CRITICAL RULES:**
    1. NEVER write "Enrollment Fee: Not specified" or "Enrollment Fee: Not mentioned" or any similar text
    2. If enrollment fee is not clearly stated with a dollar amount, completely skip the enrollment fee line
    3. Only include enrollment fee if you see something like "Enrollment Fee: $0" or "Enrollment Fee: $25" etc.
    4. When in doubt about enrollment fee, don't include it at all

    **EXAMPLE OUTPUT FORMAT:**
    
    # {club_name}-membership-plans
    
    ## 10 DAY MEMBERSHIP AT {club_name.upper().replace('-', ' ')}
    - **Price:** $170
    - **Duration:** 10 days
    - **Signup URL:** [link]
    
    ## ALL CLUB MEMBERSHIP AT {club_name.upper().replace('-', ' ')}
    - **Price:** $200
    - **Duration:** Monthly
    - **Enrollment Fee:** $0
    - **Signup URL:** [link]

    Format as clean markdown. Only show what exists, nothing more.

    ### Source Content:
    {content}

    ### Membership Plans & Pricing Only:
    """

    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",  # Using GPT-4o-mini model
            messages=[
                {"role": "system", "content": "You are a markdown cleaning and restructuring expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            max_tokens=8192
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Error cleaning content for {url}: {str(e)}")
        return None

def save_raw_markdown(content, url, output_dir):
    """Save raw markdown content to a file."""
    # Extract club ID and get club name
    if 'club=' in url:
        club_id = url.split('club=')[1].split('&')[0]
        club_name = CLUB_MAPPING.get(club_id, f"club_{club_id}")
        filename = f"fitathletic_{club_name}_pricing_raw.md"
    else:
        filename = f"fitathletic_location_raw.md"
    
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return filepath

def save_cleaned_markdown(content, url, output_dir):
    """Save cleaned markdown content to a file."""
    # Extract club ID and get club name
    if 'club=' in url:
        club_id = url.split('club=')[1].split('&')[0]
        club_name = CLUB_MAPPING.get(club_id, f"club_{club_id}")
        filename = f"fitathletic_{club_name}_pricing.md"
    else:
        filename = f"fitathletic_location_pricing.md"
    
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return filepath

def process_url(url, output_dir):
    """Process a single URL: scrape, clean, and save."""
    # Step 1: Scrape the URL
    raw_content = scrape_url_with_firecrawl(url)
    
    if not raw_content:
        print(f"Failed to scrape {url}")
        return False
    
    # Step 3: Clean the content
    print(f"Cleaning content for: {url}")
    cleaned_content = clean_markdown(raw_content, url)
    
    if not cleaned_content:
        print(f"Failed to clean content for {url}")
        return False
    
    # Step 4: Save cleaned content
    cleaned_file = save_cleaned_markdown(cleaned_content, url, output_dir)
    print(f"Cleaned content saved to: {cleaned_file}")
    
    # Rate limit to avoid overwhelming APIs
    time.sleep(2)
    
    return True

def main():
    """Main function that coordinates the scraping and cleaning workflow."""
    
    # Check for required API keys
    if not os.getenv("FIRECRAWL_API_KEY"):
        print("Error: FIRECRAWL_API_KEY not found in environment variables")
        return
    
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not found in environment variables")
        return
    
    # Create output directory with today's date
    current_date = datetime.now().strftime("%d-%m-%y")
    output_dir = f"fitAthletic_location_{current_date}" 
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"Created output directory: {output_dir}")
    print(f"URLs to scrape: {len(URLS_TO_SCRAPE)}")
    print("=" * 50)
    
    successful_scrapes = 0
    failed_scrapes = 0
    
    # Process each URL
    for i, url in enumerate(tqdm(URLS_TO_SCRAPE, desc="Processing URLs"), 1):
        print(f"\nProcessing URL {i}/{len(URLS_TO_SCRAPE)}: {url}")
        
        if process_url(url, output_dir):
            successful_scrapes += 1
            print(f"[SUCCESS] Successfully processed {url}")
        else:
            failed_scrapes += 1
            print(f"[FAILED] Failed to process {url}")
    
    print("=" * 50)
    print(f"Workflow complete!")
    print(f"Successful: {successful_scrapes}")
    print(f"Failed: {failed_scrapes}")
    print(f"Output directory: {output_dir}")
    
    return output_dir

if __name__ == "__main__":
    output_dir = main()
    if output_dir:
        print(f"\nAll scraped and cleaned data is available in: {output_dir}")