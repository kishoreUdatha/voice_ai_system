# Voice-Driven AI System for Natural Language Database Interaction

A sophisticated AI-powered system that enables users to interact with databases using natural language voice commands, with real-time data visualization through Microsoft Power BI.

## Features

- **Speech Recognition**: Convert voice commands to text using OpenAI Whisper
- **Natural Language to SQL**: Automatically generate SQL queries from natural language using T5 or OpenAI Codex
- **Database Support**: Compatible with MySQL and SQLite databases
- **Query Validation**: Built-in safety mechanisms to prevent dangerous operations
- **Power BI Integration**: Real-time data visualization with Microsoft Power BI
- **Interactive Interface**: Both voice and text input modes
- **Confirmation Mechanism**: User confirmation before executing queries

## Project Structure

```
voice_ai_system/
├── src/
│   ├── modules/
│   │   ├── __init__.py
│   │   ├── config_loader.py       # Configuration management
│   │   ├── speech_recognition.py  # Voice input processing
│   │   ├── text_to_sql.py        # NL to SQL conversion
│   │   ├── database_handler.py   # Database operations
│   │   └── powerbi_integration.py # Power BI visualization
│   └── main.py                    # Main application
├── config/
│   └── config.yaml                # Configuration file
├── data/                          # Database files (SQLite)
├── tests/                         # Test files
├── docs/                          # Additional documentation
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

## System Requirements

### Hardware
- Processor: Intel Pentium i5 or better
- RAM: 4GB minimum (8GB recommended)
- Hard Disk: 450GB
- Microphone: Required for voice input

### Software
- Operating System: Windows 10 or later
- Python: 3.8 or higher
- MySQL (optional): 8.0 or higher if using MySQL

## Installation

### 1. Clone or Download the Project

```bash
cd voice_ai_system
```

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate

# Linux/Mac:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: Some packages may require additional system dependencies:

**For Windows:**
- PyAudio may require Microsoft Visual C++ 14.0 or greater
- Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/

**For Linux:**
```bash
sudo apt-get install portaudio19-dev python3-pyaudio
```

### 4. Configure the System

Edit `config/config.yaml` with your settings:

```yaml
# OpenAI API Configuration
openai:
  api_key: "your-openai-api-key-here"
  model: "gpt-3.5-turbo"
  whisper_model: "base"

# Database Configuration
database:
  type: "sqlite"  # or "mysql"

  sqlite:
    database_path: "./data/database.db"

  mysql:
    host: "localhost"
    database: "your_database"
    user: "your_username"
    password: "your_password"

# Power BI Configuration (optional)
powerbi:
  enabled: false  # Set to true if using Power BI
  tenant_id: "your-tenant-id"
  client_id: "your-client-id"
  client_secret: "your-client-secret"
```

### 5. Get OpenAI API Key

1. Visit: https://platform.openai.com/api-keys
2. Create a new API key
3. Add it to `config/config.yaml` or set as environment variable:

```bash
# Windows
set OPENAI_API_KEY=your-key-here

# Linux/Mac
export OPENAI_API_KEY=your-key-here
```

## Usage

### Running the Application

```bash
cd src
python main.py
```

### Interactive Mode Commands

- **voice**: Use voice input (speak your query)
- **text**: Type your query manually
- **quit**: Exit the application

### Example Queries

**Voice/Text Input:**
- "Show me all users"
- "Get the total number of orders"
- "Find products with price greater than 100"
- "List the top 5 customers by order count"
- "What is the average order value?"

**Generated SQL Examples:**
```sql
SELECT * FROM users;
SELECT COUNT(*) FROM orders;
SELECT * FROM products WHERE price > 100;
SELECT user_id, COUNT(*) as order_count FROM orders GROUP BY user_id ORDER BY order_count DESC LIMIT 5;
SELECT AVG(price) FROM orders;
```

## Configuration Details

### Speech Recognition Settings

```yaml
speech:
  sample_rate: 16000        # Audio sample rate
  channels: 1               # Mono audio
  duration: 5               # Recording duration in seconds
  language: "en"            # Language code
```

### Security Settings

```yaml
security:
  allowed_operations:       # Allowed SQL operations
    - "SELECT"
    - "INSERT"
    - "UPDATE"
  blocked_operations:       # Blocked dangerous operations
    - "DROP"
    - "DELETE"
    - "TRUNCATE"
  max_query_length: 1000    # Maximum query length
```

## Architecture

### System Flow

1. **Voice Input** → User speaks a command
2. **Speech-to-Text** → Whisper converts speech to text
3. **Text-to-SQL** → Codex/T5 generates SQL query
4. **Validation** → System validates SQL for safety
5. **Confirmation** → User confirms execution (optional)
6. **Execution** → Query runs on database
7. **Visualization** → Results displayed via Power BI or HTML table

### Components

#### Speech Recognition (Whisper)
- Multilingual support
- Robust to background noise
- Multiple model sizes (tiny, base, small, medium, large)

#### Text-to-SQL (Codex/T5)
- Context-aware SQL generation
- Schema-based query optimization
- High accuracy with natural language

#### Database Handler
- Supports MySQL and SQLite
- Connection pooling
- Transaction management
- Schema introspection

#### Power BI Integration
- Real-time data push
- Interactive dashboards
- Automatic visualization
- OAuth authentication

## Troubleshooting

### Common Issues

**1. "ModuleNotFoundError"**
```bash
pip install -r requirements.txt
```

**2. "PyAudio installation failed"**
- Windows: Install Visual C++ Build Tools
- Linux: `sudo apt-get install portaudio19-dev`

**3. "OpenAI API key not found"**
- Add key to `config/config.yaml`
- Or set environment variable: `OPENAI_API_KEY`

**4. "Database connection failed"**
- Check database credentials in config.yaml
- Ensure MySQL server is running (if using MySQL)
- Check SQLite database path exists

**5. "Microphone not found"**
- Check microphone is connected and enabled
- Run: `python -m sounddevice` to list devices
- Set correct device in system settings

## Testing

### Test Individual Modules

```bash
# Test speech recognition
cd src/modules
python speech_recognition.py

# Test text-to-SQL
python text_to_sql.py

# Test database handler
python database_handler.py

# Test Power BI integration
python powerbi_integration.py
```

### Running Unit Tests

```bash
pytest tests/
```

## Performance Optimization

- Use smaller Whisper models (tiny/base) for faster recognition
- Cache database schema information
- Implement query result pagination
- Use connection pooling for databases
- Enable GPU acceleration for Whisper (if available)

## Security Considerations

- SQL injection prevention through parameterized queries
- Validation of all user inputs
- Blocking dangerous SQL operations (DROP, DELETE, TRUNCATE)
- API key protection through environment variables
- Database credential encryption recommended

## Cost Estimation

### OpenAI API Costs
- Whisper API: ~$0.006 per minute of audio
- GPT-3.5-turbo: ~$0.002 per 1K tokens
- Estimated: $10-50/month for moderate usage

### Power BI Costs
- Power BI Pro: $10/user/month
- Power BI Premium: Starting at $20/user/month

## Future Enhancements

- [ ] Support for more database types (PostgreSQL, MongoDB)
- [ ] Multi-language support for non-English queries
- [ ] Advanced visualization options
- [ ] Query history and favorites
- [ ] Voice feedback for results
- [ ] Web-based user interface
- [ ] Mobile application
- [ ] Collaborative features
- [ ] AI-powered query suggestions
- [ ] Advanced analytics and reporting

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new features
5. Submit a pull request

## License

This project is for educational and research purposes.

## Support

For issues, questions, or contributions:
- Create an issue on GitHub
- Contact: [Your contact information]

## Credits

- **OpenAI Whisper**: Speech recognition
- **OpenAI Codex**: Natural language to SQL
- **Microsoft Power BI**: Data visualization
- **Python Community**: Various open-source libraries

## Version History

- **v1.0.0** (2025-01-13): Initial release
  - Speech recognition with Whisper
  - Text-to-SQL conversion with Codex
  - MySQL and SQLite support
  - Power BI integration
  - Interactive command-line interface

---

**Developed as part of a college project demonstrating AI-powered database interaction**
