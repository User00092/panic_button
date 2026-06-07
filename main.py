#!/usr/bin/env python3
"""
Panic Button - Window Focus Manager
A GUI application for quick window switching and emergency focus management.

Author: Assistant
License: MIT
"""

import sys
import os
import ctypes
from helper.ui import launch_gui

def check_admin_privileges():
    """Check if the application is running with administrator privileges"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def request_admin_privileges():
    """Request administrator privileges if not already running as admin"""
    if not check_admin_privileges():
        print("⚠️  Administrator privileges recommended for optimal functionality.")
        response = input("Restart as Administrator? (y/n): ").lower().strip()
        if response in ['y', 'yes']:
            try:
                # Re-run the program with admin privileges
                ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", sys.executable, " ".join(sys.argv), None, 1
                )
                sys.exit(0)
            except Exception as e:
                print(f"Failed to restart as administrator: {e}")
                print("Continuing without administrator privileges...")
                input("Press Enter to continue...")
        else:
            print("Continuing without administrator privileges...")
            print("Note: Some hotkey features may not work properly.")
            input("Press Enter to continue...")

def main():
    """Main entry point for the application"""
    print("🆘 Panic Button - Window Focus Manager")
    print("=" * 50)
    
    try:
        # Check for admin privileges (recommended but not required)
        request_admin_privileges()
        
        # Launch the GUI
        print("Launching GUI...")
        launch_gui()
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Application interrupted by user.")
        sys.exit(0)
    except ImportError as e:
        print(f"\n❌ Missing dependencies: {e}")
        print("\nPlease install required packages:")
        print("pip install -r requirements.txt")
        input("Press Enter to exit...")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        print("\nPlease check the error details above.")
        input("Press Enter to exit...")
        sys.exit(1)

if __name__ == "__main__":
    main()
