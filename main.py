# main.py
# Entry point of the File System Simulator
# -------------------------------
# Role: Integration & Launcher (Team Member 3)
# This script initializes the main GUI window and connects all core components.

import tkinter as tk
from gui.window import create_main_window  # Importing the GUI initializer

def main():
    # Initialize the main application window
    root = tk.Tk()
    root.title("File System Simulator")  # Set a title to identify the app
    root.geometry("800x600")  # Set a default window size (adjustable later)

    # Launch GUI from the GUI module
    create_main_window(root)

    # Start the GUI event loop
    root.mainloop()

if __name__ == "__main__":
    main()
