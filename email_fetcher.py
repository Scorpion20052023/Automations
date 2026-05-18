import imaplib
import email
from email.header import decode_header
import os
import re

def clean_text(text):
    if not text:
        return ""
    # Remove excessive newlines and spaces
    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'\n+', '\n', text)
    return text.strip()

def fetch_applications(username, password, subject_filter, imap_server="imap.gmail.com", download_dir="temp_resumes"):
    print(f"Connecting to {imap_server}...")
    try:
        mail = imaplib.IMAP4_SSL(imap_server)
        mail.login(username, password)
    except Exception as e:
        print(f"Failed to connect or login: {e}")
        return []

    mail.select("inbox")
    
    # Search for UNREAD emails with the specific subject
    # Note: IMAP search is picky. We use SUBJECT "..."
    status, messages = mail.search(None, f'(UNREAD SUBJECT "{subject_filter}")')
    
    if status != "OK" or not messages[0]:
        print(f"No unread emails found matching subject: '{subject_filter}'")
        mail.logout()
        return []

    email_ids = messages[0].split()
    print(f"Found {len(email_ids)} unread applications.")
    
    if not os.path.exists(download_dir):
        os.makedirs(download_dir)

    applications = []

    for e_id in email_ids:
        status, msg_data = mail.fetch(e_id, '(RFC822)')
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                
                # Get subject
                subject, encoding = decode_header(msg["Subject"])[0]
                if isinstance(subject, bytes):
                    try:
                        subject = subject.decode(encoding if encoding else "utf-8")
                    except:
                        subject = subject.decode("utf-8", errors="ignore")
                
                # Get sender
                from_ = msg.get("From", "")
                
                print(f"Processing email from: {from_} | Subject: {subject}")
                
                body = ""
                resume_path = None
                
                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        content_disposition = str(part.get("Content-Disposition"))
                        
                        try:
                            # Get body
                            if content_type == "text/plain" and "attachment" not in content_disposition:
                                body += part.get_payload(decode=True).decode()
                                
                            # Get attachment
                            if "attachment" in content_disposition:
                                filename = part.get_filename()
                                if filename:
                                    # Check if it's a PDF and has 'resume' or 'cv' in name
                                    fn_lower = filename.lower()
                                    if fn_lower.endswith(".pdf") and ("resume" in fn_lower or "cv" in fn_lower):
                                        filepath = os.path.join(download_dir, filename)
                                        with open(filepath, "wb") as f:
                                            f.write(part.get_payload(decode=True))
                                        resume_path = filepath
                                        print(f"  Downloaded resume: {filename}")
                        except Exception as e:
                            print(f"  Error parsing email part: {e}")
                else:
                    # Not multipart, just text
                    content_type = msg.get_content_type()
                    if content_type == "text/plain":
                        body = msg.get_payload(decode=True).decode()
                
                # Mark as read (optional, but good practice if processing is done)
                # Currently, IMAP fetch implicitly marks it as read.
                
                applications.append({
                    "email": from_,
                    "subject": subject,
                    "cover_letter": clean_text(body),
                    "resume_file": resume_path
                })
                
    mail.logout()
    return applications

if __name__ == "__main__":
    # Test stub
    pass
