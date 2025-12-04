"""
Stock Impact Analyzer
Maps news entities to impacted stocks with confidence scores
"""

from typing import List, Dict, Optional
import logging
from entity_extractor import get_entity_extractor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Company to Stock Mapping (Extended from test.py)
COMPANY_TICKER_MAP = {
    "reliance": ("RELIANCE.NS", "Reliance Industries"),
    "reliance industries": ("RELIANCE.NS", "Reliance Industries"),
    "tcs": ("TCS.NS", "Tata Consultancy Services"),
    "tata consultancy services": ("TCS.NS", "Tata Consultancy Services"),
    "infosys": ("INFY.NS", "Infosys"),
    "wipro": ("WIPRO.NS", "Wipro"),
    "hdfc bank": ("HDFCBANK.NS", "HDFC Bank"),
    "icici bank": ("ICICIBANK.NS", "ICICI Bank"),
    "sbi": ("SBIN.NS", "State Bank of India"),
    "state bank of india": ("SBIN.NS", "State Bank of India"),
    "bharti airtel": ("BHARTIARTL.NS", "Bharti Airtel"),
    "airtel": ("BHARTIARTL.NS", "Bharti Airtel"),
    "adani": ("ADANIENT.NS", "Adani Enterprises"),
    "adani enterprises": ("ADANIENT.NS", "Adani Enterprises"),
    "adani ports": ("ADANIPORTS.NS", "Adani Ports"),
    "bajaj finance": ("BAJFINANCE.NS", "Bajaj Finance"),
    "maruti suzuki": ("MARUTI.NS", "Maruti Suzuki"),
    "maruti": ("MARUTI.NS", "Maruti Suzuki"),
    "asian paints": ("ASIANPAINT.NS", "Asian Paints"),
    "titan": ("TITAN.NS", "Titan Company"),
    "ultratech cement": ("ULTRACEMCO.NS", "UltraTech Cement"),
    "nestle": ("NESTLEIND.NS", "Nestle India"),
    "hul": ("HINDUNILVR.NS", "Hindustan Unilever"),
    "hindustan unilever": ("HINDUNILVR.NS", "Hindustan Unilever"),
    "itc": ("ITC.NS", "ITC Limited"),
    "larsen & toubro": ("LT.NS", "Larsen & Toubro"),
    "l&t": ("LT.NS", "Larsen & Toubro"),
    "sun pharma": ("SUNPHARMA.NS", "Sun Pharma"),
    "dr reddy": ("DRREDDY.NS", "Dr Reddy's Laboratories"),
    "cipla": ("CIPLA.NS", "Cipla"),
}

# Sector to Representative Stocks
SECTOR_STOCKS = {
    "Banking": [
        ("HDFCBANK.NS", "HDFC Bank", 0.75),
        ("ICICIBANK.NS", "ICICI Bank", 0.70),
        ("SBIN.NS", "State Bank of India", 0.70)
    ],
    "IT": [
        ("TCS.NS", "TCS", 0.75),
        ("INFY.NS", "Infosys", 0.75),
        ("WIPRO.NS", "Wipro", 0.65)
    ],
    "Auto": [
        ("MARUTI.NS", "Maruti Suzuki", 0.75),
        ("TATAMOTORS.NS", "Tata Motors", 0.70)
    ],
    "Pharma": [
        ("SUNPHARMA.NS", "Sun Pharma", 0.70),
        ("DRREDDY.NS", "Dr Reddy's", 0.70),
        ("CIPLA.NS", "Cipla", 0.70)
    ],
    "Energy": [
        ("RELIANCE.NS", "Reliance Industries", 0.75),
        ("ONGC.NS", "ONGC", 0.70)
    ],
    "FMCG": [
        ("HINDUNILVR.NS", "Hindustan Unilever", 0.75),
        ("ITC.NS", "ITC", 0.70),
        ("NESTLEIND.NS", "Nestle India", 0.70)
    ],
    "Telecom": [
        ("BHARTIARTL.NS", "Bharti Airtel", 0.80),
        ("IDEA.NS", "Vodafone Idea", 0.65)
    ],
}

class StockImpactAnalyzer:
    """Analyze news impact on stocks with confidence scoring"""
    
    def __init__(self):
        self.entity_extractor = get_entity_extractor()
    
    def analyze_impact(self, article_content: str, article_title: str = "") -> List[Dict]:
        """
        Analyze stock impact from article
        
        Returns: List of impacted stocks with confidence scores
        """
        # Extract entities
        text = f"{article_title} {article_content}"
        entities = self.entity_extractor.extract_entities(text)
        
        impacts = []
        
        # Process direct company mentions
        for company_entity in entities.get('companies', []):
            impact = self._process_company_mention(company_entity, article_content)
            if impact:
                impacts.append(impact)
        
        # Process sector-wide impacts
        for sector_entity in entities.get('sectors', []):
            sector_impacts = self._process_sector_mention(sector_entity, article_content)
            impacts.extend(sector_impacts)
        
        # Process regulatory impacts
        for regulator_entity in entities.get('regulators', []):
            regulatory_impacts = self._process_regulator_mention(regulator_entity, entities.get('sectors', []))
            impacts.extend(regulatory_impacts)
        
        # Deduplicate by stock symbol
        impacts = self._deduplicate_impacts(impacts)
        
        return impacts
    
    def _process_company_mention(self, company_entity: Dict, content: str) -> Optional[Dict]:
        """
        Process direct company mention
        Confidence: 1.0 for direct mentions
        """
        company_name = company_entity['name'].lower()
        
        # Check if we have a ticker mapping
        if company_name in COMPANY_TICKER_MAP:
            symbol, full_name = COMPANY_TICKER_MAP[company_name]
            return {
                "symbol": symbol,
                "company_name": full_name,
                "confidence": 1.0,  # Direct mention = 100% confidence
                "impact_type": "direct",
                "reasoning": f"Direct mention of {full_name} in article"
            }
        
        # Check if it's already a ticker
        if ".NS" in company_name or ".BO" in company_name:
            return {
                "symbol": company_name.upper(),
                "company_name": company_entity['name'],
                "confidence": 1.0,
                "impact_type": "direct",
                "reasoning": "Stock ticker directly mentioned"
            }
        
        # Unknown company
        return None
    
    def _process_sector_mention(self, sector_entity: Dict, content: str) -> List[Dict]:
        """
        Process sector mention
        Confidence: 0.6-0.8 for sector-wide impacts
        """
        sector = sector_entity['name']
        impacts = []
        
        if sector in SECTOR_STOCKS:
            for symbol, company_name, base_confidence in SECTOR_STOCKS[sector]:
                # Adjust confidence based on sector entity confidence
                adjusted_confidence = base_confidence * sector_entity['confidence']
                
                impacts.append({
                    "symbol": symbol,
                    "company_name": company_name,
                    "confidence": round(adjusted_confidence, 2),
                    "impact_type": "sector",
                    "reasoning": f"Sector-wide impact on {sector} affecting {company_name}"
                })
        
        return impacts
    
    def _process_regulator_mention(self, regulator_entity: Dict, sectors: List[Dict]) -> List[Dict]:
        """
        Process regulatory mention
        Confidence: 0.4-0.7 for regulatory impacts
        """
        regulator = regulator_entity['name']
        impacts = []
        
        # Map regulators to affected sectors
        regulator_sectors = {
            "RBI": ["Banking"],
            "SEBI": ["Banking", "IT", "Auto", "Pharma", "Energy", "FMCG"],  # Broad market impact
            "IRDAI": [],  # Insurance (no stocks in our mapping)
            "TRAI": ["Telecom"]
        }
        
        affected_sectors = regulator_sectors.get(regulator, [])
        
        # If specific sectors are mentioned, use those
        if sectors:
            mentioned_sectors = [s['name'] for s in sectors]
            affected_sectors = [s for s in affected_sectors if s in mentioned_sectors]
        
        for sector in affected_sectors:
            if sector in SECTOR_STOCKS:
                for symbol, company_name, _ in SECTOR_STOCKS[sector]:
                    # Regulatory impacts have lower confidence (0.5-0.7)
                    confidence = 0.6 * regulator_entity['confidence']
                    
                    impacts.append({
                        "symbol": symbol,
                        "company_name": company_name,
                        "confidence": round(confidence, 2),
                        "impact_type": "regulatory",
                        "reasoning": f"{regulator} policy impact on {sector} sector affecting {company_name}"
                    })
        
        return impacts
    
    def _deduplicate_impacts(self, impacts: List[Dict]) -> List[Dict]:
        """
        Deduplicate impacts by symbol, keeping highest confidence
        """
        seen = {}
        for impact in impacts:
            symbol = impact['symbol']
            if symbol not in seen or impact['confidence'] > seen[symbol]['confidence']:
                seen[symbol] = impact
        
        # Sort by confidence descending
        return sorted(seen.values(), key=lambda x: x['confidence'], reverse=True)

# ============================================================================
# Singleton instance
# ============================================================================

_stock_impact_analyzer = None

def get_stock_impact_analyzer() -> StockImpactAnalyzer:
    """Get or create stock impact analyzer singleton"""
    global _stock_impact_analyzer
    if _stock_impact_analyzer is None:
        _stock_impact_analyzer = StockImpactAnalyzer()
    return _stock_impact_analyzer
