"""
Unit tests for LLM Service

Tests basic functionality of the LLM service including:
- Initialization
- Request logging
- Error handling
- Retry logic with exponential backoff
- Fallback responses
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from app.services.llm_service import LLMService


class TestLLMServiceInitialization:
    """Test LLM service initialization"""
    
    def test_init_without_api_key(self):
        """Test initialization without API key"""
        service = LLMService(api_key="")
        assert service.client is None
        assert service.api_key == ""
    
    def test_init_with_api_key(self):
        """Test initialization with API key"""
        service = LLMService(api_key="test-key")
        assert service.client is not None
        assert service.api_key == "test-key"
    
    def test_init_with_custom_model(self):
        """Test initialization with custom model"""
        service = LLMService(api_key="test-key", model="custom-model")
        assert service.model == "custom-model"
    
    def test_init_with_custom_timeout(self):
        """Test initialization with custom timeout"""
        service = LLMService(api_key="test-key", timeout=60)
        assert service.timeout == 60
    
    def test_init_with_custom_max_retries(self):
        """Test initialization with custom max retries"""
        service = LLMService(api_key="test-key", max_retries=5)
        assert service.max_retries == 5


class TestLLMServiceLogging:
    """Test LLM service logging functionality"""
    
    def test_log_request(self):
        """Test request logging"""
        service = LLMService(api_key="test-key")
        # Should not raise any exceptions
        service._log_request("Test prompt", "Test system message")
    
    def test_log_response(self):
        """Test response logging"""
        service = LLMService(api_key="test-key")
        # Should not raise any exceptions
        service._log_response("Test response", 1.5)
    
    def test_log_error(self):
        """Test error logging"""
        service = LLMService(api_key="test-key")
        # Should not raise any exceptions
        service._log_error(Exception("Test error"))


class TestLLMServiceRetryLogic:
    """Test LLM service retry logic and exponential backoff"""
    
    def test_calculate_backoff_delay(self):
        """Test exponential backoff calculation"""
        service = LLMService(api_key="test-key")
        assert service._calculate_backoff_delay(0) == 1  # 2^0 = 1
        assert service._calculate_backoff_delay(1) == 2  # 2^1 = 2
        assert service._calculate_backoff_delay(2) == 4  # 2^2 = 4
        assert service._calculate_backoff_delay(3) == 8  # 2^3 = 8
    
    def test_get_fallback_response(self):
        """Test fallback response generation"""
        service = LLMService(api_key="test-key")
        
        # Test different error types
        assert "too long" in service._get_fallback_response("timeout")
        assert "connecting" in service._get_fallback_response("api_error")
        assert "network" in service._get_fallback_response("network_error")
        assert "busy" in service._get_fallback_response("rate_limit")
        assert "unable" in service._get_fallback_response("default")
    
    @patch('app.services.llm_service.Groq')
    @patch('time.sleep')  # Mock sleep to speed up tests
    def test_retry_on_timeout(self, mock_sleep, mock_groq):
        """Test retry logic on timeout error"""
        # Mock the Groq client to timeout twice, then succeed
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = "Success response"
        
        mock_client.chat.completions.create.side_effect = [
            TimeoutError("Request timed out"),
            TimeoutError("Request timed out"),
            mock_completion
        ]
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key", max_retries=3)
        result = service.generate_completion("Test prompt")
        
        # Should succeed on third attempt
        assert result == "Success response"
        assert mock_client.chat.completions.create.call_count == 3
        # Should have slept twice (after first and second failures)
        assert mock_sleep.call_count == 2
    
    @patch('app.services.llm_service.Groq')
    @patch('time.sleep')
    def test_retry_exhaustion(self, mock_sleep, mock_groq):
        """Test fallback response when all retries are exhausted"""
        # Mock the Groq client to always fail
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key", max_retries=3)
        result = service.generate_completion("Test prompt")
        
        # Should return fallback response
        assert result is not None
        assert "unable" in result.lower() or "try again" in result.lower()
        assert mock_client.chat.completions.create.call_count == 3
        # Should have slept twice (after first and second failures, not after third)
        assert mock_sleep.call_count == 2


class TestLLMServiceCompletion:
    """Test LLM service completion generation"""
    
    def test_generate_completion_without_client(self):
        """Test completion generation without initialized client"""
        service = LLMService(api_key="")
        result = service.generate_completion("Test prompt")
        # Should return fallback response when client is not initialized
        assert result is not None
        assert "unable" in result.lower() or "trouble" in result.lower()
    
    @patch('app.services.llm_service.Groq')
    def test_generate_completion_success(self, mock_groq):
        """Test successful completion generation"""
        # Mock the Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = "Test response"
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key")
        result = service.generate_completion("Test prompt")
        
        assert result == "Test response"
        mock_client.chat.completions.create.assert_called_once()
    
    @patch('app.services.llm_service.Groq')
    def test_generate_completion_with_system_message(self, mock_groq):
        """Test completion generation with system message"""
        # Mock the Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = "Test response"
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key")
        result = service.generate_completion("Test prompt", system_message="System message")
        
        assert result == "Test response"
        # Verify system message was included
        call_args = mock_client.chat.completions.create.call_args
        messages = call_args.kwargs['messages']
        assert len(messages) == 2
        assert messages[0]['role'] == 'system'
        assert messages[1]['role'] == 'user'
    
    @patch('app.services.llm_service.Groq')
    @patch('time.sleep')
    def test_generate_completion_error_handling(self, mock_sleep, mock_groq):
        """Test error handling in completion generation"""
        # Mock the Groq client to raise an exception
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key", max_retries=3)
        result = service.generate_completion("Test prompt")
        
        # Should return fallback response after all retries exhausted
        assert result is not None
        assert "unable" in result.lower() or "try again" in result.lower()
        assert mock_client.chat.completions.create.call_count == 3
    
    @patch('app.services.llm_service.Groq')
    def test_generate_completion_with_timeout_parameter(self, mock_groq):
        """Test that timeout parameter is passed to API call"""
        # Mock the Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = "Test response"
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key", timeout=30)
        result = service.generate_completion("Test prompt")
        
        assert result == "Test response"
        # Verify timeout was passed to API call
        call_args = mock_client.chat.completions.create.call_args
        assert call_args.kwargs['timeout'] == 30
    
    def test_generate_json_completion_without_client(self):
        """Test JSON completion generation without initialized client"""
        service = LLMService(api_key="")
        result = service.generate_json_completion("Test prompt")
        # Should return error JSON when client is not initialized
        assert result is not None
        assert "error" in result.lower()
    
    @patch('app.services.llm_service.Groq')
    def test_generate_json_completion_success(self, mock_groq):
        """Test successful JSON completion generation"""
        # Mock the Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = '{"key": "value"}'
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key")
        result = service.generate_json_completion("Test prompt")
        
        assert result == '{"key": "value"}'
        # Verify JSON mode was requested
        call_args = mock_client.chat.completions.create.call_args
        assert call_args.kwargs['response_format'] == {"type": "json_object"}
    
    @patch('app.services.llm_service.Groq')
    def test_generate_json_completion_with_timeout(self, mock_groq):
        """Test that timeout parameter is passed to JSON API call"""
        # Mock the Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = '{"key": "value"}'
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key", timeout=30)
        result = service.generate_json_completion("Test prompt")
        
        assert result == '{"key": "value"}'
        # Verify timeout was passed to API call
        call_args = mock_client.chat.completions.create.call_args
        assert call_args.kwargs['timeout'] == 30
    
    @patch('app.services.llm_service.Groq')
    @patch('time.sleep')
    def test_generate_json_completion_retry_on_error(self, mock_sleep, mock_groq):
        """Test retry logic for JSON completion on error"""
        # Mock the Groq client to fail twice, then succeed
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = '{"key": "value"}'
        
        mock_client.chat.completions.create.side_effect = [
            Exception("API Error"),
            Exception("API Error"),
            mock_completion
        ]
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key", max_retries=3)
        result = service.generate_json_completion("Test prompt")
        
        # Should succeed on third attempt
        assert result == '{"key": "value"}'
        assert mock_client.chat.completions.create.call_count == 3
        # Should have slept twice (after first and second failures)
        assert mock_sleep.call_count == 2
    
    @patch('app.services.llm_service.Groq')
    @patch('time.sleep')
    def test_generate_json_completion_exhausted_retries(self, mock_sleep, mock_groq):
        """Test fallback JSON when all retries are exhausted"""
        # Mock the Groq client to always fail
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key", max_retries=3)
        result = service.generate_json_completion("Test prompt")
        
        # Should return fallback JSON
        assert result is not None
        assert "error" in result.lower()
        assert mock_client.chat.completions.create.call_count == 3
        # Should have slept twice (after first and second failures, not after third)
        assert mock_sleep.call_count == 2


class TestLLMServiceStructuredOutputParsing:
    """Test LLM service structured output parsing functionality"""
    
    def test_extract_json_from_markdown_code_block(self):
        """Test extracting JSON from markdown code block"""
        service = LLMService(api_key="test-key")
        
        text = '```json\n{"key": "value"}\n```'
        result = service._extract_json_from_text(text)
        assert result == '{"key": "value"}'
    
    def test_extract_json_from_code_block_without_language(self):
        """Test extracting JSON from code block without language specifier"""
        service = LLMService(api_key="test-key")
        
        text = '```\n{"key": "value"}\n```'
        result = service._extract_json_from_text(text)
        assert result == '{"key": "value"}'
    
    def test_extract_json_from_plain_text(self):
        """Test extracting JSON from plain text"""
        service = LLMService(api_key="test-key")
        
        text = 'Here is the data: {"key": "value"}'
        result = service._extract_json_from_text(text)
        assert result == '{"key": "value"}'
    
    def test_extract_json_no_json_found(self):
        """Test extraction when no JSON is present"""
        service = LLMService(api_key="test-key")
        
        text = 'This is just plain text without JSON'
        result = service._extract_json_from_text(text)
        assert result is None
    
    def test_validate_json_schema_valid_data(self):
        """Test schema validation with valid data"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True},
            "active": {"type": "boolean", "required": False}
        }
        data = {"name": "John", "age": 30, "active": True}
        
        is_valid, error = service._validate_json_schema(data, schema)
        assert is_valid is True
        assert error is None
    
    def test_validate_json_schema_missing_required_field(self):
        """Test schema validation with missing required field"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True}
        }
        data = {"name": "John"}
        
        is_valid, error = service._validate_json_schema(data, schema)
        assert is_valid is False
        assert "age" in error
        assert "missing" in error.lower()
    
    def test_validate_json_schema_wrong_type(self):
        """Test schema validation with wrong type"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True}
        }
        data = {"name": "John", "age": "thirty"}
        
        is_valid, error = service._validate_json_schema(data, schema)
        assert is_valid is False
        assert "age" in error
        assert "type" in error.lower()
    
    def test_validate_json_schema_nullable_field(self):
        """Test schema validation with nullable field"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True},
            "middle_name": {"type": "string", "required": False, "nullable": True}
        }
        data = {"name": "John", "middle_name": None}
        
        is_valid, error = service._validate_json_schema(data, schema)
        assert is_valid is True
        assert error is None
    
    def test_validate_json_schema_non_nullable_null_value(self):
        """Test schema validation with null value for non-nullable field"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True, "nullable": False}
        }
        data = {"name": None}
        
        is_valid, error = service._validate_json_schema(data, schema)
        assert is_valid is False
        assert "name" in error
        assert "null" in error.lower()
    
    def test_validate_json_schema_optional_field_missing(self):
        """Test schema validation with missing optional field"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": False}
        }
        data = {"name": "John"}
        
        is_valid, error = service._validate_json_schema(data, schema)
        assert is_valid is True
        assert error is None
    
    def test_validate_json_schema_array_type(self):
        """Test schema validation with array type"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "items": {"type": "array", "required": True}
        }
        data = {"items": [1, 2, 3]}
        
        is_valid, error = service._validate_json_schema(data, schema)
        assert is_valid is True
        assert error is None
    
    def test_validate_json_schema_object_type(self):
        """Test schema validation with object type"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "metadata": {"type": "object", "required": True}
        }
        data = {"metadata": {"key": "value"}}
        
        is_valid, error = service._validate_json_schema(data, schema)
        assert is_valid is True
        assert error is None
    
    def test_parse_json_response_valid_json(self):
        """Test parsing valid JSON response"""
        service = LLMService(api_key="test-key")
        
        response = '{"name": "John", "age": 30}'
        data, error = service.parse_json_response(response)
        
        assert data == {"name": "John", "age": 30}
        assert error is None
    
    def test_parse_json_response_json_in_markdown(self):
        """Test parsing JSON from markdown code block"""
        service = LLMService(api_key="test-key")
        
        response = '```json\n{"name": "John", "age": 30}\n```'
        data, error = service.parse_json_response(response)
        
        assert data == {"name": "John", "age": 30}
        assert error is None
    
    def test_parse_json_response_malformed_json(self):
        """Test parsing malformed JSON"""
        service = LLMService(api_key="test-key")
        
        response = '{"name": "John", "age": 30'  # Missing closing brace
        data, error = service.parse_json_response(response)
        
        assert data is None
        assert error is not None
        assert "invalid json" in error.lower()
    
    def test_parse_json_response_empty_response(self):
        """Test parsing empty response"""
        service = LLMService(api_key="test-key")
        
        response = ''
        data, error = service.parse_json_response(response)
        
        assert data is None
        assert error == "Empty response"
    
    def test_parse_json_response_with_schema_validation(self):
        """Test parsing with schema validation"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True}
        }
        response = '{"name": "John", "age": 30}'
        data, error = service.parse_json_response(response, schema)
        
        assert data == {"name": "John", "age": 30}
        assert error is None
    
    def test_parse_json_response_schema_validation_failure_strict(self):
        """Test parsing with schema validation failure in strict mode"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True}
        }
        response = '{"name": "John"}'  # Missing required field
        data, error = service.parse_json_response(response, schema, strict=True)
        
        assert data is None
        assert error is not None
        assert "age" in error.lower()
    
    def test_parse_json_response_schema_validation_failure_non_strict(self):
        """Test parsing with schema validation failure in non-strict mode"""
        service = LLMService(api_key="test-key")
        
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True}
        }
        response = '{"name": "John"}'  # Missing required field
        data, error = service.parse_json_response(response, schema, strict=False)
        
        assert data == {"name": "John"}
        assert error is not None
        assert "warning" in error.lower()
    
    @patch('app.services.llm_service.Groq')
    def test_generate_structured_output_success(self, mock_groq):
        """Test successful structured output generation"""
        # Mock the Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = '{"name": "John", "age": 30}'
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key")
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True}
        }
        
        data, error = service.generate_structured_output("Test prompt", schema)
        
        assert data == {"name": "John", "age": 30}
        assert error is None
    
    @patch('app.services.llm_service.Groq')
    def test_generate_structured_output_with_schema_validation(self, mock_groq):
        """Test structured output generation with schema validation"""
        # Mock the Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = '{"name": "John"}'  # Missing age
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key")
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True}
        }
        
        data, error = service.generate_structured_output("Test prompt", schema, strict=True)
        
        assert data is None
        assert error is not None
        assert "age" in error.lower()
    
    @patch('app.services.llm_service.Groq')
    def test_generate_structured_output_error_response(self, mock_groq):
        """Test structured output generation with error response"""
        # Mock the Groq client to return error JSON
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = '{"error": "Service unavailable"}'
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key")
        schema = {
            "name": {"type": "string", "required": True}
        }
        
        data, error = service.generate_structured_output("Test prompt", schema)
        
        assert data is None
        assert error is not None
        assert "error" in error.lower()
    
    @patch('app.services.llm_service.Groq')
    def test_generate_structured_output_with_system_message(self, mock_groq):
        """Test structured output generation with system message"""
        # Mock the Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock()]
        mock_completion.choices[0].message.content = '{"name": "John", "age": 30}'
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        service = LLMService(api_key="test-key")
        schema = {
            "name": {"type": "string", "required": True},
            "age": {"type": "number", "required": True}
        }
        
        data, error = service.generate_structured_output(
            "Test prompt",
            schema,
            system_message="You are a helpful assistant"
        )
        
        assert data == {"name": "John", "age": 30}
        assert error is None
        
        # Verify system message was included
        call_args = mock_client.chat.completions.create.call_args
        messages = call_args.kwargs['messages']
        assert len(messages) == 2
        assert messages[0]['role'] == 'system'
