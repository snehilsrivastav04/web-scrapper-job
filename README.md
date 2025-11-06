# Universal Job Scraper

A powerful and flexible web scraper that can extract job listings from multiple job portals including:
- LinkedIn Jobs
- Naukri.com
- Indeed
- Monster
- Apna.co
- Shine.com
- TimesJobs
- Glassdoor
- Any other job website (using generic extraction)

## Features

- **Multi-Site Support**: Works with major job portals and can adapt to any job listing page
- **Smart Extraction**: Uses site-specific configurations for better accuracy
- **Fallback Mechanism**: Generic extraction for unsupported websites
- **Data Cleaning**: Normalizes and validates extracted data
- **Duplicate Detection**: Removes duplicate job listings
- **CSV Export**: Save results in CSV format for further analysis
- **User-Friendly CLI**: Interactive command-line interface

## Installation

1. Clone the repository:
```bash
git clone https://github.com/snehilsrivastav04/web-scrapper-job.git
cd web-scrapper-job
```

2. Install required packages:
```bash
pip install -r requirements.txt
```

## Usage

Run the script:
```bash
python main.py
```

The script will:
1. Ask you to either enter a custom URL or use sample URLs
2. Scrape job listings from the provided URLs
3. Display results in a formatted way
4. Option to save results to CSV

### URL Format Examples

✅ Correct URLs:
- LinkedIn: `https://www.linkedin.com/jobs/search/?keywords=python`
- Naukri: `https://www.naukri.com/python-jobs`
- Indeed: `https://www.indeed.co.in/jobs?q=developer`
- Apna: `https://apna.co/jobs`
- Shine: `https://www.shine.com/job-search/python-jobs`

❌ Incorrect (will not work):
- `https://www.linkedin.com/`
- `https://www.linkedin.com/jobs/`
- `https://www.naukri.com/`

## Features by Website

| Website | Job Title | Company | Location | Date Posted | Apply Link |
|---------|-----------|----------|-----------|-------------|------------|
| LinkedIn | ✅ | ✅ | ✅ | ✅ | ✅ |
| Naukri | ✅ | ✅ | ✅ | ✅ | ✅ |
| Indeed | ✅ | ✅ | ✅ | ✅ | ✅ |
| Monster | ✅ | ✅ | ✅ | ✅ | ✅ |
| Apna | ✅ | ✅ | ✅ | ✅ | ✅ |
| Shine | ✅ | ✅ | ✅ | ✅ | ✅ |
| TimesJobs | ✅ | ✅ | ✅ | ✅ | ✅ |
| Glassdoor | ✅ | ✅ | ✅ | ✅ | ✅ |

## Contributing

Pull requests are welcome! Feel free to contribute to improve the scraper.