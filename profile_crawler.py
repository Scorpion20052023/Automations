import requests
import re

def extract_github_username(url):
    # E.g., https://github.com/username
    match = re.search(r'github\.com/([^/]+)', url)
    if match:
        return match.group(1)
    return None

def crawl_github(url):
    username = extract_github_username(url)
    if not username:
        return "Could not extract GitHub username from URL."
        
    print(f"Crawling GitHub profile for: {username}")
    
    # We use the public GitHub API. Unauthenticated requests are rate-limited to 60/hr.
    api_url = f"https://api.github.com/users/{username}/repos"
    try:
        # Sort by updated, get up to 5 repos
        response = requests.get(api_url, params={"sort": "updated", "per_page": 5}, timeout=10)
        
        if response.status_code == 200:
            repos = response.json()
            if not repos:
                return f"GitHub profile '{username}' has no public repositories."
                
            repo_summary = f"Top {len(repos)} recent public repositories for {username}:\n"
            for r in repos:
                name = r.get("name", "Unknown")
                desc = r.get("description") or "No description"
                lang = r.get("language") or "N/A"
                stars = r.get("stargazers_count", 0)
                repo_summary += f"- {name} ({lang}, {stars} stars): {desc}\n"
                
            return repo_summary
        elif response.status_code == 403:
            return "GitHub API rate limit exceeded. Cannot fetch profile details."
        elif response.status_code == 404:
            return f"GitHub profile '{username}' not found."
        else:
            return f"Failed to fetch GitHub profile. Status: {response.status_code}"
    except Exception as e:
        print(f"Error crawling GitHub: {e}")
        return "Error occurred while fetching GitHub profile."

if __name__ == "__main__":
    pass
