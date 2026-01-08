# SMS API Testing Suite

## Overview
Testing suite for CityNet SMS API with comprehensive validation and error handling.

## Files
- **test_sms.py** - Main SMS sending module with validation
- **test_suite.py** - Comprehensive test cases
- **citynet_sms_api_specifications.txt** - API documentation

## Improvements Made

### 1. **Response Validation**
- Parses return codes (0000-0011)
- Maps codes to human-readable messages
- Extracts message ID from response

### 2. **Error Handling**
- Try-except blocks for network errors
- Timeout handling
- Connection error detection

### 3. **Input Validation**
- Phone number format validation (9 digits)
- Message length limits (160 Latin / 70 Unicode)
- Empty message detection

### 4. **Auto-Unicode Detection**
- Automatically detects non-ASCII characters
- Sets UTF parameter when needed

### 5. **Security**
- Credentials can be set via environment variables
- Keeps sensitive data out of code

### 6. **Better Output**
- Structured result dictionary
- Clear success/failure indicators
- Detailed error messages

## Usage

### Basic Test (Single SMS)
```bash
python test_sms.py
```

### Environment Variables (Recommended)
```bash
export SMS_USERNAME="your_username"
export SMS_PASSWORD="your_password"
python test_sms.py
```

### Comprehensive Test Suite
```bash
python test_suite.py
```

This runs multiple test cases:
- Valid messages
- Maximum length messages
- Invalid phone numbers
- Unicode messages
- Empty messages
- Special characters

## API Return Codes

| Code | Description |
|------|-------------|
| 0000 | ✅ Operation successful |
| 0001 | ❌ Internal error (wrong IP) |
| 0003 | ❌ Invalid request |
| 0005 | ❌ Empty message |
| 0007 | ❌ MSISDN error (wrong phone) |
| 0009 | ❌ Exceed daily limit |
| 0011 | ❌ In NOSMS Black List |

## Testing Checklist

- [ ] Valid phone number formats
- [ ] Message length limits (160/70 chars)
- [ ] Unicode character handling
- [ ] Empty message handling
- [ ] Invalid phone numbers
- [ ] Network timeout scenarios
- [ ] Special characters in messages
- [ ] Response parsing accuracy

## Common Issues

### Issue: "MSISDN error (wrong Phone Number)"
**Solution**: Ensure phone format is exactly 9 digits (XXXXXXXXX)

### Issue: Message too long
**Solution**: Latin (7-bit) = 160 chars max, Unicode = 70 chars max

### Issue: "Internal error (wrong IP)"
**Solution**: Your IP might not be whitelisted on the API server

### Issue: Connection timeout
**Solution**: Check network connectivity and API server status

## Example Output

```
================================================================================
SMS API TEST
================================================================================
Endpoint: http://212.72.155.180:2375/api/sendmsg.php
Username: anano@bolt.eu
Phone: 995597029132
Message: Hello from manual API test!
Message length: 28 chars
Unicode needed: False
--------------------------------------------------------------------------------

📊 RESULT:
  Success: ✅ YES
  Return Code: 0000
  Description: Operation successful
  Message ID: api_XXXXXXXXXXXXXX.XXXXXXXX
  Raw Response: 0000-api_XXXXXXXXXXXXXX.XXXXXXXX
================================================================================
```

## Next Steps

1. Run basic test: `python test_sms.py`
2. Check if it returns `0000` (success)
3. Run full test suite: `python test_suite.py`
4. Review any failures and adjust parameters
5. Integrate into your application
