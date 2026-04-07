"""
LLM Service Module

Provides a reusable service for interacting with LLM APIs (Groq).
Includes request/response logging, error handling, retry logic, and structured output parsing.

Requirements: 14.1, 14.2, 14.3, 14.4, 14.5, 14.6, 14.7, 14.8

Usage Examples:

1. Basic text completion:
    ```python
    from app.services.llm_service import llm_service
    
    response = llm_service.generate_completion(
        prompt="What is the capital of France?",
        system_message="You are a helpful assistant."
    )
    print(response)
    ```

2. JSON completion:
    ```python
    response = llm_service.generate_json_completion(
        prompt="Extract the merchant and amount from: 'Starbucks $5.50'",
        system_message="Extract data as JSON with 'merchant' and 'amount' fields."
    )
    print(response)  # Returns JSON string
    ```

3. Structured output with schema validation:
    ```python
    schema = {
        "merchant": {"type": "string", "required": True},
        "amount": {"type": "number", "required": True},
        "category": {"type": "string", "required": False, "nullable": True}
    }
    
    data, error = llm_service.generate_structured_output(
        prompt="Extract data from: 'Starbucks $5.50'",
        schema=schema,
        system_message="Extract expense data as JSON."
    )
    
    if error:
        print(f"Error: {error}")
    else:
        print(f"Merchant: {data['merchant']}, Amount: {data['amount']}")
    ```

4. Parse existing JSON response:
    ```python
    response = '```json\\n{"name": "John", "age": 30}\\n```'
    
    schema = {
        "name": {"type": "string", "required": True},
        "age": {"type": "number", "required": True}
    }
    
    data, error = llm_service.parse_json_response(response, schema)
    if not error:
        print(data)  # {"name": "John", "age": 30}
    ```

5. Non-strict validation (returns data with warnings):
    ```python
    schema = {
        "name": {"type": "string", "required": True},
        "age": {"type": "number", "required": True}
    }
    
    # Response missing required field
    response = '{"name": "John"}'
    
    data, error = llm_service.parse_json_response(response, schema, strict=False)
    print(data)   # {"name": "John"}
    print(error)  # "Warning: Required field 'age' is missing"
    ```
"""

import logging
import time
import json
import re
from typing import Optional, Dict, Any, List, Union
from datetime import datetime

from groq import Groq
from app.config import GROQ_API_KEY, LLM_MODEL, LLM_TIMEOUT, LLM_MAX_RETRIES

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for interacting with LLM APIs using Groq.
    
    Features:
    - OpenAI-compatible API interface via Groq
    - Request/response logging with timestamps
    - Error handling with graceful fallbacks
    - Retry logic with exponential backoff (3 attempts)
    - 30-second timeout for requests
    - Configurable model and timeout settings
    - Structured output parsing with JSON schema validation
    - Malformed JSON handling and extraction from markdown
    
    Methods:
    - generate_completion(): Generate text completions
    - generate_json_completion(): Generate JSON completions
    - generate_structured_output(): Generate and validate structured JSON output
    - parse_json_response(): Parse and validate JSON responses
    """
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, timeout: Optional[int] = None, max_retries: Optional[int] = None):
        """
        Initialize the LLM service.
        
        Args:
            api_key: Groq API key (defaults to config value)
            model: Model name to use (defaults to config value)
            timeout: Request timeout in seconds (defaults to config value)
            max_retries: Maximum number of retry attempts (defaults to config value)
        """
        self.api_key = api_key if api_key is not None else GROQ_API_KEY
        self.model = model or LLM_MODEL
        self.timeout = timeout or LLM_TIMEOUT
        self.max_retries = max_retries or LLM_MAX_RETRIES
        
        if not self.api_key or self.api_key == "":
            logger.warning("GROQ_API_KEY not configured. LLM service will not function.")
            self.client = None
        else:
            self.client = Groq(api_key=self.api_key)
    
    def _log_request(self, prompt: str, system_message: Optional[str] = None) -> None:
        """
        Log LLM request details.
        
        Args:
            prompt: User prompt
            system_message: System message (if any)
        """
        timestamp = datetime.now().isoformat()
        logger.info(f"[{timestamp}] LLM Request:")
        logger.info(f"  Model: {self.model}")
        if system_message:
            logger.info(f"  System: {system_message[:100]}...")
        logger.info(f"  Prompt: {prompt[:200]}...")
    
    def _log_response(self, response: str, duration: float) -> None:
        """
        Log LLM response details.
        
        Args:
            response: LLM response text
            duration: Request duration in seconds
        """
        timestamp = datetime.now().isoformat()
        logger.info(f"[{timestamp}] LLM Response:")
        logger.info(f"  Duration: {duration:.2f}s")
        logger.info(f"  Response: {response[:200]}...")
    
    def _log_error(self, error: Exception) -> None:
        """
        Log LLM error details.
        
        Args:
            error: Exception that occurred
        """
        timestamp = datetime.now().isoformat()
        logger.error(f"[{timestamp}] LLM Error: {str(error)}")
    
    def _calculate_backoff_delay(self, attempt: int) -> float:
        """
        Calculate exponential backoff delay.
        
        Args:
            attempt: Current attempt number (0-indexed)
        
        Returns:
            Delay in seconds (1s, 2s, 4s for attempts 0, 1, 2)
        """
        return 2 ** attempt
    
    def _get_fallback_response(self, error_type: str) -> str:
        """
        Get a fallback response when LLM fails.
        
        Args:
            error_type: Type of error that occurred
        
        Returns:
            Fallback response message
        """
        fallback_messages = {
            "timeout": "I apologize, but the request took too long to process. Please try again.",
            "api_error": "I'm having trouble connecting to the AI service. Please try again in a moment.",
            "network_error": "There seems to be a network issue. Please check your connection and try again.",
            "rate_limit": "The service is currently busy. Please wait a moment and try again.",
            "invalid_response": "I received an unexpected response. Please try rephrasing your request.",
            "default": "I'm unable to process your request at the moment. Please try again later."
        }
        return fallback_messages.get(error_type, fallback_messages["default"])
    
    def _extract_json_from_text(self, text: str) -> Optional[str]:
        """
        Extract JSON from text that may contain markdown code blocks or extra text.
        
        Args:
            text: Text that may contain JSON
        
        Returns:
            Extracted JSON string or None if not found
        """
        # Try to find JSON in markdown code blocks
        json_block_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
        match = re.search(json_block_pattern, text, re.DOTALL)
        if match:
            return match.group(1)
        
        # Try to find JSON object directly
        json_pattern = r'\{.*\}'
        match = re.search(json_pattern, text, re.DOTALL)
        if match:
            return match.group(0)
        
        return None
    
    def _validate_json_schema(self, data: Dict[str, Any], schema: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate JSON data against a simple schema.
        
        Schema format:
        {
            "field_name": {
                "type": "string" | "number" | "boolean" | "object" | "array" | "null",
                "required": True | False,
                "nullable": True | False
            }
        }
        
        Args:
            data: JSON data to validate
            schema: Schema definition
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not isinstance(data, dict):
            return False, "Data must be a dictionary"
        
        for field_name, field_schema in schema.items():
            is_required = field_schema.get("required", False)
            is_nullable = field_schema.get("nullable", False)
            expected_type = field_schema.get("type")
            
            # Check if required field is present
            if is_required and field_name not in data:
                return False, f"Required field '{field_name}' is missing"
            
            # Skip validation if field is not present and not required
            if field_name not in data:
                continue
            
            value = data[field_name]
            
            # Check if null is allowed
            if value is None:
                if not is_nullable:
                    return False, f"Field '{field_name}' cannot be null"
                continue
            
            # Validate type
            type_map = {
                "string": str,
                "number": (int, float),
                "boolean": bool,
                "object": dict,
                "array": list,
                "null": type(None)
            }
            
            if expected_type and expected_type in type_map:
                expected_python_type = type_map[expected_type]
                if not isinstance(value, expected_python_type):
                    return False, f"Field '{field_name}' must be of type {expected_type}, got {type(value).__name__}"
        
        return True, None
    
    def parse_json_response(
        self,
        response: str,
        schema: Optional[Dict[str, Any]] = None,
        strict: bool = True
    ) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Parse and validate JSON response from LLM.
        
        Handles:
        - Malformed JSON (attempts to extract and fix)
        - JSON in markdown code blocks
        - Schema validation
        - Missing or extra fields
        
        Args:
            response: Raw LLM response text
            schema: Optional schema to validate against
            strict: If True, fail on schema validation errors; if False, return data with warnings
        
        Returns:
            Tuple of (parsed_data, error_message)
            - If successful: (data_dict, None)
            - If failed: (None, error_message) or (data_dict, warning_message) if not strict
        """
        if not response:
            return None, "Empty response"
        
        # Try to extract JSON from the response
        json_str = self._extract_json_from_text(response)
        if not json_str:
            # Try parsing the entire response as JSON
            json_str = response.strip()
        
        # Try to parse JSON
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {str(e)}")
            logger.error(f"Response text: {response[:500]}")
            return None, f"Invalid JSON: {str(e)}"
        
        # Validate against schema if provided
        if schema:
            is_valid, error_msg = self._validate_json_schema(data, schema)
            if not is_valid:
                if strict:
                    logger.error(f"Schema validation error: {error_msg}")
                    return None, f"Schema validation failed: {error_msg}"
                else:
                    logger.warning(f"Schema validation warning: {error_msg}")
                    return data, f"Warning: {error_msg}"
        
        return data, None
    
    def generate_completion(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> Optional[str]:
        """
        Generate a completion from the LLM with retry logic.
        
        Implements exponential backoff retry strategy:
        - Attempt 1: Immediate
        - Attempt 2: Wait 1 second
        - Attempt 3: Wait 2 seconds
        - Attempt 4: Wait 4 seconds (if max_retries > 3)
        
        Args:
            prompt: User prompt
            system_message: Optional system message to set context
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens to generate
        
        Returns:
            Generated text or fallback response if all retries fail
        """
        if not self.client:
            logger.error("LLM client not initialized. Check GROQ_API_KEY configuration.")
            return self._get_fallback_response("api_error")
        
        # Log the request
        self._log_request(prompt, system_message)
        
        last_error = None
        error_type = "default"
        
        for attempt in range(self.max_retries):
            try:
                start_time = time.time()
                
                # Prepare messages
                messages = []
                if system_message:
                    messages.append({"role": "system", "content": system_message})
                messages.append({"role": "user", "content": prompt})
                
                # Make API call
                completion = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=self.timeout
                )
                
                # Extract response
                response = completion.choices[0].message.content
                
                # Log the response
                duration = time.time() - start_time
                self._log_response(response, duration)
                
                return response
                
            except TimeoutError as e:
                last_error = e
                error_type = "timeout"
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries} timed out: {str(e)}")
                
            except Exception as e:
                last_error = e
                error_str = str(e).lower()
                
                # Classify error type
                if "timeout" in error_str:
                    error_type = "timeout"
                elif "rate" in error_str or "limit" in error_str:
                    error_type = "rate_limit"
                elif "network" in error_str or "connection" in error_str:
                    error_type = "network_error"
                elif "api" in error_str or "authentication" in error_str:
                    error_type = "api_error"
                else:
                    error_type = "default"
                
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries} failed: {str(e)}")
            
            # If not the last attempt, wait with exponential backoff
            if attempt < self.max_retries - 1:
                delay = self._calculate_backoff_delay(attempt)
                logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
        
        # All retries failed, log error and return fallback
        self._log_error(last_error)
        logger.error(f"All {self.max_retries} attempts failed. Returning fallback response.")
        return self._get_fallback_response(error_type)
    
    def generate_json_completion(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.7
    ) -> Optional[str]:
        """
        Generate a JSON completion from the LLM with retry logic.
        
        This method requests JSON output format from the LLM.
        Note: Response parsing and validation should be done by the caller.
        
        Implements exponential backoff retry strategy:
        - Attempt 1: Immediate
        - Attempt 2: Wait 1 second
        - Attempt 3: Wait 2 seconds
        - Attempt 4: Wait 4 seconds (if max_retries > 3)
        
        Args:
            prompt: User prompt
            system_message: Optional system message to set context
            temperature: Sampling temperature (0.0 to 2.0)
        
        Returns:
            Generated JSON text or fallback JSON if all retries fail
        """
        if not self.client:
            logger.error("LLM client not initialized. Check GROQ_API_KEY configuration.")
            return '{"error": "LLM service not available"}'
        
        # Log the request
        self._log_request(prompt, system_message)
        
        last_error = None
        error_type = "default"
        
        for attempt in range(self.max_retries):
            try:
                start_time = time.time()
                
                # Prepare messages
                messages = []
                if system_message:
                    messages.append({"role": "system", "content": system_message})
                messages.append({"role": "user", "content": prompt})
                
                # Make API call with JSON mode
                completion = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    response_format={"type": "json_object"},
                    timeout=self.timeout
                )
                
                # Extract response
                response = completion.choices[0].message.content
                
                # Log the response
                duration = time.time() - start_time
                self._log_response(response, duration)
                
                return response
                
            except TimeoutError as e:
                last_error = e
                error_type = "timeout"
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries} timed out: {str(e)}")
                
            except Exception as e:
                last_error = e
                error_str = str(e).lower()
                
                # Classify error type
                if "timeout" in error_str:
                    error_type = "timeout"
                elif "rate" in error_str or "limit" in error_str:
                    error_type = "rate_limit"
                elif "network" in error_str or "connection" in error_str:
                    error_type = "network_error"
                elif "api" in error_str or "authentication" in error_str:
                    error_type = "api_error"
                else:
                    error_type = "default"
                
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries} failed: {str(e)}")
            
            # If not the last attempt, wait with exponential backoff
            if attempt < self.max_retries - 1:
                delay = self._calculate_backoff_delay(attempt)
                logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
        
        # All retries failed, log error and return fallback JSON
        self._log_error(last_error)
        logger.error(f"All {self.max_retries} attempts failed. Returning fallback JSON.")
        fallback_message = self._get_fallback_response(error_type)
        return f'{{"error": "{fallback_message}"}}'
    
    def generate_structured_output(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system_message: Optional[str] = None,
        temperature: float = 0.7,
        strict: bool = True
    ) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Generate and parse structured JSON output from LLM with schema validation.
        
        This is a convenience method that combines generate_json_completion and parse_json_response.
        
        Args:
            prompt: User prompt
            schema: Schema to validate the response against
            system_message: Optional system message to set context
            temperature: Sampling temperature (0.0 to 2.0)
            strict: If True, fail on schema validation errors; if False, return data with warnings
        
        Returns:
            Tuple of (parsed_data, error_message)
            - If successful: (data_dict, None)
            - If failed: (None, error_message) or (data_dict, warning_message) if not strict
        """
        # Generate JSON response
        response = self.generate_json_completion(prompt, system_message, temperature)
        
        if not response:
            return None, "Failed to generate response"
        
        # Check for error in response
        if '"error"' in response and response.strip().startswith('{"error"'):
            return None, "LLM service returned an error response"
        
        # Parse and validate the response
        return self.parse_json_response(response, schema, strict)


# Global instance for easy access
llm_service = LLMService()
