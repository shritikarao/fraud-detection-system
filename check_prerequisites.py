#!/usr/bin/env python3
"""
Prerequisite checker - verifies you have everything needed to run the project.
"""
import subprocess
import sys
import os

def run_command(cmd, check_output=False):
    """Run a command and return success status"""
    try:
        if check_output:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, check=True)
            return True, result.stdout.strip()
        else:
            subprocess.run(cmd, shell=True, capture_output=True, check=True)
            return True, None
    except subprocess.CalledProcessError:
        return False, None
    except FileNotFoundError:
        return False, None

def check_python():
    """Check if Python 3.11+ is installed"""
    print("🐍 Checking Python...")
    success, version = run_command("python3 --version", check_output=True)
    if success:
        # Extract version number
        version_num = version.split()[1] if version else "unknown"
        major, minor = version_num.split('.')[:2]
        if int(major) >= 3 and int(minor) >= 8:
            print(f"   ✅ Python {version_num} found")
            return True
        else:
            print(f"   ⚠️  Python {version_num} found, but Python 3.8+ recommended")
            return True  # Still allow it
    else:
        print("   ❌ Python 3 not found")
        print("      Install from: https://www.python.org/downloads/")
        return False

def check_pip():
    """Check if pip is installed"""
    print("📦 Checking pip...")
    success, version = run_command("python3 -m pip --version", check_output=True)
    if success:
        print(f"   ✅ pip found")
        return True
    else:
        print("   ❌ pip not found")
        print("      Run: python3 -m ensurepip --upgrade")
        return False

def check_docker():
    """Check if Docker is installed"""
    print("🐳 Checking Docker...")
    success, version = run_command("docker --version", check_output=True)
    if success:
        print(f"   ✅ Docker found: {version}")
        return True
    else:
        print("   ❌ Docker not found")
        print("      Install from: https://www.docker.com/products/docker-desktop")
        return False

def check_docker_running():
    """Check if Docker daemon is running"""
    print("🐳 Checking if Docker is running...")
    success, _ = run_command("docker ps", check_output=False)
    if success:
        print("   ✅ Docker is running")
        return True
    else:
        print("   ❌ Docker is not running")
        print("      Start Docker Desktop (Mac/Windows) or: sudo systemctl start docker (Linux)")
        return False

def check_docker_compose():
    """Check if docker-compose is available"""
    print("🐳 Checking Docker Compose...")
    # Try both 'docker-compose' and 'docker compose'
    success1, _ = run_command("docker-compose --version", check_output=False)
    success2, _ = run_command("docker compose version", check_output=False)
    
    if success1 or success2:
        print("   ✅ Docker Compose found")
        return True
    else:
        print("   ❌ Docker Compose not found")
        print("      Docker Desktop includes it automatically")
        return False

def check_venv():
    """Check if virtual environment exists"""
    print("📁 Checking virtual environment...")
    if os.path.exists("venv"):
        print("   ✅ Virtual environment found")
        return True
    else:
        print("   ⚠️  Virtual environment not found (optional but recommended)")
        print("      Create with: python3 -m venv venv")
        return True  # Not required, just recommended

def main():
    print("=" * 60)
    print("Prerequisite Checker for Fraud Detection System")
    print("=" * 60)
    print()
    
    checks = [
        ("Python", check_python),
        ("pip", check_pip),
        ("Docker", check_docker),
        ("Docker Running", check_docker_running),
        ("Docker Compose", check_docker_compose),
        ("Virtual Environment", check_venv),
    ]
    
    results = []
    for name, check_func in checks:
        result = check_func()
        results.append((name, result))
        print()
    
    print("=" * 60)
    print("Summary:")
    print("=" * 60)
    
    all_passed = True
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status} - {name}")
        if not result:
            all_passed = False
    
    print()
    
    if all_passed:
        print("🎉 All prerequisites are met! You're ready to proceed.")
        print()
        print("Next steps:")
        print("  1. Create virtual environment: python3 -m venv venv")
        print("  2. Activate it: source venv/bin/activate (Mac/Linux) or venv\\Scripts\\activate (Windows)")
        print("  3. Install dependencies: pip install -r requirements.txt")
        print("  4. Follow GETTING_STARTED.md for complete setup")
        return 0
    else:
        print("⚠️  Some prerequisites are missing. Please install them first.")
        print("   See GETTING_STARTED.md for installation instructions.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

