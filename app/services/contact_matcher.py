import re
from typing import List, Tuple, Optional
from difflib import SequenceMatcher
from app.models.schemas import ContactResponse

class ContactMatcher:
    """
    Intelligent Contact Matching Engine.
    
    Parses transaction narrations, UPI descriptions, and payment remarks:
    - Extracts person names from patterns like 'Paid to <Name>', 'UPI/CR/<ref>/<Name>', 'To: <Name>'
    - Matches against existing contact names, phone numbers, and UPI IDs
    - Computes a confidence score (0.0 to 1.0)
    """

    # Common UPI/banking narration prefixes and noise words
    UPI_CLEANUP_PATTERNS = [
        r'(?i)^upi[-/]',
        r'(?i)^imps[-/]',
        r'(?i)^neft[-/]',
        r'(?i)^rtgs[-/]',
        r'(?i)^pos[-/]',
        r'(?i)^to\s+',
        r'(?i)^paid\s+to\s+',
        r'(?i)^from\s+',
        r'(?i)^received\s+from\s+',
        r'(?i)^transfer\s+to\s+',
        r'(?i)^p2a[-/]',
        r'(?i)^p2m[-/]',
        r'(?i)@okhdfcbank|@okaxis|@oksbi|@okicici|@paytm|@upi|@ybl|@ibl',
    ]

    @classmethod
    def clean_narration(cls, text: str) -> str:
        """Strip transaction code prefixes and domain suffixes to isolate the person's name or id."""
        cleaned = text.strip()
        for pat in cls.UPI_CLEANUP_PATTERNS:
            cleaned = re.sub(pat, ' ', cleaned).strip()
        # Remove consecutive numbers and special characters
        cleaned = re.sub(r'[/\\_:\-]+', ' ', cleaned)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        return cleaned

    @classmethod
    def match_contact(
        cls,
        description: str,
        contacts: List[ContactResponse]
    ) -> Tuple[Optional[str], Optional[str], float]:
        """
        Attempt to match a transaction description to a contact.
        
        Returns:
            Tuple of (matched_contact_id, suggested_name, confidence_score)
        """
        if not description or not contacts:
            return (None, None, 0.0)

        desc_lower = description.lower()
        cleaned_name = cls.clean_narration(description)

        best_contact_id: Optional[str] = None
        best_name: Optional[str] = None
        highest_score = 0.0

        for contact in contacts:
            c_name = contact.name.lower()
            
            # 1. Exact UPI ID match (Highest confidence 0.98)
            if contact.upi_id and contact.upi_id.lower() in desc_lower:
                return (contact.id, contact.name, 0.98)

            # 2. Check Aliases (Alternate UPI IDs, nicknames, phone numbers)
            if hasattr(contact, "aliases") and contact.aliases:
                for alias in contact.aliases:
                    a_clean = alias.strip().lower()
                    if a_clean and a_clean in desc_lower:
                        return (contact.id, contact.name, 0.96)

            # 3. Phone number match (High confidence 0.95)
            if contact.phone:
                phone_digits = re.sub(r'\D', '', contact.phone)
                if len(phone_digits) >= 10 and phone_digits[-10:] in re.sub(r'\D', '', description):
                    return (contact.id, contact.name, 0.95)

            # 3. Exact full name match in text (Confidence 0.90)
            if c_name in desc_lower:
                score = 0.90
                if score > highest_score:
                    highest_score = score
                    best_contact_id = contact.id
                    best_name = contact.name

            # 4. Fuzzy sequence match between cleaned narration and contact name
            ratio = SequenceMatcher(None, c_name, cleaned_name.lower()).ratio()
            if ratio >= 0.75 and ratio > highest_score:
                highest_score = ratio
                best_contact_id = contact.id
                best_name = contact.name

        if highest_score >= 0.70:
            return (best_contact_id, best_name, round(highest_score, 2))
        elif cleaned_name and len(cleaned_name) >= 3:
            # Suggest the cleaned name even if no existing contact matched
            return (None, cleaned_name.title(), 0.40)
        else:
            return (None, None, 0.0)
