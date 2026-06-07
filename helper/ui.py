import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import threading
import time
import json
import os
from .actions import get_window_info, focus_window_by_info
from .ctk import CTkWindowSeparator
import keyboard
import win32gui
import win32con
import sys
import ctypes

# Set appearance mode and color theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class PanicButtonGUI:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Panic Button - Window Focus Manager")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # Set minimum window size for usability
        self.root.minsize(600, 500)
        
        # Application state
        self.saved_window: dict | None = None
        self.active_hotkeys: list[str] = []
        self.is_monitoring: bool = False
        self.config_file = "config.json"
        self.console_hwnd: int | None = None
        self.notice_accepted: bool | None = None
        self.help_window: ctk.CTkToplevel | None = None
        
        # Default hotkeys
        self.default_hotkeys = {
            "select_window": "ctrl+alt+s",
            "focus_window": "ctrl+alt+f",
            "quit": "ctrl+alt+q"
        }
        
        # Default settings
        self.settings = {
            "auto_start": False,
            "minimize_tray": False,
            "hide_terminal": False
        }
        
        self.load_config()
        self.setup_ui()
        self.center_window()
        
        if not self.notice_accepted:
            self.force_accept_notice()
        
        # Protocol for window closing
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Apply terminal visibility setting after UI is ready
        self.root.after(1, self.apply_terminal_visibility)
        
        # Auto-start monitoring if enabled
        if self.settings.get("auto_start", False):
            self.root.after(1, self.start_monitoring)
        
        
        
    def get_console_window(self):
        """Get the console window handle"""
        if self.console_hwnd is None:
            try:
                self.console_hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            except Exception as e:
                print(f"Error getting console window: {e}")
                return None
        return self.console_hwnd
        
    def hide_terminal(self):
        """Hide the console/terminal window"""
        try:
            console_hwnd = self.get_console_window()
            if console_hwnd:
                win32gui.ShowWindow(console_hwnd, win32con.SW_HIDE)
                return True
        except Exception as e:
            print(f"Error hiding terminal: {e}")
        return False
        
    def show_terminal(self):
        """Show the console/terminal window"""
        try:
            console_hwnd = self.get_console_window()
            if console_hwnd:
                win32gui.ShowWindow(console_hwnd, win32con.SW_SHOW)
                return True
        except Exception as e:
            print(f"Error showing terminal: {e}")
        return False
        
    def apply_terminal_visibility(self):
        """Apply the terminal visibility setting"""
        if self.settings.get("hide_terminal", False):
            self.hide_terminal()
            
    def get_all_windows(self):
        """Get information about all visible windows"""
        windows = []
        
        def enum_callback(hwnd, extra):
            if win32gui.IsWindowVisible(hwnd):
                try:
                    window_info = get_window_info(hwnd)
                    if window_info and window_info['window_title'].strip():
                        # Filter out empty titles and system windows
                        if (window_info['window_title'] and 
                            len(window_info['window_title'].strip()) > 0 and
                            window_info['window_title'] != "Program Manager"):
                            window_info['hwnd'] = hwnd
                            windows.append(window_info)
                except Exception as e:
                    pass  # Skip windows that cause errors
            return True
        
        try:
            win32gui.EnumWindows(enum_callback, None)
            # Sort by window title for easier browsing
            windows.sort(key=lambda x: x['window_title'].lower())
        except Exception as e:
            print(f"Error enumerating windows: {e}")
        
        return windows
        
    def show_window_chooser(self):
        """Show a popup window to choose from all available windows"""
        try:
            # Create the chooser window
            chooser = ctk.CTkToplevel(self.root)
            chooser.title("Choose Window to Save")
            chooser.geometry("700x550")
            chooser.attributes('-topmost', True)
            chooser.resizable(True, True)

            # Center the chooser
            chooser.update_idletasks()
            x = (chooser.winfo_screenwidth() // 2) - (700 // 2)
            y = (chooser.winfo_screenheight() // 2) - (550 // 2)
            chooser.geometry(f"700x550+{x}+{y}")

            # Title
            title_label = ctk.CTkLabel(
                chooser,
                text="Select a window to save:",
                font=ctk.CTkFont(size=16, weight="bold")
            )
            title_label.pack(pady=(20, 10))

            # Fetch windows
            all_windows = self.get_all_windows()

            if not all_windows:
                error_label = ctk.CTkLabel(
                    chooser,
                    text="No windows found!",
                    font=ctk.CTkFont(size=14),
                    text_color="red"
                )
                error_label.pack(pady=50)
                ctk.CTkButton(
                    chooser,
                    text="Close",
                    command=chooser.destroy,
                    height=40
                ).pack(pady=20)
                return

            # ---------------------------
            # 🔍 SEARCH BAR
            # ---------------------------
            search_var = ctk.StringVar()

            def filter_windows(*args):
                query = search_var.get().lower()
                filtered = [
                    w for w in all_windows
                    if query in w['window_title'].lower()
                    or query in w['process_name'].lower()
                    or query in str(w['pid'])
                    or query in w['class_name'].lower()
                ]
                refresh_window_list(filtered)

            search_bar = ctk.CTkEntry(
                chooser,
                placeholder_text="Search windows...",
                textvariable=search_var,
                height=35
            )
            search_bar.pack(fill="x", padx=20, pady=(0, 10))
            search_var.trace_add("write", filter_windows)

            # Scrollable frame
            scroll_frame = ctk.CTkScrollableFrame(chooser)
            scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)

            selected_window = {'info': None}

            def select_window(window_info):
                selected_window['info'] = window_info
                chooser.destroy()
                self.save_selected_window(window_info)

            # ---------------------------
            # 🧰 FUNCTION TO BUILD LIST
            # ---------------------------
            def refresh_window_list(window_list):
                # Clear existing content
                for widget in scroll_frame.winfo_children():
                    widget.destroy()

                for i, window in enumerate(window_list, 1):
                    window_frame = ctk.CTkFrame(scroll_frame)
                    window_frame.pack(fill="x", padx=5, pady=3)

                    # Shorten long titles
                    title_text = window['window_title'][:50] + "..." \
                        if len(window['window_title']) > 50 \
                        else window['window_title']

                    info_text = (
                        f"🪟 {title_text}\n"
                        f"📁 {window['process_name']} (PID: {window['pid']})\n"
                        f"🏷️ Class: {window['class_name']}"
                    )

                    info_label = ctk.CTkLabel(
                        window_frame,
                        text=info_text,
                        font=ctk.CTkFont(size=14),
                        justify="left",
                        anchor="w"
                    )
                    info_label.pack(side="left", padx=10, pady=5, fill="x", expand=True)

                    # Save button
                    ctk.CTkButton(
                        window_frame,
                        text="💾 Save",
                        command=lambda w=window: select_window(w),
                        width=80,
                        height=30,
                        fg_color="#2B8A3E",
                        hover_color="#1C5E26"
                    ).pack(side="right", padx=10, pady=5)

                    # optional separator
                    if i != len(window_list):
                        try:
                            separator = CTkWindowSeparator(scroll_frame)
                            separator.pack(fill="x", padx=5, pady=3, expand=True)
                        except:
                            pass

            # Initial population
            refresh_window_list(all_windows)

            # ---------------------------
            # Bottom buttons
            # ---------------------------
            bottom_frame = ctk.CTkFrame(chooser)
            bottom_frame.pack(fill="x", padx=20, pady=(0, 20))

            ctk.CTkButton(
                bottom_frame,
                text="🔄 Refresh List",
                command=lambda: (chooser.destroy(), self.show_window_chooser()),
                height=40
            ).pack(side="left", padx=10)

            ctk.CTkButton(
                bottom_frame,
                text="❌ Cancel",
                command=chooser.destroy,
                height=40,
                fg_color="#C92A2A",
                hover_color="#A61E1E"
            ).pack(side="right", padx=10)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to show window chooser: {e}")

            
    def save_selected_window(self, window_info):
        """Save a selected window from the chooser"""
        try:
            # Check if window already exists
            if (self.saved_window and self.saved_window['process_name'] == window_info['process_name'] and
                self.saved_window['class_name'] == window_info['class_name']):
                messagebox.showinfo("Info", "This window is already saved!")
                return
                    
            # Add timestamp and save
            window_info['saved_at'] = time.strftime("%Y-%m-%d %H:%M:%S")
            # Remove hwnd as it's not JSON serializable and not needed for storage
            if 'hwnd' in window_info:
                del window_info['hwnd']
            
            self.saved_window = window_info.copy()
            self.save_config()
            self.refresh_windows_list()
            messagebox.showinfo("Success", f"Window '{window_info['window_title']}' saved successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save window: {e}")
            
    def toggle_terminal_visibility(self):
        """Toggle terminal visibility and save setting"""
        try:
            hide_terminal = self.hide_terminal_var.get()
            self.settings["hide_terminal"] = hide_terminal
            
            if hide_terminal:
                success = self.hide_terminal()
                if success:
                    messagebox.showinfo("Terminal Hidden", "Terminal window has been hidden.")
                else:
                    messagebox.showwarning("Warning", "Could not hide terminal window.")
                    self.hide_terminal_var.set(False)
                    self.settings["hide_terminal"] = False
            else:
                success = self.show_terminal()
                if success:
                    messagebox.showinfo("Terminal Shown", "Terminal window is now visible.")
                else:
                    messagebox.showwarning("Warning", "Could not show terminal window.")
                    
            # Save the setting
            self.save_config()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to toggle terminal visibility: {e}")
            # Reset checkbox to previous state
            self.hide_terminal_var.set(not self.hide_terminal_var.get())
            
    def save_advanced_settings(self):
        """Save advanced settings when checkboxes are toggled"""
        try:
            self.settings["auto_start"] = self.auto_start_var.get()
            self.settings["minimize_tray"] = self.minimize_tray_var.get()
            self.save_config()
        except Exception as e:
            print(f"Error saving advanced settings: {e}")
        
    def setup_ui(self):
        """Setup the main user interface"""
        # Main scrollable container
        self.main_scroll_frame = ctk.CTkScrollableFrame(
            self.root, 
            corner_radius=10,
            fg_color="transparent"
        )
        self.main_scroll_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Content frame within scrollable area
        content_frame = ctk.CTkFrame(self.main_scroll_frame, corner_radius=10)
        content_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Title
        title_label = ctk.CTkLabel(
            content_frame, 
            text="Panic Button - Window Focus Manager",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=(20, 10))
        
        # Status indicator
        self.status_frame = ctk.CTkFrame(content_frame, height=50)
        self.status_frame.pack(fill="x", padx=20, pady=10)
        
        self.status_label = ctk.CTkLabel(
            self.status_frame,
            text="● Monitoring: Inactive",
            font=ctk.CTkFont(size=14),
            text_color="red"
        )
        self.status_label.pack(pady=15)
        
        # Create notebook for tabs
        self.setup_tabs(content_frame)
        
        # Bottom control panel
        self.setup_bottom_controls(content_frame)
        
    def setup_tabs(self, parent):
        """Setup tabbed interface"""
        # Create tabview with responsive sizing
        self.tabview = ctk.CTkTabview(parent)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Add tabs
        self.tabview.add("Quick Actions")
        self.tabview.add("Saved Window")
        self.tabview.add("Hotkey Settings")
        self.tabview.add("Advanced")
        
        # Setup each tab
        self.setup_quick_actions_tab()
        self.setup_saved_windows_tab()
        self.setup_hotkey_settings_tab()
        self.setup_advanced_tab()
        
    def setup_quick_actions_tab(self):
        """Setup the quick actions tab"""
        tab = self.tabview.tab("Quick Actions")
        
        # Quick action buttons frame
        buttons_frame = ctk.CTkFrame(tab)
        buttons_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Instructions for window selection
        instruction_frame = ctk.CTkFrame(buttons_frame)
        instruction_frame.pack(fill="x", pady=(0, 20))
        
        instruction_label = ctk.CTkLabel(
            instruction_frame,
            text="💡 Use 'Choose from List' to browse and select any window to save for quick access.",
            font=ctk.CTkFont(size=12),
            wraplength=600
        )
        instruction_label.pack(pady=15)
        
        # Quick action buttons
        action_buttons_frame = ctk.CTkFrame(buttons_frame)
        action_buttons_frame.pack(fill="x", pady=10)
        
        # Choose window from list button
        choose_btn = ctk.CTkButton(
            action_buttons_frame,
            text="📋 Choose from List",
            command=self.show_window_chooser,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#2B8A3E",
            hover_color="#1C5E26"
        )
        choose_btn.pack(pady=10, padx=20, fill="x")
        
    def setup_saved_windows_tab(self):
        """Setup the saved windows management tab"""
        tab = self.tabview.tab("Saved Window")
        
        # Controls frame
        controls_frame = ctk.CTkFrame(tab)
        controls_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(
            controls_frame,
            text="Managed Windows",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=10)
        
        # Scrollable frame for windows list
        self.windows_scroll_frame = ctk.CTkScrollableFrame(tab)
        self.windows_scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.refresh_windows_list()
        
    def setup_hotkey_settings_tab(self):
        """Setup hotkey configuration tab"""
        tab = self.tabview.tab("Hotkey Settings")
        
        settings_frame = ctk.CTkFrame(tab)
        settings_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(
            settings_frame,
            text="Hotkey Configuration",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(10, 20))
        
        # Hotkey entries
        self.hotkey_entries = {}
        
        for action, default_key in self.default_hotkeys.items():
            row_frame = ctk.CTkFrame(settings_frame)
            row_frame.pack(fill="x", padx=20, pady=5)
            
            # Label
            label_text = action.replace("_", " ").title()
            ctk.CTkLabel(
                row_frame,
                text=f"{label_text}:",
                font=ctk.CTkFont(size=14),
                width=150
            ).pack(side="left", padx=(10, 20), pady=10)
            
            # Entry
            entry = ctk.CTkEntry(
                row_frame,
                placeholder_text=default_key,
                font=ctk.CTkFont(size=12),
                width=200
            )
            entry.pack(side="left", padx=10, pady=10)
            entry.insert(0, self.default_hotkeys.get(action, default_key))
            self.hotkey_entries[action] = entry
            
            # Test button
            test_btn = ctk.CTkButton(
                row_frame,
                text="Test",
                command=lambda a=action: self.test_hotkey(a),
                width=60,
                height=30
            )
            test_btn.pack(side="left", padx=10, pady=10)
        
        # Save hotkeys button
        save_hotkeys_btn = ctk.CTkButton(
            settings_frame,
            text="💾 Save Hotkey Settings",
            command=self.save_hotkey_settings,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        save_hotkeys_btn.pack(pady=20)
        
    def setup_advanced_tab(self):
        """Setup advanced settings tab"""
        tab = self.tabview.tab("Advanced")
        
        advanced_frame = ctk.CTkFrame(tab)
        advanced_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(
            advanced_frame,
            text="Advanced Settings",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(10, 20))
        
        # Auto-start option
        self.auto_start_var = tk.BooleanVar()
        self.auto_start_var.set(self.settings.get("auto_start", False))
        auto_start_cb = ctk.CTkCheckBox(
            advanced_frame,
            text="Start monitoring automatically on launch",
            variable=self.auto_start_var,
            command=self.save_advanced_settings,
            font=ctk.CTkFont(size=14)
        )
        auto_start_cb.pack(pady=10, padx=20, anchor="w")
        
        # Minimize to tray option
        self.minimize_tray_var = tk.BooleanVar()
        self.minimize_tray_var.set(self.settings.get("minimize_tray", False))
        minimize_tray_cb = ctk.CTkCheckBox(
            advanced_frame,
            text="Minimize to system tray",
            variable=self.minimize_tray_var,
            command=self.save_advanced_settings,
            font=ctk.CTkFont(size=14)
        )
        # minimize_tray_cb.pack(pady=10, padx=20, anchor="w")

        # Hide Terminal option
        self.hide_terminal_var = tk.BooleanVar()
        self.hide_terminal_var.set(self.settings.get("hide_terminal", False))
        hide_terminal_cb = ctk.CTkCheckBox(
            advanced_frame,
            text="Hide Terminal Window",
            variable=self.hide_terminal_var,
            command=self.toggle_terminal_visibility,
            font=ctk.CTkFont(size=14)
        )
        hide_terminal_cb.pack(pady=10, padx=20, anchor="w")
        
        # Clear all data button
        clear_btn = ctk.CTkButton(
            advanced_frame,
            text="🗑️ Clear All Saved Data",
            command=self.clear_all_data,
            height=40,
            fg_color="#C92A2A",
            hover_color="#A61E1E"
        )
        clear_btn.pack(pady=20)
        
        # Admin check display
        admin_frame = ctk.CTkFrame(advanced_frame)
        admin_frame.pack(fill="x", padx=20, pady=20)
        
        admin_status = "✅ Running with Administrator privileges" if self.is_admin() else "⚠️ Not running as Administrator"
        admin_color = "green" if self.is_admin() else "orange"
        
        ctk.CTkLabel(
            admin_frame,
            text=admin_status,
            font=ctk.CTkFont(size=12),
            text_color=admin_color
        ).pack(pady=10)
        
        if not self.is_admin():
            restart_admin_btn = ctk.CTkButton(
                admin_frame,
                text="🔒 Restart as Administrator",
                command=self.restart_as_admin,
                height=35
            )
            restart_admin_btn.pack(pady=5)
        
    def setup_bottom_controls(self, parent):
        """Setup bottom control panel"""
        controls_frame = ctk.CTkFrame(parent)
        controls_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        # Monitoring toggle
        self.monitor_btn = ctk.CTkButton(
            controls_frame,
            text="▶️ Start Monitoring",
            command=self.toggle_monitoring,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#2B8A3E",
            hover_color="#1C5E26"
        )
        self.monitor_btn.pack(side="left", padx=20, pady=15, fill="x", expand=True)
        
        # Help button
        help_btn = ctk.CTkButton(
            controls_frame,
            text="❓ Help",
            command=self.show_help,
            height=50,
            width=100
        )
        help_btn.pack(side="right", padx=20, pady=15)
    
    def force_accept_notice(self):
        """Force accept the notice"""
        def worker():
            while not self.notice_accepted:
                if not self.help_window or not self.help_window.winfo_exists():
                    self.show_help()
                time.sleep(1)
        
        threading.Thread(target=worker).start()
        
    def center_window(self):
        """Center the window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        
    def is_admin(self):
        """Check if running with admin privileges"""
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except:
            return False
            
    def restart_as_admin(self):
        """Restart the application with admin privileges"""
        try:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
            self.root.quit()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to restart as admin: {e}")
            
    def load_config(self):
        """Load configuration from file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    saved_hotkeys = config.get('hotkeys', {})
                    self.default_hotkeys.update(saved_hotkeys)
                    self.settings.update(config.get('settings', {}))
                    self.notice_accepted = config.get('notice', {}).get('accepted', False)
        except Exception as e:
            print(f"Error loading config: {e}")
            
    def save_config(self):
        """Save configuration to file"""
        try:
            config = {
                'hotkeys': self.default_hotkeys,
                'settings': self.settings,
                'notice': {
                    'accepted': self.notice_accepted
                }
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")

        
    def refresh_windows_list(self):
        """Refresh the saved windows list display"""
        # Clear existing widgets
        for widget in self.windows_scroll_frame.winfo_children():
            widget.destroy()
            
        if not self.saved_window:
            no_windows_label = ctk.CTkLabel(
                self.windows_scroll_frame,
                text="No windows saved yet. Use the Quick Actions tab to save windows.",
                font=ctk.CTkFont(size=14),
                text_color="gray"
            )
            no_windows_label.pack(pady=50)
            return
            
        # Handle single saved window (not a list)
        window = self.saved_window
        window_frame = ctk.CTkFrame(self.windows_scroll_frame)
        window_frame.pack(fill="x", padx=10, pady=5)
        
        # Window info
        info_text = f"🪟 {window['window_title']}\n"
        info_text += f"📁 {window['process_name']}\n"
        info_text += f"🕐 Saved: {window.get('saved_at', 'Unknown')}"
        
        info_label = ctk.CTkLabel(
            window_frame,
            text=info_text,
            font=ctk.CTkFont(size=12),
            justify="left"
        )
        info_label.pack(side="left", padx=10, pady=10, fill="x", expand=True)
        
        # Buttons frame
        buttons_frame = ctk.CTkFrame(window_frame)
        buttons_frame.pack(side="right", padx=10, pady=10)
        
        # Focus button
        focus_btn = ctk.CTkButton(
            buttons_frame,
            text="🎯 Focus",
            command=lambda: focus_window_by_info(self.saved_window),
            width=80,
            height=30,
            fg_color="#2B8A3E",
            hover_color="#1C5E26"
        )
        focus_btn.pack(side="left", padx=5)
        
        # Delete button
        delete_btn = ctk.CTkButton(
            buttons_frame,
            text="🗑️",
            command=lambda: self.delete_window(),
            width=40,
            height=30,
            fg_color="#C92A2A",
            hover_color="#A61E1E"
        )
        delete_btn.pack(side="left", padx=5)
            
    def delete_window(self):
        """Delete a window from the saved list"""
        try:
            self.saved_window = None
            self.save_config()
            self.refresh_windows_list()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete window: {e}")
            
    def toggle_monitoring(self):
        """Toggle hotkey monitoring"""
        if self.is_monitoring:
            self.stop_monitoring()
        else:
            self.start_monitoring()
            
    def start_monitoring(self):
        """Start hotkey monitoring"""
        try:
            # Clear existing hotkeys
            self.stop_monitoring()
            
            # Register new hotkeys
            keyboard.add_hotkey(self.default_hotkeys['select_window'], self.hotkey_select_window)
            keyboard.add_hotkey(self.default_hotkeys['focus_window'], self.hotkey_focus_window)
            keyboard.add_hotkey(self.default_hotkeys['quit'], self.hotkey_quit)
            
            self.is_monitoring = True
            self.monitor_btn.configure(
                text="⏸️ Stop Monitoring",
                fg_color="#C92A2A",
                hover_color="#A61E1E"
            )
            self.status_label.configure(
                text="● Monitoring: Active",
                text_color="green"
            )
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start monitoring: {e}")
            
    def stop_monitoring(self):
        """Stop hotkey monitoring"""
        try:
            keyboard.unhook_all_hotkeys()
            self.is_monitoring = False
            self.monitor_btn.configure(
                text="▶️ Start Monitoring",
                fg_color="#2B8A3E",
                hover_color="#1C5E26"
            )
            self.status_label.configure(
                text="● Monitoring: Inactive",
                text_color="red"
            )
        except Exception as e:
            print(f"Error stopping monitoring: {e}")
            
    def hotkey_select_window(self):
        """Hotkey callback for selecting current window"""
        threading.Thread(target=self._hotkey_select_window, daemon=True).start()
        
    def _hotkey_select_window(self):
        """Background thread for selecting window"""
        try:
            hwnd = win32gui.GetForegroundWindow()
            window_info = get_window_info(hwnd)
            if window_info:
                window_info['saved_at'] = time.strftime("%Y-%m-%d %H:%M:%S")
                self.saved_window = window_info
                self.save_config()
                # Update UI in main thread
                self.root.after(0, self.refresh_windows_list)
        except Exception as e:
            print(f"Error in hotkey select: {e}")
            
    def hotkey_focus_window(self):
        """Hotkey callback for focusing last saved window"""
        threading.Thread(target=self._hotkey_focus_window, daemon=True).start()
        
    def _hotkey_focus_window(self):
        """Background thread for focusing window"""
        try:
            if self.saved_window:
                focus_window_by_info(self.saved_window)
        except Exception as e:
            print(f"Error in hotkey focus: {e}")
            
    def hotkey_emergency_focus(self):
        """Hotkey callback for emergency focus"""
        threading.Thread(target=self._hotkey_emergency_focus, daemon=True).start()
            
    def hotkey_quit(self):
        """Hotkey callback for quitting application"""
        self.root.after(0, self.on_closing)
        
    def test_hotkey(self, action):
        """Test a hotkey configuration"""
        try:
            hotkey = self.hotkey_entries[action].get().strip()
            if not hotkey:
                messagebox.showwarning("Warning", "Please enter a hotkey combination")
                return
                
            # Test the hotkey
            keyboard.add_hotkey(hotkey, lambda: None)
            keyboard.remove_hotkey(hotkey)
            messagebox.showinfo("Success", f"Hotkey '{hotkey}' is valid!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Invalid hotkey: {e}")
            
    def save_hotkey_settings(self):
        """Save hotkey configuration"""
        try:
            new_hotkeys = {}
            for action, entry in self.hotkey_entries.items():
                hotkey = entry.get().strip()
                if hotkey:
                    # Test the hotkey
                    keyboard.add_hotkey(hotkey, lambda: None)
                    keyboard.remove_hotkey(hotkey)
                    new_hotkeys[action] = hotkey
                    
            self.default_hotkeys.update(new_hotkeys)
            self.save_config()
            
            # Restart monitoring if it was active
            if self.is_monitoring:
                self.start_monitoring()
                
            messagebox.showinfo("Success", "Hotkey settings saved!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save hotkeys: {e}")
            
    def clear_all_data(self):
        """Clear all saved data"""
        if messagebox.askyesno("Confirm Clear", "This will delete all saved windows and reset settings. Continue?"):
            self.saved_window = None
            self.save_config()
            self.refresh_windows_list()
            messagebox.showinfo("Success", "All data cleared!")
            
    def show_help(self):
        """Show help dialog"""
        help_text = """
🆘 Panic Button - Help

QUICK START:
1. Click 'Start Monitoring' to enable hotkeys
2. Use 'Choose from List' to select and save an important window

DEFAULT HOTKEYS:
• Ctrl+Alt+S: Save current window
• Ctrl+Alt+F: Focus last saved window 
• Ctrl+Alt+Q: Quit application

ADVANCED SETTINGS:
• Auto-start monitoring: Enable monitoring on startup
• Minimize to system tray: Hide to tray (future feature)
• Hide Terminal Window: Hide console for cleaner experience

TIPS:
• Run as Administrator for best results
• Test hotkeys before relying on them
• Hide terminal window for cleaner UI experience

TROUBLESHOOTING:
• If hotkeys don't work, check Administrator privileges
• If windows don't focus, try saving them again
• Update hotkeys in settings if there are conflicts
• Terminal toggle may not work in all environments
        """
        
        self.help_window = ctk.CTkToplevel(self.root)
        self.help_window.title("Help - Panic Button")
        self.help_window.geometry("600x500")
        self.help_window.attributes('-topmost', True)
        
        text_widget = ctk.CTkTextbox(self.help_window, font=ctk.CTkFont(size=12))
        text_widget.pack(fill="both", expand=True, padx=20, pady=20)
        text_widget.insert("1.0", help_text)
        text_widget.configure(state="disabled")

        # self.help_window.protocol("WM_DELETE_WINDOW", lambda: self.help_window.destroy())
        if not self.notice_accepted:
            accept_btn = ctk.CTkButton(self.help_window, text="Accept", command=self.accept_notice)
            accept_btn.pack(pady=10)
        
    def accept_notice(self):
        """Accept the notice"""
        self.notice_accepted = True
        self.save_config()
        if self.help_window and self.help_window.winfo_exists():
            self.help_window.destroy()
        
    def on_closing(self):
        """Handle application closing"""
        self.stop_monitoring()
        self.save_config()
        self.root.quit()
        
    def run(self):
        """Start the GUI application"""
        self.root.mainloop()

def launch_gui():
    """Launch the GUI application"""
    app = PanicButtonGUI()
    app.run()

if __name__ == "__main__":
    launch_gui()
