import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
from datetime import datetime
import time
import urllib3
from urllib.parse import urljoin, urlparse
import json

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class UniversalJobScraper:
    """
    Universal job scraper that works on multiple job portals:
    - LinkedIn Jobs
    - Naukri.com
    - Indeed
    - Monster
    - Apna.co
    - Shine.com
    - TimesJobs
    - Glassdoor
    - Any other job website
    """
    
    def __init__(self):
        self.jobs_data = []
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
        # Website-specific configurations
        self.site_configs = {
            'linkedin.com': {
                'job_container': ['div.job-search-card', 'li.jobs-search-results__list-item', 'div.base-card'],
                'title': ['h3.base-search-card__title', 'a.job-card-list__title', 'h3'],
                'company': ['h4.base-search-card__subtitle', 'a.job-card-container__company-name', 'h4'],
                'location': ['span.job-search-card__location', 'li.job-card-container__metadata-item', 'span'],
                'date': ['time', 'time.job-search-card__listdate', 'span.job-search-card__listdate'],
                'link': 'a'
            },
            'naukri.com': {
                'job_container': ['article.jobTuple', 'div.srp-jobtuple-wrapper', 'div.jobTuple'],
                'title': ['a.title', 'a.jobTitle', 'h3.jobTitle'],
                'company': ['a.subTitle', 'a.comp-name', 'div.companyInfo'],
                'location': ['li.location', 'span.ellipsis.fleft.locWdth', 'li.ellipsis'],
                'date': ['span.date', 'span.jobTupleFooter span', 'div.footer span'],
                'link': 'a.title'
            },
            'indeed.com': {
                'job_container': ['div.job_seen_beacon', 'div.jobsearch-SerpJobCard', 'div.slider_container'],
                'title': ['h2.jobTitle', 'a.jobtitle', 'h2 span'],
                'company': ['span.companyName', 'span.company', 'div.companyName'],
                'location': ['div.companyLocation', 'span.location', 'div.location'],
                'date': ['span.date', 'span.jobCardShelfContainer div', 'div.date'],
                'link': 'h2.jobTitle a'
            },
            'apna.co': {
                'job_container': ['div.job-card', 'div[class*="job"]', 'article'],
                'title': ['h3', 'h2', 'div[class*="title"]'],
                'company': ['span[class*="company"]', 'div[class*="company"]', 'p[class*="company"]'],
                'location': ['span[class*="location"]', 'div[class*="location"]', 'p[class*="location"]'],
                'date': ['span[class*="date"]', 'span[class*="time"]', 'div[class*="date"]'],
                'link': 'a'
            },
            'shine.com': {
                'job_container': ['li.jobCard_job-card', 'div.job-card', 'ul.jobsList li'],
                'title': ['a.jobCard_pReplaceH2__xWmHg', 'h3', 'strong.jobCard_jobCard_title'],
                'company': ['div.jobCard_jobCard_cName', 'span.jobCard_subheadline', 'div.company'],
                'location': ['div.jobCard_location', 'span.location', 'div.location'],
                'date': ['span.jobCard_jobCard_listDate', 'span.date', 'span.posted'],
                'link': 'a'
            },
            'timesjobs.com': {
                'job_container': ['li.clearfix.job-bx', 'div.job-bx', 'li.job-listing'],
                'title': ['h2 a', 'a.job-title', 'h2'],
                'company': ['h3.joblist-comp-name', 'span.comp-name', 'h3'],
                'location': ['span.loc', 'label.location', 'span.location'],
                'date': ['span.sim-posted', 'span.posted', 'span.date'],
                'link': 'h2 a'
            },
            'monster.com': {
                'job_container': ['div.card-content', 'section.card-content', 'div.job-card'],
                'title': ['h2.title', 'a.title', 'h3'],
                'company': ['div.company', 'span.company', 'div.company-name'],
                'location': ['div.location', 'span.location', 'div.location span'],
                'date': ['time', 'span.date', 'div.meta-data span'],
                'link': 'h2 a'
            },
            'glassdoor.com': {
                'job_container': ['li.react-job-listing', 'div.jobCard', 'article'],
                'title': ['a.jobLink', 'div.jobTitle', 'h2'],
                'company': ['div.employerName', 'span.employer', 'div[class*="employer"]'],
                'location': ['div.location', 'span.location', 'div[class*="location"]'],
                'date': ['div.minor', 'span.minor', 'div.date'],
                'link': 'a.jobLink'
            }
        }
    
    def clean_text(self, text):
        """Clean and normalize text"""
        if text:
            cleaned = re.sub(r'\s+', ' ', text).strip()
            cleaned = cleaned.replace('\n', ' ').replace('\r', '')
            return cleaned
        return ""
    
    def make_absolute_url(self, base_url, relative_url):
        """Convert relative URL to absolute"""
        if not relative_url:
            return base_url
        if relative_url.startswith('http'):
            return relative_url
        return urljoin(base_url, relative_url)
    
    def detect_website(self, url):
        """Detect which job website is being scraped"""
        domain = urlparse(url).netloc.lower()
        
        for site_key in self.site_configs.keys():
            if site_key in domain:
                return site_key
        
        return 'generic'
    
    def extract_element_text(self, container, selectors):
        """Try multiple selectors to extract text"""
        if isinstance(selectors, str):
            selectors = [selectors]
        
        for selector in selectors:
            try:
                element = container.select_one(selector)
                if element:
                    text = self.clean_text(element.get_text())
                    if text:
                        return text
            except:
                continue
        
        return ""
    
    def extract_link(self, container, selector, base_url):
        """Extract and convert link to absolute URL"""
        try:
            if isinstance(selector, str):
                link_elem = container.select_one(selector)
            else:
                link_elem = container.find('a')
            
            if link_elem and link_elem.get('href'):
                return self.make_absolute_url(base_url, link_elem.get('href'))
        except:
            pass
        
        return base_url
    
    def extract_jobs_with_config(self, soup, base_url, config):
        """Extract jobs using site-specific configuration"""
        jobs = []
        
        # Try each container selector
        for container_selector in config['job_container']:
            containers = soup.select(container_selector)
            
            if containers:
                print(f"   Found {len(containers)} job containers with selector: {container_selector}")
                
                for container in containers[:50]:  # Limit to first 50
                    try:
                        job_data = {
                            'job_title': self.extract_element_text(container, config['title']),
                            'company': self.extract_element_text(container, config['company']),
                            'location': self.extract_element_text(container, config['location']),
                            'publish_date': self.extract_element_text(container, config['date']),
                            'job_link': self.extract_link(container, config['link'], base_url),
                            'source_website': base_url
                        }
                        
                        if self.is_valid_job(job_data):
                            jobs.append(job_data)
                    except Exception as e:
                        continue
                
                if jobs:
                    break  # Found jobs, stop trying other selectors
        
        return jobs
    
    def extract_jobs_generic(self, soup, base_url):
        """Generic extraction for any website"""
        jobs = []
        
        # Generic patterns for job listings
        generic_patterns = [
            '[class*="job"]',
            '[class*="card"]',
            '[id*="job"]',
            '[class*="listing"]',
            '[class*="vacancy"]',
            '[class*="position"]',
            'article',
            'li[class*="item"]',
            'div[class*="item"]'
        ]
        
        for pattern in generic_patterns:
            containers = soup.select(pattern)
            
            if len(containers) > 5:  # Likely a job listing
                print(f"   Trying generic pattern: {pattern} ({len(containers)} found)")
                
                for container in containers[:50]:
                    try:
                        # Try to find title
                        title = ""
                        for tag in ['h1', 'h2', 'h3', 'h4', 'a']:
                            elem = container.find(tag)
                            if elem:
                                title = self.clean_text(elem.get_text())
                                if len(title) > 10:
                                    break
                        
                        if not title:
                            continue
                        
                        # Try to find link
                        link_elem = container.find('a', href=True)
                        link = self.make_absolute_url(base_url, link_elem['href']) if link_elem else base_url
                        
                        # Extract other info
                        all_text = self.clean_text(container.get_text())
                        
                        job_data = {
                            'job_title': title,
                            'company': self.extract_company(all_text),
                            'location': self.extract_location(all_text),
                            'publish_date': self.extract_date(all_text),
                            'job_link': link,
                            'source_website': base_url
                        }
                        
                        if self.is_valid_job(job_data):
                            jobs.append(job_data)
                    except:
                        continue
                
                if jobs:
                    break
        
        return jobs
    
    def extract_company(self, text):
        """Try to extract company name from text"""
        # Common patterns
        patterns = [
            r'(?:at|@)\s+([A-Z][A-Za-z\s&]+(?:Ltd|Inc|Pvt|Limited|Corporation)?)',
            r'Company:\s*([A-Za-z\s&]+)',
            r'([A-Z][A-Za-z\s&]+(?:Ltd|Inc|Pvt|Limited|Corporation))'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return self.clean_text(match.group(1))
        
        return "Not specified"
    
    def extract_location(self, text):
        """Try to extract location from text"""
        # Indian cities and common location patterns
        cities = [
            'Mumbai', 'Delhi', 'Bangalore', 'Bengaluru', 'Hyderabad', 'Chennai',
            'Kolkata', 'Pune', 'Ahmedabad', 'Surat', 'Jaipur', 'Lucknow',
            'Kanpur', 'Nagpur', 'Indore', 'Thane', 'Bhopal', 'Visakhapatnam',
            'Pimpri', 'Patna', 'Vadodara', 'Ghaziabad', 'Ludhiana', 'Agra',
            'Noida', 'Gurugram', 'Gurgaon', 'Remote', 'Work from home'
        ]
        
        text_lower = text.lower()
        for city in cities:
            if city.lower() in text_lower:
                # Try to get surrounding context
                idx = text_lower.find(city.lower())
                return text[idx:idx+50].split('\n')[0].split(',')[0].strip()
        
        # Try regex patterns
        location_patterns = [
            r'Location:\s*([A-Za-z\s,]+)',
            r'(?:in|at)\s+([A-Z][a-z]+(?:,?\s+[A-Z][a-z]+)*)'
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text)
            if match:
                return self.clean_text(match.group(1))
        
        return "Multiple Locations"
    
    def extract_date(self, text):
        """Try to extract date from text"""
        date_patterns = [
            r'(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
            r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})',
            r'(\d+\s+(?:day|hour|minute|week|month)s?\s+ago)',
            r'(Today|Yesterday|Just now)'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return "Recently posted"
    
    def is_valid_job(self, job_data):
        """Validate if extracted data is a real job"""
        title = job_data.get('job_title', '').lower()
        link = job_data.get('job_link', '').lower()
        
        # Must have title
        if not title or len(title) < 5:
            return False
        
        # Skip navigation/footer elements - EXPANDED LIST
        invalid_keywords = [
            'sign in', 'log in', 'register', 'login', 'signup', 'sign up',
            'privacy', 'terms', 'cookie', 'policy', 'copyright',
            'all rights', 'contact us', 'about us', 'home',
            'search', 'filter', 'sort by', 'apply filter',
            'load more', 'show more', 'view all', 'see all',
            'subscribe', 'newsletter', 'follow us', 'social',
            'menu', 'navigation', 'footer', 'header',
            'linkedin is better', 'get it in the', 'microsoft store',
            'download', 'get the app', "don't have", 'open the app',
            'millions of jobs', 'post your job', 'join now', 'new to',
            'forgot password', 'reset password', 'user agreement',
            'connect with people', 'learn the skills', 'who is linkedin',
            'join your colleagues', 'classmates', 'friends on linkedin',
            'browse linkedin', 'business solutions', 'directories',
            'general', 'find a coworker', 'find a new job', 'find a course',
            'anyone looking to', 'navigate their professional',
            'practice interviews', 'interview coach', 'career advice',
            'resume builder', 'salary calculator', 'job alerts'
        ]
        
        if any(keyword in title for keyword in invalid_keywords):
            return False
        
        # Check for invalid URLs
        invalid_url_patterns = [
            '/signup', '/register', '/login', '/pub/dir',
            '/legal/', '/learning/', '/talent/', '/uas/',
            'microsoft', 'ms-windows-store', 'user-agreement',
            'request-password', 'talent-solutions', 'directory'
        ]
        
        if any(pattern in link for pattern in invalid_url_patterns):
            return False
        
        # Title should not be just the website name
        if title in ['linkedin', 'naukri', 'indeed', 'apna', 'monster', 'shine']:
            return False
        
        # Should look like a job title (not too long)
        if len(title) > 200:
            return False
        
        # Must contain some meaningful text
        if title.count(' ') < 1:  # At least 2 words
            return False
        
        return True
    
    def scrape_website(self, url, max_retries=3):
        """Main scraping function"""
        print(f"\n{'='*80}")
        print(f"🔍 Scraping: {url}")
        print(f"{'='*80}")
        
        for attempt in range(max_retries):
            try:
                # Detect website type
                site_type = self.detect_website(url)
                print(f"🌐 Detected website type: {site_type}")
                
                # Make request
                response = requests.get(
                    url,
                    headers=self.headers,
                    timeout=20,
                    verify=False,
                    allow_redirects=True
                )
                response.raise_for_status()
                
                print(f"✅ Page loaded successfully (Status: {response.status_code})")
                
                # Parse HTML
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Remove script and style elements
                for script in soup(["script", "style", "noscript"]):
                    script.decompose()
                
                jobs = []
                
                # Try site-specific extraction first
                if site_type in self.site_configs:
                    print(f"🎯 Using {site_type} configuration...")
                    jobs = self.extract_jobs_with_config(soup, url, self.site_configs[site_type])
                
                # Fallback to generic extraction
                if not jobs:
                    print("🔄 Using generic extraction method...")
                    jobs = self.extract_jobs_generic(soup, url)
                
                # Remove duplicates
                unique_jobs = []
                seen_titles = set()
                
                for job in jobs:
                    title_key = job['job_title'].lower()
                    if title_key not in seen_titles:
                        seen_titles.add(title_key)
                        unique_jobs.append(job)
                
                print(f"\n✅ Found {len(unique_jobs)} unique jobs")
                return unique_jobs
                
            except requests.exceptions.SSLError as e:
                print(f"⚠️  SSL Error (attempt {attempt + 1}/{max_retries})")
                if attempt == max_retries - 1:
                    print(f"❌ Failed after {max_retries} attempts: {e}")
                    return []
                time.sleep(2)
                
            except requests.exceptions.RequestException as e:
                print(f"❌ Network Error: {e}")
                return []
                
            except Exception as e:
                print(f"❌ Error: {e}")
                return []
        
        return []
    
    def save_to_csv(self, jobs, filename="jobs.csv"):
        """Save jobs to CSV"""
        if not jobs:
            print("❌ No jobs to save")
            return None
        
        try:
            df = pd.DataFrame(jobs)
            
            # Ensure columns exist
            required_columns = ['job_title', 'company', 'location', 'publish_date', 'job_link', 'source_website']
            for col in required_columns:
                if col not in df.columns:
                    df[col] = ""
            
            df = df[required_columns]
            
            # Remove duplicates
            df = df.drop_duplicates(subset=['job_title', 'company'])
            
            # Save
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            
            print(f"\n✅ Saved {len(df)} jobs to {filename}")
            return df
            
        except Exception as e:
            print(f"❌ Error saving CSV: {e}")
            return None
    
    def display_jobs(self, jobs, limit=10):
        """Display jobs in formatted way"""
        if not jobs:
            print("No jobs to display")
            return
        
        print(f"\n{'='*80}")
        print(f"📋 JOB LISTINGS (Showing {min(limit, len(jobs))} of {len(jobs)} jobs)")
        print(f"{'='*80}\n")
        
        for i, job in enumerate(jobs[:limit], 1):
            print(f"{i}. 💼 {job['job_title']}")
            print(f"   🏢 Company: {job.get('company', 'N/A')}")
            print(f"   📍 Location: {job.get('location', 'N/A')}")
            print(f"   📅 Posted: {job.get('publish_date', 'N/A')}")
            print(f"   🔗 Link: {job['job_link'][:80]}...")
            print(f"   {'-'*76}")


def scrape_multiple_websites():
    """Scrape jobs from multiple websites"""
    scraper = UniversalJobScraper()
    
    print("="*80)
    print("🚀 UNIVERSAL JOB SCRAPER")
    print("="*80)
    print("\n⚠️  IMPORTANT: Use JOB SEARCH or LISTING pages, NOT homepages!")
    print("\n✅ CORRECT URL Examples:")
    print("  • LinkedIn: https://www.linkedin.com/jobs/search/?keywords=python")
    print("  • Naukri:   https://www.naukri.com/python-jobs")
    print("  • Indeed:   https://www.indeed.co.in/jobs?q=developer")
    print("  • Apna:     https://apna.co/jobs")
    print("  • Shine:    https://www.shine.com/job-search/python-jobs")
    print("\n❌ INCORRECT (will not work):")
    print("  • https://www.linkedin.com/")
    print("  • https://www.linkedin.com/jobs/")
    print("  • https://www.naukri.com/")
    
    # Quick start option
    print("\n" + "="*80)
    print("QUICK START OPTIONS:")
    print("="*80)
    print("1. Enter custom URL")
    print("2. Use sample URLs (Python Developer jobs)")
    
    choice = input("\nChoose option (1 or 2): ").strip()
    
    sample_urls = []
    if choice == '2':
        sample_urls = [
            "https://www.naukri.com/python-developer-jobs",
            "https://www.indeed.co.in/jobs?q=python+developer",
            "https://apna.co/jobs"
        ]
        print("\n✅ Will scrape these sample URLs:")
        for url in sample_urls:
            print(f"   • {url}")
        
        confirm = input("\nProceed? (yes/no): ").strip().lower()
        if confirm not in ['yes', 'y']:
            sample_urls = []
    
    all_jobs = []
    
    # Scrape sample URLs
    for url in sample_urls:
        jobs = scraper.scrape_website(url)
        if jobs:
            all_jobs.extend(jobs)
            scraper.display_jobs(jobs, limit=3)
            print(f"✅ Total jobs collected so far: {len(all_jobs)}")
            print("⏳ Waiting 3 seconds...")
            time.sleep(3)
    
    # Manual URL entry
    while True:
        print("\n" + "="*80)
        url = input("\n🌐 Enter job search URL (or 'done' to finish): ").strip()
        
        if url.lower() in ['done', 'exit', 'quit', '']:
            break
        
        # Validate URL
        if not url.startswith('http'):
            url = 'https://' + url
        
        # Warn if it's a homepage
        parsed = urlparse(url)
        if parsed.path in ['/', '', '/jobs/', '/jobs']:
            print("\n⚠️  WARNING: This looks like a homepage, not a job search page!")
            print("💡 For best results, use URLs like:")
            print("   • https://www.naukri.com/python-jobs (NOT https://www.naukri.com/)")
            print("   • https://www.linkedin.com/jobs/search/?keywords=python")
            
            cont = input("\nTry anyway? (yes/no): ").strip().lower()
            if cont not in ['yes', 'y']:
                continue
        
        jobs = scraper.scrape_website(url)
        
        if jobs:
            all_jobs.extend(jobs)
            scraper.display_jobs(jobs, limit=5)
            
            print(f"\n✅ Total jobs collected so far: {len(all_jobs)}")
            
            # Ask if user wants to continue
            cont = input("\n🔄 Scrape another website? (yes/no): ").strip().lower()
            if cont not in ['yes', 'y']:
                break
            
            # Be polite - add delay
            print("⏳ Waiting 3 seconds...")
            time.sleep(3)
        else:
            print("\n❌ No jobs found!")
            print("\n💡 Common issues:")
            print("   1. You used the homepage instead of job search page")
            print("   2. The website requires login (try logged-out accessible pages)")
            print("   3. The website uses JavaScript (this scraper works on static HTML)")
            print("\n💡 Try these working examples:")
            print("   • https://www.naukri.com/remote-jobs")
            print("   • https://www.indeed.co.in/jobs?q=software+engineer")
            
            retry = input("\nWould you like to try another URL? (yes/no): ").strip().lower()
            if retry not in ['yes', 'y']:
                break
    
    return scraper, all_jobs


def main():
    """Main function"""
    scraper, all_jobs = scrape_multiple_websites()
    
    if all_jobs:
        print(f"\n{'='*80}")
        print(f"📊 SCRAPING COMPLETE")
        print(f"{'='*80}")
        print(f"Total jobs collected: {len(all_jobs)}")
        
        # Display all jobs
        scraper.display_jobs(all_jobs, limit=10)
        
        # Save to CSV
        print("\n" + "="*80)
        save = input("\n💾 Save all jobs to CSV? (yes/no): ").strip().lower()
        
        if save in ['yes', 'y']:
            filename = input("Enter filename (default: all_jobs.csv): ").strip()
            if not filename:
                filename = "all_jobs.csv"
            elif not filename.endswith('.csv'):
                filename += '.csv'
            
            df = scraper.save_to_csv(all_jobs, filename)
            
            if df is not None:
                print("\n📊 Data Preview:")
                print(df[['job_title', 'company', 'location']].head(10).to_string(index=False))
                
                print(f"\n✅ Complete! Your jobs are saved in {filename}")
    else:
        print("\n❌ No jobs were collected.")
        print("\n💡 Tips for better results:")
        print("   1. Use direct links to job listing pages")
        print("   2. Examples:")
        print("      • https://www.naukri.com/python-jobs")
        print("      • https://www.linkedin.com/jobs/search/?keywords=developer")
        print("      • https://www.indeed.co.in/jobs?q=software+engineer")
        print("      • https://apna.co/jobs")


if __name__ == "__main__":
    # Check dependencies
    try:
        import requests
        from bs4 import BeautifulSoup
        import pandas as pd
        import urllib3
    except ImportError as e:
        print("❌ Required packages not installed!")
        print("📦 Install using:")
        print("   pip install requests beautifulsoup4 pandas lxml urllib3")
        print(f"\nMissing: {e}")
        exit(1)
    
    main()