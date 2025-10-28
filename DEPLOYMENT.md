# Voice AI Database System - Production Deployment Guide

## Table of Contents
1. [Quick Start](#quick-start)
2. [Prerequisites](#prerequisites)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Running in Production](#running-in-production)
6. [Email Configuration](#email-configuration)
7. [Security Best Practices](#security-best-practices)
8. [Troubleshooting](#troubleshooting)
9. [Maintenance](#maintenance)

---

## Quick Start

**For Windows (Recommended):**
```batch
# 1. Double-click start_production.bat
# 2. Configure .env file when prompted
# 3. Server will start automatically
```

**Manual Start:**
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your settings

# 3. Start production server
python production_server.py
```

---

## Prerequisites

### Required Software
- **Python 3.8+** ([Download](https://www.python.org/downloads/))
- **pip** (included with Python)
- **Git** (optional, for version control)

### System Requirements
- **RAM:** 2GB minimum (4GB+ recommended)
- **Storage:** 500MB for application + database storage
- **OS:** Windows 10+, Linux, or macOS

---

## Installation

### Step 1: Clone or Download Project
```bash
cd C:\Users\Lekhana\Desktop\College Projects\Chakri\voice_ai_system
```

### Step 2: Create Virtual Environment (Recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Create Directories
```bash
mkdir data logs uploads exports
```

---

## Configuration

### Step 1: Create Environment File
```bash
cp .env.example .env
```

### Step 2: Configure Critical Settings

Edit `.env` file and **CHANGE THESE VALUES**:

#### 🔐 Security Settings (CRITICAL)
```env
# Generate secure keys using:
# python -c "import secrets; print(secrets.token_hex(32))"

SECRET_KEY=your-generated-secret-key-here
JWT_SECRET_KEY=your-generated-jwt-key-here
```

#### 📧 Email Configuration (Required for Scheduled Queries)
```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=True
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=noreply@yourdomain.com
SMTP_FROM_NAME=Voice AI System
```

#### 🌐 Server Settings
```env
HOST=0.0.0.0          # Listen on all interfaces
PORT=5000             # Application port
FLASK_ENV=production  # Environment mode
```

#### 🔒 CORS Settings
```env
# Replace with your actual domain(s)
CORS_ORIGINS=https://yourdomain.com,https://app.yourdomain.com
```

### Step 3: Verify Configuration
```bash
# Test configuration
python production_server.py
```

Look for these messages:
- ✓ Configured (for SECRET_KEY)
- ✓ Enabled (for HTTPS Cookies, if using HTTPS)
- SMTP configured (if email is set up)

---

## Running in Production

### Option 1: Windows Batch Script (Easiest)
```batch
# Double-click or run:
start_production.bat
```

This script:
- Checks Python installation
- Creates/verifies .env file
- Sets up virtual environment
- Installs dependencies
- Starts production server

### Option 2: Manual Start
```bash
# Activate virtual environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Set environment to production
set FLASK_ENV=production  # Windows
export FLASK_ENV=production  # Linux/Mac

# Start server
python production_server.py
```

### Option 3: Background Service (Linux)

Create systemd service file `/etc/systemd/system/voiceai.service`:

```ini
[Unit]
Description=Voice AI Database System
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/path/to/voice_ai_system
Environment="FLASK_ENV=production"
ExecStart=/path/to/voice_ai_system/venv/bin/python production_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable voiceai
sudo systemctl start voiceai
sudo systemctl status voiceai
```

---

## Email Configuration

### Gmail Setup (Most Common)

1. **Enable 2-Factor Authentication**
   - Go to [Google Account Security](https://myaccount.google.com/security)
   - Turn on 2-Step Verification

2. **Generate App Password**
   - Go to [App Passwords](https://myaccount.google.com/apppasswords)
   - Select "Mail" and "Windows Computer"
   - Copy the 16-character password

3. **Configure .env**
   ```env
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USE_TLS=True
   SMTP_USERNAME=your-email@gmail.com
   SMTP_PASSWORD=xxxx-xxxx-xxxx-xxxx  # 16-char app password
   SMTP_FROM_EMAIL=your-email@gmail.com
   ```

### Alternative Email Providers

#### SendGrid
```env
SMTP_SERVER=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USERNAME=apikey
SMTP_PASSWORD=your-sendgrid-api-key
```

#### Amazon SES
```env
SMTP_SERVER=email-smtp.us-east-1.amazonaws.com
SMTP_PORT=587
SMTP_USERNAME=your-ses-smtp-username
SMTP_PASSWORD=your-ses-smtp-password
```

#### Outlook/Office 365
```env
SMTP_SERVER=smtp-mail.outlook.com
SMTP_PORT=587
SMTP_USERNAME=your-email@outlook.com
SMTP_PASSWORD=your-password
```

### Testing Email
Create a test schedule in the application and use "Run Now" to verify email delivery.

---

## Security Best Practices

### 1. Use Strong Secret Keys
```bash
# Generate secure keys
python -c "import secrets; print(secrets.token_hex(32))"
```

### 2. Enable HTTPS (Production)
- Obtain SSL certificate (Let's Encrypt recommended)
- Configure reverse proxy (nginx/Apache)
- Set `SESSION_COOKIE_SECURE=True` in .env

### 3. Restrict CORS Origins
```env
# BAD (allows all origins)
CORS_ORIGINS=*

# GOOD (specific domains)
CORS_ORIGINS=https://yourdomain.com,https://app.yourdomain.com
```

### 4. Configure Rate Limiting
```env
RATE_LIMIT_ENABLED=True
RATE_LIMIT_DEFAULT=60 per minute
RATE_LIMIT_LOGIN=3 per minute
```

### 5. Secure File Permissions
```bash
# Linux/Mac
chmod 600 .env          # Only owner can read/write
chmod 700 logs/         # Only owner can access logs
chmod 700 data/         # Only owner can access database
```

### 6. Regular Backups
```bash
# Backup database
cp data/database.db backups/database_$(date +%Y%m%d).db

# Automated backup (Linux cron)
0 2 * * * cp /path/to/data/database.db /path/to/backups/database_$(date +\%Y\%m\%d).db
```

---

## Troubleshooting

### Server Won't Start

**Issue:** `ModuleNotFoundError`
```bash
# Solution: Install dependencies
pip install -r requirements.txt
```

**Issue:** `Port 5000 already in use`
```bash
# Solution 1: Change port in .env
PORT=8080

# Solution 2: Kill existing process (Windows)
netstat -ano | findstr :5000
taskkill /PID <pid> /F

# Solution 2: Kill existing process (Linux/Mac)
lsof -ti:5000 | xargs kill -9
```

**Issue:** `SECRET_KEY is set to default value!`
```bash
# Solution: Generate and set secure key in .env
python -c "import secrets; print(secrets.token_hex(32))"
# Copy output to SECRET_KEY in .env
```

### Email Not Sending

**Issue:** SMTP Authentication Failed
- Verify SMTP credentials in .env
- For Gmail: Use App Password, not regular password
- Check 2FA is enabled (Gmail requirement)

**Issue:** Connection Timeout
- Verify SMTP_SERVER and SMTP_PORT
- Check firewall allows outbound port 587/465
- Try different SMTP provider

### Database Issues

**Issue:** Database locked
```bash
# Check for multiple instances running
# Kill all instances and restart

# Windows
taskkill /IM python.exe /F
start_production.bat

# Linux/Mac
pkill -f production_server.py
python production_server.py
```

**Issue:** Corrupted database
```bash
# Restore from backup
cp backups/database_latest.db data/database.db
```

### Performance Issues

**Issue:** Slow query execution
- Check `QUERY_TIMEOUT` setting in .env
- Optimize database queries
- Consider PostgreSQL for production

**Issue:** High memory usage
- Reduce `MAX_QUERY_RESULTS` in .env
- Limit concurrent requests with rate limiting
- Increase server resources

---

## Maintenance

### Viewing Logs
```bash
# Real-time log viewing (Linux/Mac)
tail -f logs/app.log

# Windows
Get-Content logs\app.log -Wait -Tail 50
```

### Database Backup
```bash
# Manual backup
python -c "import shutil, datetime; shutil.copy('data/database.db', f'backups/db_{datetime.datetime.now().strftime(\"%Y%m%d_%H%M%S\")}.db')"
```

### Updating Application
```bash
# 1. Stop server (Ctrl+C)

# 2. Backup database
cp data/database.db backups/backup_$(date +%Y%m%d).db

# 3. Pull updates (if using Git)
git pull

# 4. Update dependencies
pip install -r requirements.txt --upgrade

# 5. Restart server
python production_server.py
```

### Monitoring

**Check Server Status:**
```bash
# Windows
tasklist | findstr python

# Linux/Mac
ps aux | grep production_server
```

**Check Disk Space:**
```bash
# Check database size
# Windows
dir data\database.db

# Linux/Mac
du -h data/database.db
```

**Check Logs:**
- Application logs: `logs/app.log`
- Check for errors: `grep ERROR logs/app.log`
- Check warnings: `grep WARNING logs/app.log`

---

## Production Checklist

Before going live, verify:

- [ ] Strong `SECRET_KEY` and `JWT_SECRET_KEY` configured
- [ ] SMTP credentials configured and tested
- [ ] CORS_ORIGINS set to actual domain(s)
- [ ] `FLASK_ENV=production` in .env
- [ ] `SESSION_COOKIE_SECURE=True` if using HTTPS
- [ ] Rate limiting enabled
- [ ] Database backed up
- [ ] Logs directory created with proper permissions
- [ ] Server accessible on configured port
- [ ] Email sending tested with scheduled query
- [ ] HTTPS/SSL configured (recommended)
- [ ] Firewall rules configured
- [ ] Backup strategy in place

---

## Support & Resources

- **Configuration:** See `.env.example` for all available settings
- **API Documentation:** Available at `/api/docs` (if enabled)
- **Logs:** Check `logs/app.log` for detailed information

---

## Quick Reference

### Start Server
```bash
python production_server.py
```

### Stop Server
```
Ctrl+C
```

### View Logs
```bash
tail -f logs/app.log  # Linux/Mac
Get-Content logs\app.log -Wait -Tail 50  # Windows
```

### Check Status
```bash
curl http://localhost:5000/health  # If health endpoint exists
```

### Backup Database
```bash
cp data/database.db backups/backup_$(date +%Y%m%d).db
```

---

**Your Voice AI Database System is ready for production!** 🚀

For additional help, check the logs at `logs/app.log` or review the configuration in `.env`.
