"""
Document Categorization Module
Categorizes documents based on content analysis
"""

import re
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class DocumentCategorizer:
    """Categorize documents based on content patterns"""
    
    # Define common document categories with keywords and patterns
    CATEGORIES = {
        'Invoice': {
            'keywords': ['invoice', 'bill', 'payment', 'amount due', 'subtotal', 'total', 
                        'invoice number', 'invoice date', 'due date', 'tax', 'vat', 'gst'],
            'patterns': [r'invoice\s*#?\d+', r'total\s*amount', r'payment\s*due', 
                        r'\$\s*\d+\.?\d*', r'amount\s*:\s*\$'],
            'description': 'Financial invoice or billing document'
        },
        'Legal Document': {
            'keywords': ['whereas', 'hereby', 'pursuant', 'jurisdiction', 'plaintiff', 
                        'defendant', 'court', 'litigation', 'statute', 'clause', 'party'],
            'patterns': [r'article\s+\d+', r'section\s+\d+', r'clause\s+\d+',
                        r'party\s+of\s+the\s+(first|second)', r'this\s+agreement'],
            'description': 'Legal contract, agreement, or court document'
        },
        'Contract': {
            'keywords': ['agreement', 'contract', 'terms', 'conditions', 'obligations',
                        'effective date', 'termination', 'renewal', 'signatory', 'witness'],
            'patterns': [r'this\s+agreement', r'terms\s+and\s+conditions', r'effective\s+date',
                        r'signed\s+on', r'parties\s+agree'],
            'description': 'Business or legal contract'
        },
        'Resume/CV': {
            'keywords': ['education', 'experience', 'skills', 'qualification', 'employment',
                        'university', 'degree', 'bachelor', 'master', 'phd', 'objective'],
            'patterns': [r'\d{4}\s*-\s*\d{4}', r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{4}',
                        r'email\s*:', r'phone\s*:'],
            'description': 'Curriculum vitae or resume'
        },
        'Letter': {
            'keywords': ['dear', 'sincerely', 'regards', 'yours', 'faithfully', 'respectfully',
                        'to whom it may concern'],
            'patterns': [r'dear\s+(mr|mrs|ms|dr|sir|madam)', r'(sincerely|regards),?\s*$',
                        r'date\s*:\s*\d'],
            'description': 'Formal or business letter'
        },
        'Report': {
            'keywords': ['executive summary', 'introduction', 'methodology', 'findings',
                        'conclusion', 'recommendations', 'analysis', 'data', 'results'],
            'patterns': [r'chapter\s+\d+', r'figure\s+\d+', r'table\s+\d+', r'appendix'],
            'description': 'Business or technical report'
        },
        'Receipt': {
            'keywords': ['receipt', 'purchased', 'transaction', 'merchant', 'card', 
                        'authorization', 'purchase date'],
            'patterns': [r'receipt\s*#?\d+', r'transaction\s*#?\d+', r'card\s*ending',
                        r'\d{2}/\d{2}/\d{4}'],
            'description': 'Purchase receipt or transaction record'
        },
        'Email': {
            'keywords': ['from:', 'to:', 'subject:', 'sent:', 'cc:', 'bcc:', 're:'],
            'patterns': [r'from\s*:\s*\S+@\S+', r'to\s*:\s*\S+@\S+', r'subject\s*:',
                        r'\S+@\S+\.\S+'],
            'description': 'Email correspondence'
        },
        'Academic Paper': {
            'keywords': ['abstract', 'introduction', 'methodology', 'literature review',
                        'hypothesis', 'research', 'bibliography', 'references', 'citation'],
            'patterns': [r'\[\d+\]', r'\(\d{4}\)', r'et\s+al\.', r'fig\.\s+\d+'],
            'description': 'Academic or research paper'
        },
        'General Information': {
            'keywords': [],
            'patterns': [],
            'description': 'General informational document without specific category'
        }
    }
    
    def __init__(self):
        """Initialize the document categorizer"""
        self.min_confidence = 0.1
        
    def categorize(self, text: str) -> List[Dict[str, any]]:
        """
        Categorize a document based on its text content
        
        Args:
            text: Document text content
            
        Returns:
            List of categories with confidence scores, sorted by confidence
        """
        if not text or not text.strip():
            return [{
                'category': 'Unknown',
                'confidence': 0.0,
                'description': 'Empty or invalid document'
            }]
        
        text_lower = text.lower()
        categories_scores = []
        
        for category_name, category_info in self.CATEGORIES.items():
            score = self._calculate_category_score(
                text_lower, 
                category_info['keywords'], 
                category_info['patterns']
            )
            
            if score > self.min_confidence or category_name == 'General Information':
                categories_scores.append({
                    'category': category_name,
                    'confidence': score,
                    'description': category_info['description']
                })
        
        # Sort by confidence (highest first)
        categories_scores.sort(key=lambda x: x['confidence'], reverse=True)
        
        # If no category matches well, return General Information
        if not categories_scores or categories_scores[0]['confidence'] < 0.3:
            if categories_scores and categories_scores[0]['category'] != 'General Information':
                # Add General Information if not already there
                categories_scores.append({
                    'category': 'General Information',
                    'confidence': 0.5,
                    'description': self.CATEGORIES['General Information']['description']
                })
                categories_scores.sort(key=lambda x: x['confidence'], reverse=True)
        
        return categories_scores
    
    def _calculate_category_score(self, text: str, keywords: List[str], 
                                  patterns: List[str]) -> float:
        """Calculate match score for a category"""
        score = 0.0
        total_possible = 0
        
        # Keyword matching (70% weight)
        if keywords:
            keyword_matches = sum(1 for kw in keywords if kw in text)
            keyword_score = (keyword_matches / len(keywords)) * 0.7
            score += keyword_score
            total_possible += 0.7
        
        # Pattern matching (30% weight)
        if patterns:
            pattern_matches = sum(1 for pattern in patterns if re.search(pattern, text, re.IGNORECASE))
            pattern_score = (pattern_matches / len(patterns)) * 0.3
            score += pattern_score
            total_possible += 0.3
        
        # Normalize score
        if total_possible > 0:
            score = score / total_possible
        
        return score
    
    def get_top_category(self, text: str) -> Dict[str, any]:
        """Get the most likely category for a document"""
        categories = self.categorize(text)
        return categories[0] if categories else {
            'category': 'Unknown',
            'confidence': 0.0,
            'description': 'Unable to categorize'
        }
