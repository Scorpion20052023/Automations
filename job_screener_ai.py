import json
import os
import sys
import getpass

from email_fetcher import fetch_applications
from resume_parser import process_resume
from profile_crawler import crawl_github

try:
    from google import genai
    from google.genai import types
except ImportError:
    print("Please install the new Google GenAI SDK: pip install google-genai")
    sys.exit(1)

def main():
    # Setup Gemini API key
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable not set.")
        print("Please set it using: set GEMINI_API_KEY=your_api_key")
        sys.exit(1)

    client = genai.Client(api_key=api_key)

    # 1. Load the system prompt
    prompt_file = "job_screener_prompt.md"
    if not os.path.exists(prompt_file):
        print(f"ERROR: Could not find {prompt_file}")
        sys.exit(1)
        
    with open(prompt_file, "r", encoding="utf-8") as f:
        system_instruction = f.read()

    # 2. Load the Job Configuration
    data_file = "sample_data.json"
    if not os.path.exists(data_file):
        print(f"ERROR: Could not find {data_file}")
        sys.exit(1)

    with open(data_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("\n--- AI Job Screener V2 ---")
    print("This tool will fetch unread job applications from your email.")
    
    # 3. Gather Email Credentials
    email_user = input("Enter your email address: ")
    email_pass = getpass.getpass("Enter your App Password: ")
    subject_filter = input("Enter the exact email subject to search for (e.g., Application for Backend Engineer): ")
    
    print("\n[1/4] Fetching emails...")
    raw_apps = fetch_applications(email_user, email_pass, subject_filter)
    
    if not raw_apps:
        print("No applications found. Exiting.")
        sys.exit(0)

    # 4. Process Applications
    print("\n[2/4] Parsing resumes and crawling profiles...")
    processed_applicants = []
    
    for idx, app in enumerate(raw_apps):
        print(f"\nProcessing Applicant {idx+1}: {app['email']}")
        
        resume_text = ""
        github_data = "No GitHub profile provided."
        
        if app['resume_file']:
            resume_text, gh_urls, _ = process_resume(app['resume_file'])
            
            if gh_urls:
                # Just take the first github URL found for simplicity
                print(f"  Found GitHub URL: {gh_urls[0]}")
                github_data = crawl_github(gh_urls[0])
            else:
                print("  No GitHub URL found in resume.")
        else:
            print("  No valid resume PDF attached.")

        # Assemble the data required by the LLM
        # Note: We provide the raw text and let the LLM extract the specific fields
        # like 'years_of_experience', 'technical_skills_list', etc., as per our prompt.
        # We need to adapt the prompt/input slightly to let the LLM do the extraction from raw text.
        
        applicant_record = {
            "email_address": app['email'],
            "cover_letter_text": app['cover_letter'],
            "resume_raw_text": resume_text,
            "github_profile_data": github_data
        }
        processed_applicants.append(applicant_record)

    # 5. Format the input for the LLM
    print("\n[3/4] Preparing data for the AI...")
    
    # We add an instruction override to the user message to tell it to extract info from the raw text
    user_message = f"""
SCREENING_CONFIG:
{json.dumps(data.get("SCREENING_CONFIG", {}), indent=2)}

JOB_REQUIREMENTS:
{json.dumps(data.get("JOB_REQUIREMENTS", {}), indent=2)}

APPLICANTS:
{json.dumps(processed_applicants, indent=2)}

INSTRUCTION: 
For each applicant in the APPLICANTS list, extract their name, skills, experience, and education from the 'resume_raw_text' before scoring them. Consider 'github_profile_data' as part of their technical skills/projects assessment to see if it is lucrative for the company.
Screen these applicants.
"""

    print("\n[4/4] Sending data to Gemini AI. Please wait...")
    
    try:
        response = client.models.generate_content(
            model="gemini-1.5-pro",
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction
            )
        )
        print("\n" + "="*70)
        print("AI SCREENING REPORT")
        print("="*70 + "\n")
        print(response.text)
        
        # Save output to a file as well
        with open("screening_report_output.txt", "w", encoding="utf-8") as f:
            f.write(response.text)
        print("\nReport saved to 'screening_report_output.txt'.")
            
    except Exception as e:
        print(f"Error during API call: {e}")

if __name__ == "__main__":
    main()
