import keyboard
import win32gui
import win32con
import win32process
import win32api
import sys
import time
import os

def get_window_info(hwnd):
    """Get comprehensive window information for reliable identification"""
    try:
        # Get process information
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        process_handle = win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION | win32con.PROCESS_VM_READ, False, pid)
        process_path = win32process.GetModuleFileNameEx(process_handle, 0)
        process_name = os.path.basename(process_path)
        win32api.CloseHandle(process_handle)
        
        # Get window class name
        class_name = win32gui.GetClassName(hwnd)
        
        # Get window title (as additional info)
        window_title = win32gui.GetWindowText(hwnd)
        
        return {
            'pid': pid,
            'process_name': process_name,
            'process_path': process_path,
            'class_name': class_name,
            'window_title': window_title
        }
    except Exception as e:
        print(f"Error getting window info: {e}")
        return None

def focus_window_by_info(window_info):
    """Focus the window using process name and class name"""
    target_process = window_info['process_name']
    target_class = window_info['class_name']
    target_pid = window_info['pid']
    
    def callback(hwnd, extra):
        if win32gui.IsWindowVisible(hwnd):
            try:
                # Get current window info
                current_info = get_window_info(hwnd)
                if current_info is None:
                    return True
                
                # Match by process name and class name
                if (current_info['process_name'].lower() == target_process.lower() and 
                    current_info['class_name'] == target_class and
                    current_info['pid'] == target_pid):
                    
                    try:
                        # Bring current window to bottom + minimize
                        current_hwnd = win32gui.GetForegroundWindow()
                        win32gui.SetWindowPos(
                            current_hwnd,
                            win32con.HWND_BOTTOM,
                            0, 0, 0, 0,
                            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE
                        )

                        win32gui.ShowWindow(current_hwnd, win32con.SW_MINIMIZE)

                        # Make sure target window is restored (not minimized)
                        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

                        # TEMPORARILY raise it so Windows gives it focus
                        win32gui.SetWindowPos(
                            hwnd,
                            win32con.HWND_TOPMOST,
                            0, 0, 0, 0,
                            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE
                        )

                        # Not topmost anymore (prevents "always on top")
                        win32gui.SetWindowPos(
                            hwnd,
                            win32con.HWND_NOTOPMOST,
                            0, 0, 0, 0,
                            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE
                        )

                        win32gui.ShowWindow(hwnd, win32con.SHOW_FULLSCREEN)

                        # Proper Windows API focus
                        win32gui.SetForegroundWindow(hwnd)
                        win32gui.SetActiveWindow(hwnd)

                        print(f"Focused window: {current_info['window_title']} ({target_process})")

                    except Exception as e:
                        print(f"Error focusing window: {e}")
                    return False
            except Exception as e:
                print(f"Error in callback: {e}")
        return True
    
    try:
        win32gui.EnumWindows(callback, None)
    except:
        pass

def get_hotkey_from_user(action_name, default_hotkey):
    """Get a hotkey combination from user input"""
    while True:
        print(f"\nPress the desired hotkey combination for {action_name}")
        print(f"(Default is {default_hotkey}, press Enter to keep default)")
        
        user_input = input().strip()
        if user_input == "":
            return default_hotkey
            
        try:
            # Test if the hotkey is valid by temporarily registering it
            keyboard.add_hotkey(user_input, lambda: None)
            keyboard.remove_hotkey(user_input)
            return user_input
        except Exception as e:
            print(f"Invalid hotkey combination. Please try again. Error: {e}")

def main():
    print("Window Focus Hotkey Application")
    print("First, let's set up your hotkeys...")
    
    # Get hotkey configurations
    select_hotkey = "ctrl+alt+s"
    focus_hotkey = get_hotkey_from_user("Focusing saved window", "ctrl+alt+f")
    quit_hotkey = "ctrl+alt+q"
    
    print("\nHotkeys configured:")
    print(f"Select window: {select_hotkey}")
    print(f"Focus window: {focus_hotkey}")
    print(f"Quit: {quit_hotkey}")
    
    # Store the last active window info
    last_window_info = None
    
    def on_hotkey():
        nonlocal last_window_info
        hwnd = win32gui.GetForegroundWindow()
        last_window_info = get_window_info(hwnd)
        if last_window_info:
            print(f"Saved window: '{last_window_info['window_title']}' (Process: {last_window_info['process_name']}, Class: {last_window_info['class_name']})")
        else:
            print("Failed to get window information")
    
    def on_focus():
        nonlocal last_window_info
        if last_window_info:
            print(f"Focusing window with process: {last_window_info['process_name']}")
            focus_window_by_info(last_window_info)
        else:
            print("No window has been saved yet!")
        
    def on_quit():
        import os
        os._exit(0)
    
    # Register hotkeys with user-defined combinations
    keyboard.add_hotkey(focus_hotkey, on_focus)
    keyboard.add_hotkey(quit_hotkey, on_quit)
    
    # Main loop to capture window selection
    print(f"\nPress {select_hotkey} to select the window you want to focus")
    keyboard.wait(select_hotkey)
    on_hotkey()
    
    # Keep the program running
    keyboard.wait()

