# app/services/email_reader.py
import imaplib
from email import message_from_bytes
from email.message import Message as EmailMessage
from email.header import decode_header
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class EmailReader:
    def __init__(self, host: str, port: int, user: str, password: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.mail = None
    
    def connect(self) -> bool:
        try:
            self.mail = imaplib.IMAP4_SSL(self.host, self.port)
            self.mail.login(self.user, self.password)
            logger.info(f"Connected to {self.host}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False
    
    def disconnect(self):
        if self.mail:
            try:
                self.mail.close()
                self.mail.logout()
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")
    
    def fetch_emails(self, folder: str = "INBOX", limit: int = 10) -> List[Dict]:
        """Fetch unread emails"""
        if not self.mail:
            if not self.connect():
                return []
        
        try:
            self.mail.select(folder)
            status, messages = self.mail.search(None, "UNSEEN")
            
            if status != "OK":
                return []
            
            email_ids = messages[0].split()
            email_ids = list(reversed(email_ids))[:limit]
            
            emails = []
            for email_id in email_ids:
                status, msg_data = self.mail.fetch(email_id, "(RFC822)")
                if status != "OK":
                    continue
                
                msg = message_from_bytes(msg_data[0][1])
                
                email_data = {
                    "id": email_id.decode(),
                    "subject": self._decode_header(msg["Subject"]),
                    "sender": self._decode_header(msg["From"]),
                    "date": msg["Date"] or "",
                    "body": self._get_body(msg)
                }
                
                emails.append(email_data)
            
            return emails
            
        except Exception as e:
            logger.error(f"Error fetching emails: {e}")
            return []
    
    def _decode_header(self, header: Optional[str]) -> str:
        if not header:
            return ""
        decoded_parts = decode_header(header)
        result = ""
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                result += part.decode(encoding or 'utf-8', errors='ignore')
            else:
                result += part
        return result
    
    def _get_body(self, msg: EmailMessage) -> str:
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    try:
                        return part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except:
                        continue
        else:
            try:
                return msg.get_payload(decode=True).decode('utf-8', errors='ignore')
            except:
                pass
        return ""
    
    def mark_as_read(self, email_id: str):
        try:
            self.mail.store(email_id, '+FLAGS', '\\Seen')
            return True
        except:
            return False