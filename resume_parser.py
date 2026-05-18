from pypdf import PdfReader
import re

def extract_text_from_pdf(pdf_path):
    try:
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {e}")
        return ""

def find_urls(text):
    # Basic Regex to find URLs
    url_pattern = re.compile(r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&//=]*)')
    urls = url_pattern.findall(text)
    
    github_urls = []
    linkedin_urls = []
    
    for url in urls:
        if "github.com" in url.lower():
            github_urls.append(url)
        elif "linkedin.com" in url.lower():
            linkedin_urls.append(url)
            
    # Deduplicate
    return list(set(github_urls)), list(set(linkedin_urls))

def process_resume(pdf_path):
    if not pdf_path:
        return "", [], []
        
    print(f"Parsing resume: {pdf_path}")
    text = extract_text_from_pdf(pdf_path)
    github_urls, linkedin_urls = find_urls(text)
    
    # Also clean the text a bit
    text = re.sub(r'\n+', '\n', text).strip()
    
    return text, github_urls, linkedin_urls

if __name__ == "__main__":
    pass
