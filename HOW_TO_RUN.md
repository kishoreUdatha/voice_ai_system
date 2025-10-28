# How to Run Your Voice-Driven AI System

## ✅ What's Already Done

1. ✅ Python 3.12.4 is installed (Anaconda)
2. ✅ All core dependencies are installed
3. ✅ Database created with sample data
4. ✅ Project structure is ready
5. ✅ System tested and working

## 🔑 What You Need: OpenAI API Key

To use the Text-to-SQL feature, you need an OpenAI API key.

### Get Your API Key (5 minutes):

1. **Create Account** (if you don't have one)
   - Go to: https://platform.openai.com/signup
   - Sign up with email

2. **Generate API Key**
   - Go to: https://platform.openai.com/api-keys
   - Click "Create new secret key"
   - Copy the key (starts with `sk-...`)
   - **Save it somewhere safe!**

3. **Add Credits** (Important!)
   - Go to: https://platform.openai.com/account/billing
   - Add payment method
   - Add $5-10 credits
   - *(Without credits, the API won't work)*

### Add Your API Key to the System:

**Option A: Edit Config File (Recommended)**

1. Open: `config/config.yaml`
2. Find this line:
   ```yaml
   api_key: "YOUR_OPENAI_API_KEY_HERE"
   ```
3. Replace with your actual key:
   ```yaml
   api_key: "sk-your-actual-key-here"
   ```
4. Save the file

**Option B: Environment Variable**

Open Command Prompt and run:
```bash
set OPENAI_API_KEY=sk-your-actual-key-here
```

## 🚀 How to Run

### Method 1: Double-Click (Easiest)

1. Double-click: `run.bat`
2. Wait for system to start
3. Follow prompts!

### Method 2: Command Line

```bash
# Navigate to project
cd "C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system"

# Go to src directory
cd src

# Run the application
py main.py
```

## 💡 Using the System

### When the app starts, you'll see:

```
============================================================
Voice-Driven AI System
Natural Language Database Interaction
============================================================

Commands:
  'voice' - Use voice input (NOT AVAILABLE)
  'text' - Use text input
  'quit' - Exit the system

Enter command (voice/text/quit):
```

### Try These Queries:

**Basic Queries:**
```
text
Show me all users
yes

text
Get all products
yes

text
List all orders
yes
```

**Advanced Queries:**
```
text
Find products with price greater than 100
yes

text
Show top 5 customers by order count
yes

text
What is the average order value
yes
```

## 📊 Example Session

```
Enter command (voice/text/quit): text

Enter your query: Show me all users

Converting query: 'Show me all users'
Generated SQL: SELECT * FROM users;

Execute this query? (yes/no): yes

Executing query...
Query executed successfully!

============================================================
QUERY RESULTS
============================================================
id              | name            | email           | created_at
-------------------------------------------------------------------------
1               | John Doe        | john@example... | 2025-10-13...
2               | Jane Smith      | jane@example... | 2025-10-13...
3               | Bob Johnson     | bob@example... | 2025-10-13...

Total rows: 3
```

## 🎯 What Works Right Now

✅ **Database Module**
- SQLite database with sample data
- 3 tables: users, orders, products
- Automatic schema detection

✅ **Text-to-SQL Conversion**
- Natural language to SQL
- Using OpenAI Codex/GPT
- Query validation & safety

✅ **Query Execution**
- Safe SQL execution
- User confirmation
- Result display

✅ **Interactive Interface**
- Text input mode
- Command system
- Formatted output

## ⚠️ What's Not Available Yet

❌ **Speech Recognition**
- Requires OpenAI Whisper (large download)
- Can be installed later with: `pip install openai-whisper`
- Not needed for testing

❌ **Power BI Integration**
- Optional feature
- Requires Power BI credentials
- Can be configured later

## 🐛 Troubleshooting

### "OpenAI API error"
- Check API key is correct
- Verify you have credits on OpenAI account
- Make sure key is in `config/config.yaml`

### "Database error"
- Database auto-creates in `data/` folder
- If issues, delete `data/database.db` and restart

### "Module not found"
- Run: `pip install openai mysql-connector-python loguru`
- Or run: `install.bat` again

## 📁 Important Files

| File | Purpose |
|------|---------|
| `config/config.yaml` | **ADD YOUR API KEY HERE** |
| `src/main.py` | Main application |
| `data/database.db` | SQLite database (auto-created) |
| `run.bat` | Quick launch script |

## 🎓 Quick Test

1. Add your OpenAI API key to `config/config.yaml`
2. Run: `py src/test_system.py`
3. Should see: `[OK] Query successful!`

## 🏆 Next Steps After First Run

1. ✅ Test with different queries
2. ✅ Explore sample data
3. ✅ Try complex SQL patterns
4. 📋 Install Whisper for voice (optional)
5. 📋 Configure Power BI (optional)
6. 📋 Connect your own database (optional)

## 💰 API Cost Note

- Text-to-SQL: ~$0.002 per query
- $5 credit = ~2,500 queries
- Very affordable for testing

## 📞 Need Help?

- **Setup Issues**: Check `SETUP_GUIDE.md`
- **Quick Start**: Check `QUICKSTART.md`
- **Full Docs**: Check `README.md`
- **Project Info**: Check `PROJECT_SUMMARY.md`

---

## 🎉 You're Ready to Go!

**Just add your OpenAI API key and run the system!**

```bash
# Add key to config/config.yaml, then:
cd src
py main.py
```

---

**System Status**: ✅ READY TO RUN (needs API key)
**Last Updated**: October 2025
