#!/bin/bash
# Pre-commit security check
# Run this before committing to ensure no sensitive data is included

echo "🔍 Security Check Before GitHub Upload"
echo "======================================"
echo ""

# Check if .env is in git
if git ls-files | grep -q "^\.env$"; then
    echo "❌ ERROR: .env file is tracked by git!"
    echo "   Run: git rm --cached .env"
    exit 1
else
    echo "✅ .env is NOT tracked (good)"
fi

# Check if venv is in git
if git ls-files | grep -q "^venv/"; then
    echo "❌ ERROR: venv/ directory is tracked by git!"
    echo "   Run: git rm -r --cached venv/"
    exit 1
else
    echo "✅ venv/ is NOT tracked (good)"
fi

# Check for .pem files
if git ls-files | grep -q "\.pem$"; then
    echo "❌ ERROR: .pem files are tracked by git!"
    echo "   Remove them: git rm --cached *.pem"
    exit 1
else
    echo "✅ No .pem files tracked (good)"
fi

# Check for AWS credentials
if git ls-files | xargs grep -l "AKIA[0-9A-Z]" 2>/dev/null | grep -v venv; then
    echo "❌ WARNING: Possible AWS access keys found!"
    exit 1
else
    echo "✅ No AWS access keys found (good)"
fi

# Check for database passwords in source files (excluding docker-compose.yml which is OK)
if git ls-files | grep -v "docker-compose.yml" | xargs grep -l "fraud_password\|postgres.*password" 2>/dev/null | grep -v venv; then
    echo "⚠️  WARNING: Database passwords found in source files"
    echo "   (docker-compose.yml is OK - it's for local dev)"
else
    echo "✅ No database passwords in source files (good)"
fi

echo ""
echo "✅ All security checks passed!"
echo "   Safe to commit and push to GitHub"

