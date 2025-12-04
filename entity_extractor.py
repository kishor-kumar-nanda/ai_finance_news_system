"""
Entity Extractor using spaCy NER + custom patterns
Extracts: companies, sectors, regulators, people, events
"""

import spacy
from spacy.matcher import Matcher
from typing import List, Dict, Tuple
import logging
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sector mapping for Indian market
SECTOR_KEYWORDS = {
    "Banking": ["bank", "banking", "nbfc", "financial services"],
    "IT": ["it", "software", "tech", "technology", "tcs", "infosys", "wipro"],
    "Auto": ["auto", "automobile", "car", "vehicle", "maruti", "tata motors"],
    "Pharma": ["pharma", "pharmaceutical", "drug", "medicine", "cipla", "sun pharma"],
    "Energy": ["energy", "power", "oil", "gas", "reliance", "ongc"],
    "FMCG": ["fmcg", "consumer goods", "hul", "itc", "nestle"],
    "Telecom": ["telecom", "telco", "airtel", "jio"],
    "Metals": ["metal", "steel", "mining", "tata steel"],
    "Real Estate": ["real estate", "property", "construction", "dlf"]
}

# Indian regulators
REGULATORS = {
    "RBI": ["rbi", "reserve bank", "central bank"],
    "SEBI": ["sebi", "market regulator",  "securities board"],
    "IRDAI": ["irdai", "insurance regulator"],
    "TRAI": ["trai", "telecom regulator"]
}

class EntityExtractor:
    """Extract entities using spaCy NER + custom patterns"""
    
    def __init__(self):
        try:
            self.nlp = spacy.load(Config.SPACY_MODEL)
            logger.info(f"Loaded spaCy model: {Config.SPACY_MODEL}")
        except Exception as e:
            logger.error(f"Failed to load spaCy model: {e}")
            raise
        
        # Initialize matcher for custom patterns
        self.matcher = Matcher(self.nlp.vocab)
        self._add_custom_patterns()
    
    def _add_custom_patterns(self):
        """Add custom patterns for stock tickers and special entities"""
        # Pattern for stock tickers (e.g., RELIANCE.NS, TCS.NS)
        ticker_pattern = [
            {"LIKE_NUM": False, "IS_UPPER": True, "LENGTH": {">=": 2}},
            {"TEXT": "."},
            {"TEXT": {"IN": ["NS", "BO"]}}
        ]
        self.matcher.add("STOCK_TICKER", [ticker_pattern])
        
        # Pattern for "Ltd", "Limited", "Inc" companies
        company_pattern = [
            {"POS": "PROPN", "OP": "+"},
            {"LOWER": {"IN": ["ltd", "limited", "inc", "corporation", "corp"]}}
        ]
        self.matcher.add("COMPANY", [company_pattern])
    
    def extract_entities(self, text: str) -> Dict[str, List[Dict]]:
        """
        Extract all entities from text
        
        Returns:
            {
                "companies": [...],
                "sectors": [...],
                "regulators": [...],
                "people": [...],
                "events": [...]
            }
        """
        doc = self.nlp(text)
        
        entities = {
            "companies": [],
            "sectors": [],
            "regulators": [],
            "people": [],
            "events": []
        }
        
        # Extract using spaCy NER
        for ent in doc.ents:
            if ent.label_ == "ORG":
                # Could be company or regulator
                entity_text = ent.text
                confidence = 0.9  # spaCy confidence
                
                # Check if it's a regulator
                is_regulator = False
                for reg_name, keywords in REGULATORS.items():
                    if any(kw in entity_text.lower() for kw in keywords):
                        entities["regulators"].append({
                            "type": "regulator",
                            "name": reg_name,
                            "confidence": 1.0
                        })
                        is_regulator = True
                        break
                
                if not is_regulator and not any(entity_text == c['name'] for c in entities["companies"]):
                    entities["companies"].append({
                        "type": "company",
                        "name": entity_text,
                        "confidence": confidence
                    })
            
            elif ent.label_ == "PERSON":
                if not any(ent.text == p['name'] for p in entities["people"]):
                    entities["people"].append({
                        "type": "person",
                        "name": ent.text,
                        "confidence": 0.9
                    })
            
            elif ent.label_ == "EVENT":
                if not any(ent.text == e['name'] for e in entities["events"]):
                    entities["events"].append({
                        "type": "event",
                        "name": ent.text,
                        "confidence": 0.8
                    })
        
        # Extract custom patterns (stock tickers, etc.)
        matches = self.matcher(doc)
        for match_id, start, end in matches:
            span = doc[start:end]
            pattern_name = self.nlp.vocab.strings[match_id]
            
            if pattern_name == "STOCK_TICKER":
                # Found a stock ticker
                ticker = span.text
                if not any(c.get('ticker') == ticker for c in entities["companies"]):
                    entities["companies"].append({
                        "type": "company",
                        "name": ticker,
                        "ticker": ticker,
                        "confidence": 1.0
                    })
            
            elif pattern_name == "COMPANY":
                company_name = span.text
                if not any(company_name == c['name'] for c in entities["companies"]):
                    entities["companies"].append({
                        "type": "company",
                        "name": company_name,
                        "confidence": 0.95
                    })
        
        # Extract sectors based on keywords
        text_lower = text.lower()
        for sector, keywords in SECTOR_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    if not any(sector == s['name'] for s in entities["sectors"]):
                        # Calculate confidence based on frequency
                        frequency = text_lower.count(keyword)
                        confidence = min(0.7 + (frequency * 0.1), 1.0)
                        entities["sectors"].append({
                            "type": "sector",
                            "name": sector,
                            "confidence": confidence
                        })
                    break
        
        # Deduplicate and sort by confidence
        for key in entities:
            entities[key] = self._deduplicate_entities(entities[key])
        
        return entities
    
    def _deduplicate_entities(self, entity_list: List[Dict]) -> List[Dict]:
        """Remove duplicate entities, keeping highest confidence"""
        seen = {}
        for entity in entity_list:
            name = entity['name']
            if name not in seen or entity['confidence'] > seen[name]['confidence']:
                seen[name] = entity
        
        # Sort by confidence descending
        return sorted(seen.values(), key=lambda x: x['confidence'], reverse=True)
    
    def extract_company_and_sector(self, text: str) -> Tuple[List[str], List[str]]:
        """
        Extract just companies and sectors (for backward compatibility)
        Returns: (companies, sectors)
        """
        entities = self.extract_entities(text)
        companies = [e['name'] for e in entities['companies']]
        sectors = [e['name'] for e in entities['sectors']]
        return companies, sectors

# ============================================================================
# Singleton instance
# ============================================================================

_entity_extractor = None

def get_entity_extractor() -> EntityExtractor:
    """Get or create entity extractor singleton"""
    global _entity_extractor
    if _entity_extractor is None:
        _entity_extractor = EntityExtractor()
    return _entity_extractor
