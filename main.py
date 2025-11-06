import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
from datetime import datetime
import time
import urllib3

# Disable SSL warnings when verify=False is used
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class IBPSJobScraper:
    """
    Specialized scraper for IBPS (Institute of Banking Personnel Selection) job listings
    Scrapes from official IBPS website: www.ibps.in
    """
    
    def __init__(self):
        self.base_url = "https://www.ibps.in"
        self.recruitment_url = "https://www.ibps.in/index.php/recruitment/"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        }
        self.jobs_data = []
    
    def clean_text(self, text):
        """Clean and normalize text"""
        if text:
            # Remove extra whitespace
            cleaned = re.sub(r'\s+', ' ', text).strip()
            # Remove special characters that might cause issues
            cleaned = cleaned.replace('\n', ' ').replace('\r', '')
            return cleaned
        return ""
    
    def extract_date(self, text):
        """Extract and standardize dates from various formats"""
        if not text:
            return ""
        
        # Common date patterns in IBPS listings
        date_patterns = [
            r'(\d{1,2}[-/]\w+[-/]\d{2,4})',  # 30-Oct-25, 01-Nov-2025
            r'(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',  # 30-10-25, 01-11-2025
            r'(\w+ \d{1,2}, \d{4})',  # October 30, 2025
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        
        return self.clean_text(text)
    
    def scrape_recruitment_page(self):
        """
        Scrape the main IBPS recruitment page
        Returns list of job dictionaries
        """
        print(f"\n🔍 Scraping IBPS Recruitment Page...")
        print(f"URL: {self.recruitment_url}")
        
        try:
            # Disable SSL verification to handle certificate issues
            response = requests.get(
                self.recruitment_url, 
                headers=self.headers, 
                timeout=15,
                verify=False  # Disable SSL verification
            )
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Method 1: Look for table-based listings (common in IBPS)
            jobs = self.extract_from_tables(soup)
            
            # Method 2: Look for list-based listings
            if not jobs:
                jobs = self.extract_from_lists(soup)
            
            # Method 3: Generic extraction for divs/sections
            if not jobs:
                jobs = self.extract_generic(soup)
            
            self.jobs_data = jobs
            
            if jobs:
                print(f"✅ Successfully scraped {len(jobs)} job listings")
            else:
                print("⚠️  No jobs found. The website structure may have changed.")
                print("💡 Tip: Try scraping the homepage or checking for new URLs")
            
            return jobs
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Network Error: {e}")
            return []
        except Exception as e:
            print(f"❌ Error during scraping: {e}")
            return []
    
    def extract_from_tables(self, soup):
        """Extract jobs from HTML tables"""
        jobs = []
        
        # Find all tables on the page
        tables = soup.find_all('table')
        
        for table in tables:
            rows = table.find_all('tr')
            
            for row in rows:
                cells = row.find_all(['td', 'th'])
                
                # Skip header rows or rows with too few cells
                if len(cells) < 2:
                    continue
                
                # Extract data from cells
                job_data = {}
                cell_texts = [self.clean_text(cell.get_text()) for cell in cells]
                
                # Try to identify job title (usually in first or second cell)
                for i, text in enumerate(cell_texts):
                    if len(text) > 10 and not text.lower() in ['sl no', 'sr no', 's.no']:
                        # This looks like a job title
                        job_data['job_title'] = text
                        
                        # Look for dates in other cells
                        for j, cell_text in enumerate(cell_texts):
                            if re.search(r'\d{1,2}[-/]\w+[-/]\d{2,4}', cell_text):
                                job_data['publish_date'] = self.extract_date(cell_text)
                                break
                        
                        # Try to find link
                        link = row.find('a')
                        if link and link.get('href'):
                            href = link.get('href')
                            if href.startswith('http'):
                                job_data['job_link'] = href
                            else:
                                job_data['job_link'] = self.base_url + href if not href.startswith('/') else self.base_url + href
                        
                        # Location - usually mentioned in title or separate cell
                        job_data['location'] = self.extract_location(cell_texts)
                        
                        if not job_data.get('job_link'):
                            job_data['job_link'] = self.recruitment_url
                        
                        job_data['source_website'] = self.base_url
                        
                        if self.is_valid_job(job_data):
                            jobs.append(job_data)
                        break
        
        return jobs
    
    def extract_from_lists(self, soup):
        """Extract jobs from list elements"""
        jobs = []
        
        # Look for unordered/ordered lists
        lists = soup.find_all(['ul', 'ol'])
        
        for lst in lists:
            items = lst.find_all('li')
            
            for item in items:
                text = self.clean_text(item.get_text())
                
                # Skip short items
                if len(text) < 15:
                    continue
                
                job_data = {
                    'job_title': text[:200],  # Limit title length
                    'location': self.extract_location([text]),
                    'publish_date': self.extract_date(text),
                    'source_website': self.base_url
                }
                
                # Find link
                link = item.find('a')
                if link and link.get('href'):
                    href = link.get('href')
                    if href.startswith('http'):
                        job_data['job_link'] = href
                    else:
                        job_data['job_link'] = self.base_url + href if not href.startswith('/') else self.base_url + href
                else:
                    job_data['job_link'] = self.recruitment_url
                
                if self.is_valid_job(job_data):
                    jobs.append(job_data)
        
        return jobs
    
    def extract_generic(self, soup):
        """Generic extraction from divs/sections"""
        jobs = []
        
        # Look for common job-related containers
        containers = soup.find_all(['div', 'section', 'article'], 
                                   class_=re.compile(r'job|career|recruitment|post|vacancy', re.I))
        
        for container in containers:
            text = self.clean_text(container.get_text())
            
            if len(text) < 20:
                continue
            
            # Look for job indicators
            if any(keyword in text.lower() for keyword in ['recruitment', 'notification', 'vacancy', 'post']):
                job_data = {
                    'job_title': text[:200],
                    'location': self.extract_location([text]),
                    'publish_date': self.extract_date(text),
                    'source_website': self.base_url
                }
                
                # Find link
                link = container.find('a')
                if link and link.get('href'):
                    href = link.get('href')
                    if href.startswith('http'):
                        job_data['job_link'] = href
                    else:
                        job_data['job_link'] = self.base_url + href if not href.startswith('/') else self.base_url + href
                else:
                    job_data['job_link'] = self.recruitment_url
                
                if self.is_valid_job(job_data):
                    jobs.append(job_data)
        
        return jobs
    
    def extract_location(self, texts):
        """Try to extract location from text"""
        location_keywords = [
            'mumbai', 'delhi', 'bangalore', 'bengaluru', 'chennai', 'kolkata',
            'hyderabad', 'pune', 'ahmedabad', 'all india', 'pan india', 'nationwide',
            'multiple locations', 'various locations'
        ]
        
        for text in texts:
            text_lower = text.lower()
            for keyword in location_keywords:
                if keyword in text_lower:
                    # Extract surrounding context
                    idx = text_lower.find(keyword)
                    return text[max(0, idx-10):min(len(text), idx+50)]
        
        return "Multiple Locations"
    
    def is_valid_job(self, job_data):
        """Validate job data"""
        title = job_data.get('job_title', '').lower()
        
        # Must have a title
        if not title or len(title) < 10:
            return False
        
        # Skip common non-job text
        invalid_keywords = [
            'click here', 'more info', 'details', 'download', 'home',
            'about us', 'contact', 'privacy', 'terms', 'copyright',
            'javascript', 'cookie', 'browser', 'menu'
        ]
        
        if any(keyword in title for keyword in invalid_keywords):
            return False
        
        # Should have job-related keywords
        valid_keywords = [
            'recruitment', 'officer', 'clerk', 'manager', 'assistant',
            'probationary', 'specialist', 'post', 'vacancy', 'crp',
            'exam', 'notification', 'various posts'
        ]
        
        if not any(keyword in title for keyword in valid_keywords):
            return False
        
        return True
    
    def save_to_csv(self, filename="ibps_jobs.csv"):
        """Save scraped jobs to CSV"""
        if not self.jobs_data:
            print("❌ No data to save")
            return None
        
        try:
            df = pd.DataFrame(self.jobs_data)
            
            # Ensure all required columns exist
            required_columns = ['job_title', 'location', 'publish_date', 'job_link', 'source_website']
            for col in required_columns:
                if col not in df.columns:
                    df[col] = ""
            
            # Reorder columns
            df = df[required_columns]
            
            # Remove duplicates
            df = df.drop_duplicates(subset=['job_title', 'job_link'])
            
            # Save to CSV
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            
            print(f"\n✅ Data saved to {filename}")
            print(f"📊 Total jobs saved: {len(df)}")
            
            return df
            
        except Exception as e:
            print(f"❌ Error saving to CSV: {e}")
            return None
    
    def display_results(self):
        """Display scraped results in a formatted way"""
        if not self.jobs_data:
            print("No jobs to display")
            return
        
        print("\n" + "="*80)
        print(f"📋 IBPS JOB LISTINGS ({len(self.jobs_data)} jobs found)")
        print("="*80)
        
        for i, job in enumerate(self.jobs_data, 1):
            print(f"\n{i}. {job.get('job_title', 'N/A')}")
            print(f"   📍 Location: {job.get('location', 'N/A')}")
            print(f"   📅 Posted: {job.get('publish_date', 'N/A')}")
            print(f"   🔗 Link: {job.get('job_link', 'N/A')}")
            print("-" * 80)


def main():
    """Main function to run the scraper"""
    print("="*80)
    print("🏦 IBPS JOB SCRAPER")
    print("Institute of Banking Personnel Selection - Official Website")
    print("="*80)
    
    # Create scraper instance
    scraper = IBPSJobScraper()
    
    # Try different URLs
    urls_to_try = [
        ("Recruitment Page", scraper.recruitment_url),
        ("Homepage", scraper.base_url),
        ("Alternative Recruitment", f"{scraper.base_url}/recruitment")
    ]
    
    jobs = []
    for name, url in urls_to_try:
        print(f"\n🔄 Trying {name}...")
        scraper.recruitment_url = url
        jobs = scraper.scrape_recruitment_page()
        if jobs:
            print(f"✅ Success! Found jobs on {name}")
            break
    
    if jobs:
        # Display results
        scraper.display_results()
        
        # Ask user if they want to save
        print("\n" + "="*80)
        save = input("💾 Save results to CSV? (yes/no): ").strip().lower()
        
        if save in ['yes', 'y']:
            filename = input("Enter filename (default: ibps_jobs.csv): ").strip()
            if not filename:
                filename = "ibps_jobs.csv"
            elif not filename.endswith('.csv'):
                filename += '.csv'
            
            df = scraper.save_to_csv(filename)
            
            if df is not None:
                print("\n📊 Preview of saved data:")
                print(df.head().to_string(index=False))
    else:
        print("\n⚠️  No jobs found on any of the tried URLs!")
        print("\n💡 Alternative approach:")
        print("   1. Visit https://www.ibps.in manually in your browser")
        print("   2. Find the exact URL of the current recruitment/jobs page")
        print("   3. Run the script with custom URL option")
        print("\n Would you like to try a custom URL? (yes/no): ", end="")
        
        try_custom = input().strip().lower()
        if try_custom in ['yes', 'y']:
            custom_url = input("Enter the URL: ").strip()
            if custom_url:
                scraper.recruitment_url = custom_url
                jobs = scraper.scrape_recruitment_page()
                if jobs:
                    scraper.display_results()
                    save = input("\n💾 Save results to CSV? (yes/no): ").strip().lower()
                    if save in ['yes', 'y']:
                        df = scraper.save_to_csv("ibps_jobs.csv")
                        if df is not None:
                            print("\n📊 Preview:")
                            print(df.head().to_string(index=False))


if __name__ == "__main__":
    # Check required packages
    try:
        import requests
        from bs4 import BeautifulSoup
        import pandas as pd
        import urllib3
    except ImportError as e:
        print("❌ Required packages not installed!")
        print("📦 Install them using:")
        print("   pip install requests beautifulsoup4 pandas lxml urllib3")
        print(f"\nMissing: {e}")
        exit(1)
    
    main()
