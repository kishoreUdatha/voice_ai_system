# Quick Start Guide

## Get Started in 5 Minutes!

### Step 1: Install Dependencies

```bash
cd voice_ai_system
pip install -r requirements.txt
```

### Step 2: Configure OpenAI API Key

**Option A: Using config file**
Edit `config/config.yaml`:
```yaml
openai:
  api_key: "sk-your-key-here"
```

**Option B: Using environment variable**
```bash
# Windows
set OPENAI_API_KEY=sk-your-key-here

# Linux/Mac
export OPENAI_API_KEY=sk-your-key-here
```

### Step 3: Run the Application

```bash
cd src
python main.py
```

### Step 4: Try It Out!

**Using Text Input (Recommended for First Time):**
1. When prompted, type: `text`
2. Enter a query: `Show me all users`
3. Confirm execution: `yes`
4. View the results!

**Using Voice Input:**
1. When prompted, type: `voice`
2. Speak your query clearly (e.g., "Show me all products")
3. Wait for transcription
4. Confirm execution: `yes`
5. View the results!

## Example Queries to Try

1. **Basic SELECT:**
   - "Show me all users"
   - "Get all products"
   - "List all orders"

2. **Filtering:**
   - "Find products with price greater than 50"
   - "Show users created after 2024"

3. **Aggregation:**
   - "Count total number of orders"
   - "Get the average product price"
   - "Sum of all order prices"

4. **Sorting:**
   - "Show top 5 products by price"
   - "List users ordered by name"

5. **Complex Queries:**
   - "Show me the total orders per user"
   - "Find the most expensive product"
   - "Get users who have placed orders"

## Troubleshooting First Run

### Issue: "Whisper model not found"
**Solution:** First run will download the model (may take a few minutes)

### Issue: "Database not found"
**Solution:** The system will automatically create a SQLite database with sample data

### Issue: "OpenAI API error"
**Solution:** Check your API key is valid and has credits

### Issue: "Microphone not detected"
**Solution:** For first-time use, try text mode instead

## What's Next?

- Customize `config/config.yaml` for your database
- Connect to your own MySQL database
- Set up Power BI integration (optional)
- Try more complex queries
- Read the full README.md for advanced features

## Quick Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run application
cd src && python main.py

# Test individual modules
python src/modules/speech_recognition.py
python src/modules/text_to_sql.py
python src/modules/database_handler.py

# Exit application
Type 'quit' in interactive mode
```

## Need Help?

- Check README.md for detailed documentation
- Review config/config.yaml for all settings
- Ensure Python 3.8+ is installed
- Verify OpenAI API key is set correctly

**Happy querying! 🎤📊**
