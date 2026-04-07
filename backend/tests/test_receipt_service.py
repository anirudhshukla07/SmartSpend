"""
Tests for receipt service with LLM-powered parsing.

Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6
"""

import pytest
from unittest.mock import patch, MagicMock
from app.services.receipt_service import (
    process_receipt_data,
    _calculate_confidence_score,
    _parse_date,
    _parse_time,
    _create_fallback_response
)


class TestReceiptService:
    """Test suite for receipt service"""
    
    def test_calculate_confidence_score_all_fields(self):
        """Test confidence score calculation with all fields present"""
        data = {
            "merchant": "Starbucks",
            "amount": 15.50,
            "date": "2024-01-15",
            "category": "Food",
            "payment_mode": "card",
            "line_items": [{"name": "Coffee", "quantity": 1, "price": 15.50}],
            "tax": 1.50,
            "subtotal": 14.00
        }
        
        score = _calculate_confidence_score(data, "sample text")
        assert score == 1.0  # All fields present = 100%
    
    def test_calculate_confidence_score_partial_fields(self):
        """Test confidence score calculation with partial fields"""
        data = {
            "merchant": "Starbucks",
            "amount": 15.50,
            "date": "2024-01-15"
        }
        
        score = _calculate_confidence_score(data, "sample text")
        assert score == 0.60  # merchant (0.20) + amount (0.25) + date (0.15)
    
    def test_calculate_confidence_score_minimal_fields(self):
        """Test confidence score calculation with minimal fields"""
        data = {
            "merchant": "Starbucks",
            "amount": 15.50
        }
        
        score = _calculate_confidence_score(data, "sample text")
        assert score == 0.45  # merchant (0.20) + amount (0.25)
    
    def test_calculate_confidence_score_no_fields(self):
        """Test confidence score calculation with no fields"""
        data = {}
        
        score = _calculate_confidence_score(data, "sample text")
        assert score == 0.0
    
    def test_parse_date_iso_format(self):
        """Test date parsing with ISO format"""
        result = _parse_date("2024-01-15")
        assert result == "2024-01-15"
    
    def test_parse_date_slash_format(self):
        """Test date parsing with slash format"""
        result = _parse_date("15/01/2024")
        assert result == "2024-01-15"
    
    def test_parse_date_invalid(self):
        """Test date parsing with invalid format"""
        result = _parse_date("invalid date")
        assert result is None
    
    def test_parse_date_none(self):
        """Test date parsing with None"""
        result = _parse_date(None)
        assert result is None
    
    def test_parse_time_24h_format(self):
        """Test time parsing with 24-hour format"""
        result = _parse_time("14:30:00")
        assert result == "14:30:00"
    
    def test_parse_time_12h_format(self):
        """Test time parsing with 12-hour format"""
        result = _parse_time("02:30 PM")
        assert result == "14:30:00"
    
    def test_parse_time_invalid(self):
        """Test time parsing with invalid format"""
        result = _parse_time("invalid time")
        assert result is None
    
    def test_parse_time_none(self):
        """Test time parsing with None"""
        result = _parse_time(None)
        assert result is None
    
    def test_create_fallback_response(self):
        """Test fallback response creation"""
        result = _create_fallback_response("sample text")
        
        assert result["merchant"] is None
        assert result["amount"] is None
        assert result["expense_date"] is None
        assert result["category"] is None
        assert result["payment_mode"] is None
        assert result["line_items"] is None
        assert result["tax_amount"] is None
        assert result["subtotal"] is None
        assert result["time_of_day"] is None
        assert result["confidence_score"] == 0.0
    
    @patch('app.services.receipt_service.llm_service')
    def test_process_receipt_data_success(self, mock_llm_service):
        """Test successful receipt processing with LLM"""
        # Mock LLM response
        mock_llm_service.generate_structured_output.return_value = (
            {
                "merchant": "Starbucks",
                "amount": 15.50,
                "date": "2024-01-15",
                "category": "Food",
                "payment_mode": "card",
                "line_items": [{"name": "Coffee", "quantity": 1, "price": 15.50}],
                "tax": 1.50,
                "subtotal": 14.00,
                "time": "14:30:00"
            },
            None  # No error
        )
        
        raw_text = "STARBUCKS\nCoffee $15.50\nTotal: $15.50\n01/15/2024 2:30 PM"
        result = process_receipt_data(raw_text)
        
        assert result["merchant"] == "Starbucks"
        assert result["amount"] == 15.50
        assert result["expense_date"] == "2024-01-15"
        assert result["category"] == "Food"
        assert result["payment_mode"] == "card"
        assert result["line_items"] is not None
        assert result["tax_amount"] == 1.50
        assert result["subtotal"] == 14.00
        assert result["time_of_day"] == "14:30:00"
        assert result["confidence_score"] == 1.0
    
    @patch('app.services.receipt_service.llm_service')
    def test_process_receipt_data_partial_extraction(self, mock_llm_service):
        """Test receipt processing with partial data extraction"""
        # Mock LLM response with partial data
        mock_llm_service.generate_structured_output.return_value = (
            {
                "merchant": "Starbucks",
                "amount": 15.50,
                "date": None,
                "category": "Food",
                "payment_mode": None,
                "line_items": None,
                "tax": None,
                "subtotal": None,
                "time": None
            },
            "Warning: Some fields could not be extracted"
        )
        
        raw_text = "STARBUCKS\nTotal: $15.50"
        result = process_receipt_data(raw_text)
        
        assert result["merchant"] == "Starbucks"
        assert result["amount"] == 15.50
        assert result["category"] == "Food"
        assert result["confidence_score"] < 1.0  # Should be less than 1.0 due to missing fields
    
    @patch('app.services.receipt_service.llm_service')
    def test_process_receipt_data_llm_failure(self, mock_llm_service):
        """Test receipt processing when LLM fails"""
        # Mock LLM failure
        mock_llm_service.generate_structured_output.return_value = (
            None,
            "LLM service error"
        )
        
        raw_text = "STARBUCKS\nTotal: $15.50"
        result = process_receipt_data(raw_text)
        
        # Should return fallback response
        assert result["merchant"] is None
        assert result["amount"] is None
        assert result["confidence_score"] == 0.0
    
    @patch('app.services.receipt_service.llm_service')
    def test_process_receipt_data_low_confidence(self, mock_llm_service):
        """Test receipt processing with low confidence (< 0.7)"""
        # Mock LLM response with minimal data
        mock_llm_service.generate_structured_output.return_value = (
            {
                "merchant": "Store",
                "amount": 10.00,
                "date": None,
                "category": None,
                "payment_mode": None,
                "line_items": None,
                "tax": None,
                "subtotal": None,
                "time": None
            },
            None
        )
        
        raw_text = "Store $10.00"
        result = process_receipt_data(raw_text)
        
        # Confidence should be low (merchant + amount = 0.45)
        assert result["confidence_score"] == 0.45
        assert result["confidence_score"] < 0.7  # Should trigger needs_review flag


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
