# Facebook Main Tool - Enhanced Version

A comprehensive Facebook automation suite with approval system integration.

## Features

### Post Convo Tool
- Automated commenting on Facebook posts
- Support for multiple tokens and cookies
- Custom hater names and messages
- Configurable timing controls
- Real-time task management

### GC Convo Tool
- Group conversation messaging
- Single token or multi-token support
- Continuous message sending
- Advanced timing controls
- Task start/stop functionality

## Security Features

- **Access Key Verification**: Requires valid access key from approval system
- **Session Management**: Secure user sessions with timeout
- **Input Validation**: Comprehensive form validation and sanitization
- **Error Handling**: Graceful error handling with user-friendly messages

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set environment variables:
```bash
export SECRET_KEY="your-secret-key"
export APPROVAL_APP_URL="http://your-approval-system-url/check_key"
```

3. Run the application:
```bash
python app.py
```

## Deployment

### Heroku
```bash
git init
git add .
git commit -m "Initial commit"
heroku create your-app-name
git push heroku main
```

### Environment Variables
- `SECRET_KEY`: Flask secret key for sessions
- `APPROVAL_APP_URL`: URL of the approval system API endpoint
- `PORT`: Port number (default: 5000)

## Usage

1. **Access Control**: Users must enter a valid access key to use the tool
2. **Tool Selection**: Choose between Post Convo and GC Convo tools
3. **Configuration**: Upload token/cookie files, message files, and configure settings
4. **Task Management**: Start, monitor, and stop automation tasks

## File Formats

### Token Files
```
token1
token2
token3
```

### Message Files
```
Message 1
Message 2
Message 3
```

### Cookie Files
```
cookie_string_1
cookie_string_2
cookie_string_3
```

## API Endpoints

- `/` - Welcome page
- `/login` - User authentication
- `/dashboard` - Main dashboard
- `/post_convo` - Post commenting tool
- `/gc_convo` - Group conversation tool
- `/health` - Health check endpoint

## Security Notes

- All user inputs are validated and sanitized
- Sessions expire automatically for security
- Access keys are verified with external approval system
- Rate limiting is enforced to prevent abuse

## Support

For technical support or feature requests, contact the development team.

## License

This project is proprietary software. All rights reserved.
