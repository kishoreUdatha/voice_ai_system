# Complete Setup Guide for Voice-Driven AI System

## Step 1: Install Python

### Windows Installation

1. **Download Python 3.11 or 3.10** (Recommended)
   - Visit: https://www.python.org/downloads/
   - Download "Windows installer (64-bit)"

2. **Run the Installer**
   - ✅ **IMPORTANT**: Check "Add Python to PATH"
   - Click "Install Now"
   - Wait for installation to complete

3. **Verify Installation**
   Open Command Prompt (cmd) and run:
   ```bash
   python --version
   ```
   Should show: `Python 3.x.x`

### Alternative: Using Anaconda (Recommended for Data Science)

1. Download Anaconda: https://www.anaconda.com/download
2. Install Anaconda
3. Open Anaconda Prompt
4. Navigate to project: `cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system"`

## Step 2: Install Dependencies

Open Command Prompt or Anaconda Prompt:

```bash
# Navigate to project directory
cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system"

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### If Installation Fails

**For PyAudio errors:**
```bash
# Install Visual C++ Build Tools first
# Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/
# Then retry: pip install pyaudio
```

**For Torch errors:**
```bash
# Use CPU-only version (smaller, faster install)
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

## Step 3: Get OpenAI API Key

1. **Create OpenAI Account**
   - Visit: https://platform.openai.com/signup
   - Sign up for free account

2. **Generate API Key**
   - Go to: https://platform.openai.com/api-keys
   - Click "Create new secret key"
   - Copy the key (starts with `sk-...`)

3. **Add $5-10 Credits**
   - Go to: https://platform.openai.com/account/billing
   - Add payment method
   - Purchase credits

## Step 4: Configure the System

### Option A: Using Config File

Edit `config/config.yaml`:
```yaml
openai:
  api_key: "sk-your-actual-key-here"  # Replace with your key
  model: "gpt-3.5-turbo"
  whisper_model: "base"
```

### Option B: Using Environment Variable

**Windows Command Prompt:**
```bash
set OPENAI_API_KEY=sk-your-actual-key-here
```

**Windows PowerShell:**
```powershell
$env:OPENAI_API_KEY="sk-your-actual-key-here"
```

**Make it permanent:**
1. Search for "Environment Variables" in Windows
2. Click "Environment Variables"
3. Add new System variable:
   - Name: `OPENAI_API_KEY`
   - Value: `sk-your-actual-key-here`

## Step 5: Test the Installation

### Test 1: Database Module (No API Key Required)

```bash
cd src\modules
python database_handler.py
```

Expected output:
```
✓ Database connected
✓ Sample tables created
✓ Sample data inserted
```

### Test 2: Configuration

```bash
python config_loader.py
```

Expected output:
```
✓ Configuration loaded successfully
```

### Test 3: Text-to-SQL (Requires API Key)

```bash
python text_to_sql.py
```

Expected output:
```
✓ OpenAI API initialized
✓ SQL queries generated
```

## Step 6: Run the Application

```bash
cd src
python main.py
```

### First Run Checklist

- [ ] Python 3.8+ installed and in PATH
- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] OpenAI API key configured
- [ ] API key has credits ($5+ recommended)
- [ ] Microphone connected (for voice input)

## Step 7: Try Your First Query

1. **Start with Text Mode**
   ```
   Enter command: text
   Enter your query: Show me all users
   Execute this query? (yes/no): yes
   ```

2. **View Results**
   - Results will be displayed in table format
   - Check if data is shown correctly

3. **Try Voice Mode** (After text mode works)
   ```
   Enter command: voice
   [Speak clearly]: "Show me all products"
   Execute this query? (yes/no): yes
   ```

## Troubleshooting

### Issue: "Python not found"
**Solution:**
- Reinstall Python and check "Add to PATH"
- Or use full path: `C:\Python311\python.exe`

### Issue: "pip install fails"
**Solution:**
```bash
# Upgrade pip first
python -m pip install --upgrade pip

# Then install requirements
pip install -r requirements.txt
```

### Issue: "OpenAI API error: Invalid API key"
**Solution:**
- Verify key is correct (starts with `sk-`)
- Check key has credits on OpenAI website
- Try regenerating the API key

### Issue: "Whisper model download takes forever"
**Solution:**
- First time downloads ~140MB model
- Switch to smaller model in config:
  ```yaml
  whisper_model: "tiny"  # Much smaller, faster
  ```

### Issue: "ModuleNotFoundError"
**Solution:**
```bash
# Make sure virtual environment is activated
venv\Scripts\activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: "Database connection failed"
**Solution:**
- System will auto-create SQLite database
- Check write permissions in `data/` folder
- Database file: `data/database.db`

### Issue: "Microphone not detected"
**Solution:**
- Check microphone is plugged in
- Grant microphone permissions
- Test with Windows Sound Settings
- Use text mode as alternative

## Performance Tips

### Speed Up First Run
```yaml
# Edit config/config.yaml
openai:
  whisper_model: "tiny"  # Fastest, smallest (39MB)
  # Options: tiny < base < small < medium < large
```

### Reduce API Costs
```yaml
openai:
  model: "gpt-3.5-turbo"  # Cheaper than gpt-4
  temperature: 0.3  # More consistent results
```

### Offline Development
- Use SQLite (no server needed)
- Test with text input (no Whisper needed)
- Skip Power BI integration initially

## System Requirements Checklist

### Minimum Requirements
- [x] Windows 10 or later
- [x] 4GB RAM
- [x] 5GB free disk space
- [x] Internet connection (for API calls)

### Recommended Setup
- [x] Windows 11
- [x] 8GB+ RAM
- [x] 10GB+ free disk space
- [x] Stable internet connection
- [x] Good quality microphone

## Quick Commands Reference

```bash
# Navigate to project
cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system"

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run application
cd src
python main.py

# Test individual modules
python src\modules\database_handler.py
python src\modules\text_to_sql.py

# Deactivate virtual environment
deactivate
```

## Getting Help

### Check Logs
- Application logs: `logs/app.log`
- Error messages in console

### Verify Setup
```bash
# Check Python
python --version

# Check pip
pip --version

# Check installed packages
pip list

# Check OpenAI package
pip show openai
```

### Common File Locations
- Configuration: `config/config.yaml`
- Database: `data/database.db`
- Main app: `src/main.py`
- Dependencies: `requirements.txt`

## Success Indicators

You'll know everything is working when:
1. ✅ Python runs without errors
2. ✅ All dependencies install successfully
3. ✅ Database creates sample data
4. ✅ Text-to-SQL generates queries
5. ✅ Application starts in interactive mode
6. ✅ Queries execute and show results

## Next Steps After Setup

1. **Explore Sample Queries**
   - Practice with text mode first
   - Learn query patterns
   - Understand SQL output

2. **Test Voice Input**
   - Ensure quiet environment
   - Speak clearly and slowly
   - Wait for transcription

3. **Connect Your Database** (Optional)
   - Configure MySQL in config.yaml
   - Update schema information
   - Test connection

4. **Set Up Power BI** (Optional)
   - Get Power BI credentials
   - Configure in config.yaml
   - Test data push

5. **Customize for Your Needs**
   - Modify allowed operations
   - Adjust security settings
   - Add custom queries

---

**Ready to start? Follow this guide step-by-step!**

Need help? Check README.md or QUICKSTART.md for more information.
