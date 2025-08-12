import tkinter as tk
from tkinter import simpledialog, messagebox, ttk
import random
import time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# --- Styling constants ---

LIGHT_BG = "#f7f7fb"
DARK_BG = "#23272e"
LIGHT_GRID = "#f9fbe7"
DARK_GRID = "#393e46"
LIGHT_BLOCK = "#fff8e1"
DARK_BLOCK = "#343845"
HOVER_BLOCK = "#ffe082"
DARK_HOVER_BLOCK = "#424657"
FONT_NAME = "Segoe UI"
ALGO_COLORS = {
    "Best Fit": "#ffd180",
    "First Fit": "#b2ff59",
    "Worst Fit": "#81d4fa"
}
SCAN_COLOR = "#fff59d"
CANDIDATE_COLOR = "#b3e5fc"
DARK_SCAN_COLOR = "#cfd8dc"
DARK_CANDIDATE_COLOR = "#64b5f6"
ROWS = 6

COLUMNS = 10

DEFAULT_USERS = ["admin", "alice", "bob", "charlie"]


#User Management, Permissions
def default_permissions(user):
    # Owner: read/write, Others: read
    return {
        "owner": {"r": True, "w": True, "x": False},
        "others": {"r": True, "w": False, "x": False}
    }

def permission_str(perms):
    # Display permission as rwx/rwx (owner/others)
    def one_side(d):
        return "".join([k if d[k] else '-' for k in "rwx"])
    return one_side(perms["owner"]) + "/" + one_side(perms["others"])

#Directory and Navigation Logic
class Directory:
    def __init__(self, name, parent=None, owner="admin"):
        self.name = name
        self.parent = parent  # Parent Directory object
        self.subdirs = {}  # name: Directory object
        self.files = {}    # name: file dict (same as previous 'self.files')
        self.owner = owner
        self.permissions = default_permissions(owner)
    def path(self):
        if self.parent is None:
            return "/"
        p = []
        d = self
        while d.parent is not None:
            p.append(d.name)
            d = d.parent
        return "/" + "/".join(reversed(p))

class FileSystemSimulator:
    def __init__(self, master):
        self.master = master
        self.theme = "light"
        self.root_dir = Directory("root", None, owner="admin")
        self.current_dir = self.root_dir
        self.memory_blocks = [None] * (ROWS * COLUMNS)
        self.selected_file = None
        self.last_operation = "Welcome to the File System Simulator"
        self.sim_explanation = None

        # User management
        self.users = set(DEFAULT_USERS)
        self.current_user = "admin"

        # --- Gradient Background Canvas ---
        self.bg_canvas = tk.Canvas(master, width=1000, height=800, highlightthickness=0)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.draw_gradient(self.bg_canvas, 1000, 800, (255, 244, 214), (255, 204, 128))
        master.update_idletasks()
        master.bind('<Configure>', self.redraw_gradient)

        # --- UI Construction ---
        master.title("File System Simulator")
        master.configure(bg=LIGHT_BG)

        # User bar
        self.user_frame = tk.Frame(master, bg=LIGHT_BG)
        self.user_frame.pack(fill=tk.X, pady=(4, 0), padx=10)
        self.user_label = tk.Label(self.user_frame, text=f"User: {self.current_user}", font=(FONT_NAME, 12, "bold"), bg=LIGHT_BG)
        self.user_label.pack(side=tk.LEFT)
        self.login_btn = tk.Button(self.user_frame, text="Switch User", font=(FONT_NAME, 11), command=self.switch_user, bg="#b2dfdb", fg="#00695c")
        self.login_btn.pack(side=tk.RIGHT, padx=2)
        self.logout_btn = tk.Button(self.user_frame, text="Logout", font=(FONT_NAME, 11), command=self.logout_user, bg="#ffcdd2", fg="#b71c1c")
        self.logout_btn.pack(side=tk.RIGHT, padx=2)

        #......................
         # --- Toggle Theme Button ---
        self.theme_btn = tk.Button(
            master, text="Toggle Theme", font=(FONT_NAME, 12, "bold"),
            bg="#d1c4e9", fg="#1a237e", command=self.toggle_theme
        )
        self.theme_btn.pack(pady=5, padx=10, anchor="ne")
        #.......................
        
        # Header
        header = tk.Label(master, text="File System Simulator", font=(FONT_NAME, 26, "bold"), fg="#ff6f00", bg=LIGHT_BG)
        header.pack(pady=15)

        # Directory Navigation Bar
        self.dir_frame = tk.Frame(master, bg=LIGHT_BG)
        self.dir_frame.pack(fill=tk.X, padx=10)
        self.dir_path_label = tk.Label(self.dir_frame, text=self.current_dir.path(), font=(FONT_NAME, 12, "bold"), bg=LIGHT_BG, anchor="w")
        self.dir_path_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.add_dir_btn = tk.Button(self.dir_frame, text="📁 New Folder", font=(FONT_NAME, 11), command=self.create_directory, bg="#fbc02d", fg="#212121")
        self.add_dir_btn.pack(side=tk.RIGHT, padx=2)
        self.up_dir_btn = tk.Button(self.dir_frame, text="⬆️ Up", font=(FONT_NAME, 11), command=self.go_up, bg="#b3e5fc", fg="#01579b")
        self.up_dir_btn.pack(side=tk.RIGHT, padx=2)

        # Control Panel
        control_frame = tk.Frame(master, bg=LIGHT_BG)
        control_frame.pack(pady=8)

        self.add_button(control_frame, "Create File", self.create_file, row=0, col=0)
        self.add_button(control_frame, "Simulate Allocation", self.simulate_allocation, row=0, col=1, color="#fffde7", fg="#bf360c")
        self.add_button(control_frame, "Delete File/Folder", self.delete_file_or_dir, row=0, col=2, color="#ffcc80", fg="#bf360c")
        self.add_button(control_frame, "View Files/Folders", self.view_files, row=1, col=0)
        self.add_button(control_frame, "Resize File", self.resize_file, row=1, col=1)
        self.add_button(control_frame, "Defragment", self.defragment, row=1, col=2, color="#ffcc80")
        self.add_button(control_frame, "Check Fragmentation", self.check_fragmentation, row=2, col=0, color="#ffd54f")
        self.add_button(control_frame, "Show Analytics", self.show_analytics, row=2, col=1, color="#b2dfdb", fg="#004d40")
        self.add_button(control_frame, "Help/About", self.show_about, row=2, col=2, color="#d1c4e9", fg="#4527a0")

        # Algorithm selection
        self.selected_algorithm = tk.StringVar()
        self.selected_algorithm.set("Best Fit")
        algorithm_label = tk.Label(control_frame, text="Algorithm:", font=(FONT_NAME, 12), bg=LIGHT_BG)
        algorithm_label.grid(row=3, column=0, padx=(10, 5), pady=10, sticky="w")
        algo_menu = ttk.Combobox(control_frame, textvariable=self.selected_algorithm, values=["Best Fit", "First Fit", "Worst Fit"], font=(FONT_NAME, 12), width=12, state="readonly")
        algo_menu.grid(row=3, column=1, padx=10, pady=10, sticky="w")

        # Memory Grid
        self.grid_frame = tk.Frame(master, bg=LIGHT_GRID)
        self.grid_frame.pack(pady=18)
        self.block_labels = []
        for i in range(ROWS):
            for j in range(COLUMNS):
                idx = i * COLUMNS + j
                label = tk.Label(
                    self.grid_frame, text=f"{idx}", relief="groove", width=7, height=3,
                    bg=LIGHT_BLOCK, font=(FONT_NAME, 10, "bold")
                )
                label.grid(row=i, column=j, padx=2, pady=2)
                label.bind("<Button-1>", lambda e, idx=idx: self.on_block_click(idx))
                label.bind("<Enter>", lambda e, l=label: self.on_label_hover(l))
                label.bind("<Leave>", lambda e, l=label: self.on_label_leave(l))
                self.block_labels.append(label)

        self.analytics_frame = None
        self.sim_explanation = None

        # Status Bar
        self.status_bar = tk.Label(master, text="", bd=1, relief=tk.SUNKEN,
                                   anchor=tk.W, font=(FONT_NAME, 12), bg="#ffe0b2", fg="#e65100")
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        self.update_status()

        self.refresh_dir_path()
    #................

    def draw_gradient(self, canvas, width, height, start_color, end_color):
        # Draws a vertical gradient from start_color to end_color
        r1, g1, b1 = start_color
        r2, g2, b2 = end_color
        for i in range(height):
            r = int(r1 + (r2 - r1) * i / height)
            g = int(g1 + (g2 - g1) * i / height)
            b = int(b1 + (b2 - b1) * i / height)
            color = f"#{r:02x}{g:02x}{b:02x}"
            canvas.create_line(0, i, width, i, fill=color)
        canvas.lower("all")  # Put behind all widgets

    def redraw_gradient(self, event):
        width, height = event.width, event.height
        self.bg_canvas.config(width=width, height=height)
        self.bg_canvas.delete("all")
        if self.theme == "light":
            self.draw_gradient(self.bg_canvas, width, height, (255, 244, 214), (255, 204, 128))
        else:
            self.draw_gradient(self.bg_canvas, width, height, (44, 62, 80), (34, 40, 49))
    
 # --- Toggle Theme Feature ---
    def toggle_theme(self):
        if self.theme == "light":
            self.theme = "dark"
            self.master.configure(bg=DARK_BG)
            self.grid_frame.configure(bg=DARK_GRID)
            self.theme_btn.configure(bg="#424657", fg="#eeeeee")
            self.status_bar.configure(bg="#393e46", fg="#00adb5")
            self.dir_frame.configure(bg=DARK_BG)
            self.dir_path_label.configure(bg=DARK_BG, fg="#fffde7")
            self.add_dir_btn.configure(bg="#757575", fg="#fffde7")
            self.up_dir_btn.configure(bg="#607d8b", fg="#fffde7")
            self.user_frame.configure(bg=DARK_BG)
            self.user_label.configure(bg=DARK_BG, fg="#fffde7")
            self.login_btn.configure(bg="#37474f", fg="#fffde7")
            self.logout_btn.configure(bg="#b71c1c", fg="#fffde7")
            for label in self.block_labels:
                label.configure(bg=DARK_BLOCK, fg="#eeeeee")
        else:
            self.theme = "light"
            self.master.configure(bg=LIGHT_BG)
            self.grid_frame.configure(bg=LIGHT_GRID)
            self.theme_btn.configure(bg="#d1c4e9", fg="#1a237e")
            self.status_bar.configure(bg="#ffe0b2", fg="#e65100")
            self.dir_frame.configure(bg=LIGHT_BG)
            self.dir_path_label.configure(bg=LIGHT_BG, fg="#000")
            self.add_dir_btn.configure(bg="#fbc02d", fg="#212121")
            self.up_dir_btn.configure(bg="#b3e5fc", fg="#01579b")
            self.user_frame.configure(bg=LIGHT_BG)
            self.user_label.configure(bg=LIGHT_BG, fg="#000")
            self.login_btn.configure(bg="#b2dfdb", fg="#00695c")
            self.logout_btn.configure(bg="#ffcdd2", fg="#b71c1c")
            for label in self.block_labels:
                label.configure(bg=LIGHT_BLOCK, fg="#000000")

    #................
    # --- User Management ---
    def switch_user(self):
        user = simpledialog.askstring("Switch User", f"Enter username ({', '.join(sorted(self.users))}):")
        if not user:
            return
        if user not in self.users:
            if messagebox.askyesno("Add User", f"User '{user}' does not exist. Add as new user?"):
                self.users.add(user)
            else:
                return
        self.current_user = user
        self.user_label.config(text=f"User: {self.current_user}")
        self.update_status(f"Switched user to {self.current_user}")

    def logout_user(self):
        self.current_user = "admin"
        self.user_label.config(text=f"User: {self.current_user}")
        self.update_status("Logged out. Switched to admin.")

    # --- Directory Navigation ---
    def refresh_dir_path(self):
        self.dir_path_label.config(text=self.current_dir.path())

    def go_up(self):
        if self.current_dir.parent is not None:
            self.current_dir = self.current_dir.parent
            self.refresh_dir_path()
            self.update_status("Moved up to parent directory.")

    def create_directory(self):
        name = simpledialog.askstring("New Folder", "Enter new folder name:")
        if not name:
            return
        if name in self.current_dir.subdirs or name in self.current_dir.files:
            messagebox.showerror("Error", "A file or folder with this name already exists in this directory.")
            return
        new_dir = Directory(name, parent=self.current_dir, owner=self.current_user)
        self.current_dir.subdirs[name] = new_dir
        self.update_status(f"Folder '{name}' created.")
        self.view_files()  # Optionally refresh view

    # --- Helper: Add Button with Styling and Hover ---
    def add_button(self, parent, text, cmd, row, col, color="#ffe082", fg="#e65100"):
        btn = tk.Button(parent, text=text, font=(FONT_NAME, 14), bg=color, fg=fg, width=15, command=cmd, relief="raised")
        btn.grid(row=row, column=col, padx=8, pady=8)
        btn.bind("<Enter>", lambda e, b=btn: b.config(bg=HOVER_BLOCK if self.theme=="light" else DARK_HOVER_BLOCK))
        btn.bind("<Leave>", lambda e, b=btn: b.config(bg=color))
        return btn

    # --- Theme Toggle ---
    def toggle_theme(self):
        if self.theme == "light":
            self.theme = "dark"
            self.master.configure(bg=DARK_BG)
            self.grid_frame.configure(bg=DARK_GRID)
            self.theme_btn.configure(bg="#424657", fg="#eeeeee")
            self.status_bar.configure(bg="#393e46", fg="#00adb5")
            self.dir_frame.configure(bg=DARK_BG)
            self.dir_path_label.configure(bg=DARK_BG, fg="#fffde7")
            self.add_dir_btn.configure(bg="#757575", fg="#fffde7")
            self.up_dir_btn.configure(bg="#607d8b", fg="#fffde7")
            self.user_frame.configure(bg=DARK_BG)
            self.user_label.configure(bg=DARK_BG, fg="#fffde7")
            self.login_btn.configure(bg="#37474f", fg="#fffde7")
            self.logout_btn.configure(bg="#b71c1c", fg="#fffde7")
            for label in self.block_labels:
                label.configure(bg=DARK_BLOCK, fg="#eeeeee")
        else:
            self.theme = "light"
            self.master.configure(bg=LIGHT_BG)
            self.grid_frame.configure(bg=LIGHT_GRID)
            self.theme_btn.configure(bg="#d1c4e9", fg="#1a237e")
            self.status_bar.configure(bg="#ffe0b2", fg="#e65100")
            self.dir_frame.configure(bg=LIGHT_BG)
            self.dir_path_label.configure(bg=LIGHT_BG, fg="#000")
            self.add_dir_btn.configure(bg="#fbc02d", fg="#212121")
            self.up_dir_btn.configure(bg="#b3e5fc", fg="#01579b")
            self.user_frame.configure(bg=LIGHT_BG)
            self.user_label.configure(bg=LIGHT_BG, fg="#000")
            self.login_btn.configure(bg="#b2dfdb", fg="#00695c")
            self.logout_btn.configure(bg="#ffcdd2", fg="#b71c1c")
            for label in self.block_labels:
                label.configure(bg=LIGHT_BLOCK, fg="#000000")

    # --- Block Hover Effects ---
    def on_label_hover(self, label):
        label.config(bg=HOVER_BLOCK if self.theme=="light" else DARK_HOVER_BLOCK, cursor="hand2")

    def on_label_leave(self, label):
        idx = int(label.cget("text").split("\n")[0])
        owner = self.memory_blocks[idx]
        file_obj = self.find_file(owner)
        if owner and file_obj:
            algo = file_obj['algo']
            label.config(bg=self.get_file_color(algo))
        else:
            label.config(bg=LIGHT_BLOCK if self.theme=="light" else DARK_BLOCK)

    # --- Status Bar ---
    def update_status(self, message=None):
        total_blocks = ROWS * COLUMNS
        used_blocks = sum(1 for block in self.memory_blocks if block is not None)
        free_blocks = total_blocks - used_blocks
        num_files = self.count_all_files()
        algo = self.selected_algorithm.get()
        selected = self.selected_file or "-"
        lastop = message if message is not None else self.last_operation
        status_msg = (
            f"User: {self.current_user} | 📁 {self.current_dir.path()} | 💾 Algorithm: {algo} | Selected: {selected} | Last: {lastop} "
            f"|| Total: {total_blocks} Used: {used_blocks} Free: {free_blocks} Files: {num_files}"
        )
        self.status_bar.config(text=status_msg)
        self.last_operation = lastop

    def get_file_color(self, algo):
        return ALGO_COLORS.get(algo, "#ffd180")

    # --- Block Click for Details ---
    def on_block_click(self, idx):
        block_owner = self.memory_blocks[idx]
        file_obj = self.find_file(block_owner)
        if block_owner and file_obj:
            self.selected_file = block_owner
            self.show_file_details(block_owner)
        else:
            self.selected_file = None
        self.update_status()

    # --- Directory/File Utilities ---
    def find_file(self, name, directory=None):
        """Recursively search for file by name in all directories."""
        if directory is None:
            directory = self.root_dir
        if name in directory.files:
            return directory.files[name]
        for subdir in directory.subdirs.values():
            found = self.find_file(name, subdir)
            if found:
                return found
        return None

    def find_file_directory(self, name, directory=None):
        """Return directory object containing file with name."""
        if directory is None:
            directory = self.root_dir
        if name in directory.files:
            return directory
        for subdir in directory.subdirs.values():
            found = self.find_file_directory(name, subdir)
            if found:
                return found
        return None

    def count_all_files(self, directory=None):
        if directory is None:
            directory = self.root_dir
        count = len(directory.files)
        for subdir in directory.subdirs.values():
            count += self.count_all_files(subdir)
        return count

    # --- Show File Details ---
    def show_file_details(self, name):
        fileinfo = self.find_file(name)
        if not fileinfo:
            return
        owner = fileinfo.get('owner', 'admin')
        perms = fileinfo.get('permissions', default_permissions(owner))
        created_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(fileinfo['created']))
        fileblocks = ', '.join(str(x) for x in sorted(fileinfo['blocks']))
        msg = (
            f"📄 File Name: {name}\n"
            f"Owner: {owner}\n"
            f"Permissions: {permission_str(perms)} (owner/others)\n"
            f"Size: {fileinfo['size']} blocks\n"
            f"Blocks: {fileblocks}\n"
            f"Algorithm: {fileinfo['algo']}\n"
            f"Created: {created_time}"
        )
        messagebox.showinfo("File Details", msg)

    # --- Create File in Current Directory ---
    def create_file(self):
        name = simpledialog.askstring("Create File", "Enter file name:")
        if not name:
            return
        if name in self.current_dir.files or name in self.current_dir.subdirs:
            messagebox.showerror("Error", "A file or folder with this name already exists in this directory.")
            return

        size = simpledialog.askinteger("File Size", "Enter file size (number of blocks):", minvalue=1, maxvalue=ROWS*COLUMNS)
        if size is None:
            return

        algo = self.selected_algorithm.get()
        index = -1
        fit_size = ROWS * COLUMNS + 1
        blocks = []
        # Find suitable blocks according to algorithm
        if algo == "Best Fit":
            count, start = 0, -1
            for i in range(len(self.memory_blocks)):
                if self.memory_blocks[i] is None:
                    if start == -1:
                        start = i
                    count += 1
                else:
                    if size <= count < fit_size:
                        index = start
                        fit_size = count
                    count, start = 0, -1
            if size <= count < fit_size:
                index = start
            if index != -1:
                blocks = list(range(index, index + size))
        elif algo == "First Fit":
            count, start = 0, -1
            for i in range(len(self.memory_blocks)):
                if self.memory_blocks[i] is None:
                    if start == -1:
                        start = i
                    count += 1
                    if count == size:
                        index = start
                        break
                else:
                    count, start = 0, -1
            if index != -1:
                blocks = list(range(index, index + size))
        elif algo == "Worst Fit":
            max_frag = 0
            max_start = -1
            count, start = 0, -1
            for i in range(len(self.memory_blocks)):
                if self.memory_blocks[i] is None:
                    if start == -1:
                        start = i
                    count += 1
                else:
                    if count > max_frag and count >= size:
                        max_frag = count
                        max_start = start
                    count, start = 0, -1
            if count > max_frag and count >= size:
                max_frag = count
                max_start = start
            if max_start != -1:
                blocks = list(range(max_start, max_start + size))
        if not blocks or any(self.memory_blocks[b] is not None for b in blocks):
            messagebox.showerror("Error", f"Not enough contiguous space using {algo}.")
            self.update_status(f"Failed to create '{name}' ({algo})")
            return

        for i in blocks:
            self.memory_blocks[i] = name
            label = self.block_labels[i]
            label.config(bg=self.get_file_color(algo), text=f"{i}\n{name}")
        self.current_dir.files[name] = {
            'blocks': blocks,
            'size': size,
            'created': time.time(),
            'algo': algo,
            'owner': self.current_user,
            'permissions': default_permissions(self.current_user)
        }
        self.update_status(f"File '{name}' created ({algo}, {size} blocks) in {self.current_dir.path()}")

    # --- Simulate Allocation ---
    def simulate_allocation(self):
        name = simpledialog.askstring("Simulate Allocation", "Enter file name:")
        if not name:
            return
        if name in self.current_dir.files or name in self.current_dir.subdirs:
            messagebox.showerror("Error", "File already exists.")
            return

        size = simpledialog.askinteger("File Size", "Enter file size (number of blocks):", minvalue=1, maxvalue=ROWS*COLUMNS)
        if size is None:
            return

        algo = self.selected_algorithm.get()
        self.disable_controls()
        self.show_explanation_panel()

        if algo == "Best Fit":
            self.simulate_best_fit(size, name)
        elif algo == "First Fit":
            self.simulate_first_fit(size, name)
        elif algo == "Worst Fit":
            self.simulate_worst_fit(size, name)
        else:
            self.enable_controls()
            self.hide_explanation_panel()
            messagebox.showerror("Error", f"Unknown algorithm: {algo}")

    # --- Simulated Allocation Helpers ---
    def simulate_best_fit(self, size, name):
        self.update_explanation("Best Fit: Searching for the smallest fragment that fits the file...")
        fragments = []
        count, start = 0, -1
        for i in range(len(self.memory_blocks)):
            label = self.block_labels[i]
            orig_bg = label.cget("bg")
            label.config(bg=SCAN_COLOR if self.theme == "light" else DARK_SCAN_COLOR)
            self.update_explanation(f"Scanning block {i}...", delay=80)
            self.master.update()
            if self.memory_blocks[i] is None:
                if start == -1:
                    start = i
                count += 1
            else:
                if count >= size:
                    for k in range(start, start + count):
                        self.block_labels[k].config(bg=CANDIDATE_COLOR if self.theme == "light" else DARK_CANDIDATE_COLOR)
                    self.update_explanation(f"Found free fragment: blocks {start}-{start+count-1} (size {count})", delay=350)
                    fragments.append((start, count))
                    for k in range(start, start + count):
                        self.block_labels[k].config(bg=orig_bg)
                count, start = 0, -1
            label.config(bg=orig_bg)
        if count >= size:
            for k in range(start, start + count):
                self.block_labels[k].config(bg=CANDIDATE_COLOR if self.theme == "light" else DARK_CANDIDATE_COLOR)
            self.update_explanation(f"Found free fragment: blocks {start}-{start+count-1} (size {count})", delay=350)
            fragments.append((start, count))
            for k in range(start, start + count):
                self.block_labels[k].config(bg=self.block_labels[k].cget("bg"))
        if not fragments:
            self.update_explanation("No suitable fragment found!", delay=700)
            self.enable_controls()
            self.hide_explanation_panel()
            messagebox.showerror("Error", "Not enough contiguous space using Best Fit.")
            self.update_status(f"Failed to create '{name}' (Best Fit)")
            return
        best_start, best_len = min(fragments, key=lambda x: x[1])
        self.update_explanation(f"Best fit is blocks {best_start}-{best_start+best_len-1} (size {best_len})", delay=800)
        blocks = list(range(best_start, best_start + size))
        for idx in blocks:
            self.block_labels[idx].config(bg=self.get_file_color("Best Fit"), text=f"{idx}\n{name}")
            self.memory_blocks[idx] = name
            self.update_explanation(f"Allocating block {idx}", delay=200)
        self.current_dir.files[name] = {
            'blocks': blocks,
            'size': size,
            'created': time.time(),
            'algo': "Best Fit",
            'owner': self.current_user,
            'permissions': default_permissions(self.current_user)
        }
        self.update_explanation(f"File '{name}' allocated using Best Fit!", delay=800)
        self.enable_controls()
        self.hide_explanation_panel()
        self.update_status(f"Simulated Best Fit allocation for '{name}'")

    def simulate_first_fit(self, size, name):
        self.update_explanation("First Fit: Searching for the first fragment that fits the file...")
        count, start = 0, -1
        found = False
        for i in range(len(self.memory_blocks)):
            label = self.block_labels[i]
            orig_bg = label.cget("bg")
            label.config(bg=SCAN_COLOR if self.theme == "light" else DARK_SCAN_COLOR)
            self.update_explanation(f"Scanning block {i}...", delay=80)
            self.master.update()
            if self.memory_blocks[i] is None:
                if start == -1:
                    start = i
                count += 1
                if count == size:
                    for k in range(start, start + size):
                        self.block_labels[k].config(bg=CANDIDATE_COLOR if self.theme == "light" else DARK_CANDIDATE_COLOR)
                    self.update_explanation(f"First fit found starting at block {start} (blocks {start}-{start+size-1})", delay=350)
                    found = True
                    break
            else:
                count, start = 0, -1
            label.config(bg=orig_bg)
        if not found:
            self.update_explanation("No suitable fragment found!", delay=700)
            self.enable_controls()
            self.hide_explanation_panel()
            messagebox.showerror("Error", "Not enough contiguous space using First Fit.")
            self.update_status(f"Failed to create '{name}' (First Fit)")
            return
        blocks = list(range(start, start + size))
        for idx in blocks:
            self.block_labels[idx].config(bg=self.get_file_color("First Fit"), text=f"{idx}\n{name}")
            self.memory_blocks[idx] = name
            self.update_explanation(f"Allocating block {idx}", delay=200)
        self.current_dir.files[name] = {
            'blocks': blocks,
            'size': size,
            'created': time.time(),
            'algo': "First Fit",
            'owner': self.current_user,
            'permissions': default_permissions(self.current_user)
        }
        self.update_explanation(f"File '{name}' allocated using First Fit!", delay=800)
        self.enable_controls()
        self.hide_explanation_panel()
        self.update_status(f"Simulated First Fit allocation for '{name}'")

    def simulate_worst_fit(self, size, name):
        self.update_explanation("Worst Fit: Searching for the largest fragment to fit the file...")
        max_frag = 0
        max_start = -1
        count, start = 0, -1
        for i in range(len(self.memory_blocks)):
            label = self.block_labels[i]
            orig_bg = label.cget("bg")
            label.config(bg=SCAN_COLOR if self.theme == "light" else DARK_SCAN_COLOR)
            self.update_explanation(f"Scanning block {i}...", delay=80)
            self.master.update()
            if self.memory_blocks[i] is None:
                if start == -1:
                    start = i
                count += 1
            else:
                if count >= size and count > max_frag:
                    for k in range(start, start + count):
                        self.block_labels[k].config(bg=CANDIDATE_COLOR if self.theme == "light" else DARK_CANDIDATE_COLOR)
                    self.update_explanation(f"Found fragment: blocks {start}-{start+count-1} (size {count})", delay=250)
                    if count > max_frag:
                        max_frag = count
                        max_start = start
                    for k in range(start, start + count):
                        self.block_labels[k].config(bg=orig_bg)
                count, start = 0, -1
            label.config(bg=orig_bg)
        if count >= size and count > max_frag:
            for k in range(start, start + count):
                self.block_labels[k].config(bg=CANDIDATE_COLOR if self.theme == "light" else DARK_CANDIDATE_COLOR)
            self.update_explanation(f"Found fragment: blocks {start}-{start+count-1} (size {count})", delay=250)
            if count > max_frag:
                max_frag = count
                max_start = start
            for k in range(start, start + count):
                self.block_labels[k].config(bg=self.block_labels[k].cget("bg"))
        if max_start == -1:
            self.update_explanation("No suitable fragment found!", delay=700)
            self.enable_controls()
            self.hide_explanation_panel()
            messagebox.showerror("Error", "Not enough contiguous space using Worst Fit.")
            self.update_status(f"Failed to create '{name}' (Worst Fit)")
            return
        self.update_explanation(f"Worst fit is blocks {max_start}-{max_start+max_frag-1} (size {max_frag})", delay=800)
        blocks = list(range(max_start, max_start + size))
        for idx in blocks:
            self.block_labels[idx].config(bg=self.get_file_color("Worst Fit"), text=f"{idx}\n{name}")
            self.memory_blocks[idx] = name
            self.update_explanation(f"Allocating block {idx}", delay=200)
        self.current_dir.files[name] = {
            'blocks': blocks,
            'size': size,
            'created': time.time(),
            'algo': "Worst Fit",
            'owner': self.current_user,
            'permissions': default_permissions(self.current_user)
        }
        self.update_explanation(f"File '{name}' allocated using Worst Fit!", delay=800)
        self.enable_controls()
        self.hide_explanation_panel()
        self.update_status(f"Simulated Worst Fit allocation for '{name}'")

    def disable_controls(self):
        for widget in self.master.winfo_children():
            if isinstance(widget, tk.Frame) or isinstance(widget, tk.Label):
                for child in widget.winfo_children():
                    if isinstance(child, tk.Button) or isinstance(child, ttk.Combobox):
                        child.config(state="disabled")

    def enable_controls(self):
        for widget in self.master.winfo_children():
            if isinstance(widget, tk.Frame) or isinstance(widget, tk.Label):
                for child in widget.winfo_children():
                    if isinstance(child, tk.Button) or isinstance(child, ttk.Combobox):
                        child.config(state="normal")

    def show_explanation_panel(self):
        if self.sim_explanation is not None and self.sim_explanation.winfo_exists():
            self.sim_explanation.lift()
            return
        self.sim_explanation = tk.Toplevel(self.master)
        self.sim_explanation.title("Algorithm Simulation Explanation")
        self.sim_explanation.geometry("400x200")
        self.sim_explanation_label = tk.Label(self.sim_explanation, text="", font=(FONT_NAME, 13), wraplength=380, justify="left")
        self.sim_explanation_label.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        self.sim_explanation.transient(self.master)
        self.sim_explanation.grab_set()

    def update_explanation(self, text, delay=0):
        if self.sim_explanation is not None and self.sim_explanation.winfo_exists():
            self.sim_explanation_label.config(text=text)
            self.sim_explanation.update()
            if delay > 0:
                self.sim_explanation.after(delay)

    def hide_explanation_panel(self):
        if self.sim_explanation is not None and self.sim_explanation.winfo_exists():
            self.sim_explanation.grab_release()
            self.sim_explanation.destroy()
        self.sim_explanation = None

    # --- Delete File or Directory (with permissions) ---
    def delete_file_or_dir(self):
        name = simpledialog.askstring("Delete File/Folder", "Enter file or folder name to delete:")
        if not name:
            return
        # Check if deleting a folder in current dir
        if name in self.current_dir.subdirs:
            folder = self.current_dir.subdirs[name]
            if not self.has_write_permission(folder):
                messagebox.showerror("Permission Denied", "You do not have permission to delete this folder.")
                return
            confirm = messagebox.askyesno("Confirm", f"Are you sure you want to delete the folder '{name}' and all its contents?")
            if not confirm:
                return
            self.delete_directory(folder)
            del self.current_dir.subdirs[name]
            self.update_status(f"Folder '{name}' deleted.")
            return
        # Otherwise, try file
        if name not in self.current_dir.files:
            messagebox.showerror("Error", "File or folder not found in this directory.")
            return
        fileinfo = self.current_dir.files[name]
        if not self.has_write_permission(fileinfo):
            messagebox.showerror("Permission Denied", "You do not have permission to delete this file.")
            return

        for i in fileinfo['blocks']:
            label = self.block_labels[i]
            label.config(bg="#ef9a9a", text=f"{i}")
            label.after(400, lambda l=label, idx=i: l.config(bg=LIGHT_BLOCK if self.theme=="light" else DARK_BLOCK, text=f"{idx}"))
            self.memory_blocks[i] = None
        del self.current_dir.files[name]
        self.selected_file = None
        self.master.after(500, lambda: self.update_status(f"File '{name}' deleted."))

    def delete_directory(self, dir_obj):
        # Recursively free all file blocks in this directory and subdirs
        for file in list(dir_obj.files):
            for i in dir_obj.files[file]['blocks']:
                self.memory_blocks[i] = None
                self.block_labels[i].config(bg=LIGHT_BLOCK if self.theme=="light" else DARK_BLOCK, text=f"{i}")
            del dir_obj.files[file]
        for subdir in list(dir_obj.subdirs):
            self.delete_directory(dir_obj.subdirs[subdir])
            del dir_obj.subdirs[subdir]

    def has_write_permission(self, file_or_dir):
        # file_or_dir: dict (file) or Directory instance
        owner = file_or_dir.get('owner', None) if isinstance(file_or_dir, dict) else file_or_dir.owner
        perms = file_or_dir.get('permissions', default_permissions(owner)) if isinstance(file_or_dir, dict) else file_or_dir.permissions
        if self.current_user == "admin":
            return True
        if self.current_user == owner:
            return perms["owner"].get("w", False)
        else:
            return perms["others"].get("w", False)

    # --- View Files and Folders in Current Directory ---
        #....................
    def view_files(self):
        import tkinter as tk
        from tkinter import ttk

        if not self.current_dir.files and not self.current_dir.subdirs:
            messagebox.showinfo("Directory", "No files or folders found in this directory.")
            return

        info = ""
        if self.current_dir.subdirs:
            info += "Folders:\n"
            for d in self.current_dir.subdirs:
                folder = self.current_dir.subdirs[d]
                owner = folder.owner
                perms = permission_str(folder.permissions)
                info += f"  📁 {d} (Owner: {owner}, Perms: {perms})\n"
            info += "\n"
        if self.current_dir.files:
            info += "Files:\n"
            for name, data in self.current_dir.files.items():
                owner = data.get('owner', 'admin')
                perms = permission_str(data.get('permissions', default_permissions(owner)))
                info += f"  {name}: {data['size']} blocks ({data['algo']}) (Owner: {owner}, Perms: {perms})\n"

        HEADER_BG = "#e3f2fd"
        MAIN_BG = "#f8fafc"
        BUTTON_BG = "#81d4fa"
        BUTTON_FG = "#263238"
        BUTTON_HOVER_BG = "#42a5f5"
        TEXT_BG = "#f9fafc"
        TEXT_FG = "#263238"
        BORDER_COLOR = "#b0bec5"
        FONT_HEADER = ("Segoe UI", 16, "bold")
        FONT_TEXT = ("Segoe UI", 12)
        FONT_BUTTON = ("Segoe UI", 11, "bold")

        file_win = tk.Toplevel(self.master)
        file_win.title(f"Contents of {self.current_dir.path()}")
        file_win.configure(bg=MAIN_BG)
        file_win.minsize(500, 400)
        file_win.geometry("650x500")

        # --- Scrollable Canvas Frame ---
        canvas = tk.Canvas(file_win, bg=MAIN_BG, borderwidth=0, highlightthickness=0)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb = ttk.Scrollbar(file_win, orient="vertical", command=canvas.yview)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.configure(yscrollcommand=vsb.set)

        # Main content frame inside canvas
        content_frame = tk.Frame(canvas, bg=MAIN_BG)
        canvas.create_window((0, 0), window=content_frame, anchor="nw")

        # Header/Title
        header = tk.Label(content_frame, text="Directory Contents", font=FONT_HEADER, bg=HEADER_BG, fg=BUTTON_FG, bd=0)
        header.pack(fill=tk.X, padx=4, pady=(0,8))

        # Text widget with scrollbar
        text_frame = tk.Frame(content_frame, bg=MAIN_BG, bd=1, relief="solid", highlightbackground=BORDER_COLOR)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        text = tk.Text(
            text_frame, font=FONT_TEXT, width=50, height=10, wrap="none",
            bg=TEXT_BG, fg=TEXT_FG, borderwidth=0, highlightthickness=0
        )
        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6,0), pady=6)

        scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=4, pady=6)
        text.config(yscrollcommand=scrollbar.set)
        text.insert(tk.END, info)
        text.config(state=tk.DISABLED)
        
        # Add folder buttons for navigation
        def on_enter(e, btn): btn.config(bg=BUTTON_HOVER_BG)
        def on_leave(e, btn): btn.config(bg=BUTTON_BG)

        for d in self.current_dir.subdirs:
            def go_to_folder(dd=d):
                self.current_dir = self.current_dir.subdirs[dd]
                self.refresh_dir_path()
                self.update_status(f"Entered folder '{dd}'")
                file_win.destroy()
            btn = tk.Button(main_frame, text=f"Open {d}", command=go_to_folder,
                            font=FONT_BUTTON, bg=BUTTON_BG, fg=BUTTON_FG, activebackground=BUTTON_HOVER_BG,
                            bd=0, relief="flat", cursor="hand2")
            btn.pack(fill=tk.X, padx=10, pady=3)
            btn.bind("<Enter>", lambda e, b=btn: on_enter(e, b))
            btn.bind("<Leave>", lambda e, b=btn: on_leave(e, b))


        # Add permission change option for files/folders owned by current user or admin
        def change_perms():
            target = simpledialog.askstring("Change Permissions", "Enter file/folder name to change permissions:")
            if not target:
                return
            # Folder
            if target in self.current_dir.subdirs:
                obj = self.current_dir.subdirs[target]
            # File
            elif target in self.current_dir.files:
                obj = self.current_dir.files[target]
            else:
                messagebox.showerror("Error", "Not found.")
                return
            owner = obj.owner if isinstance(obj, Directory) else obj.get('owner', 'admin')
            if self.current_user != "admin" and self.current_user != owner:
                messagebox.showerror("Permission Denied", "Only owner or admin can change permissions.")
                return
            val = simpledialog.askstring("Permissions", "Enter new permissions for owner/others (e.g. rw-/r--):")
            if not val or "/" not in val or len(val.split("/")) != 2:
                messagebox.showerror("Error", "Invalid format. Example: rw-/r--")
                return
            own, oth = val.split("/")
            def parse(v):
                return {"r": "r" in v, "w": "w" in v, "x": "x" in v}
            perms = {"owner": parse(own), "others": parse(oth)}
            if isinstance(obj, Directory):
                obj.permissions = perms
            else:
                obj["permissions"] = perms
            messagebox.showinfo("Success", f"Permissions updated to {permission_str(perms)}")
            file_win.destroy()
            self.view_files()
        perm_btn = tk.Button(main_frame, text="Change Permissions", command=change_perms,
                             font=FONT_BUTTON, bg="#ffd54f", fg=BUTTON_FG, activebackground="#ffe082", bd=0, relief="flat", cursor="hand2")
        perm_btn.pack(fill=tk.X, padx=10, pady=3)
        perm_btn.bind("<Enter>", lambda e, b=perm_btn: b.config(bg="#ffe082"))
        perm_btn.bind("<Leave>", lambda e, b=perm_btn: b.config(bg="#ffd54f"))

        # --- Configure scrolling region ---
        def on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        content_frame.bind("<Configure>", on_configure)

        # Optional: allow mousewheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
    # --- Resize File (in current dir only, permission checked) ---
    def resize_file(self):
        name = simpledialog.askstring("Resize File", "Enter file name to resize:")
        if not name or name not in self.current_dir.files:
            messagebox.showerror("Error", "File not found in this directory.")
            return
        fileinfo = self.current_dir.files[name]
        if not self.has_write_permission(fileinfo):
            messagebox.showerror("Permission Denied", "You do not have permission to resize this file.")
            return

        new_size = simpledialog.askinteger("Resize", "Enter new size (number of blocks):", minvalue=1, maxvalue=ROWS*COLUMNS)
        if new_size is None:
            return

        current_blocks = fileinfo['blocks']
        current_size = len(current_blocks)
        algo = fileinfo['algo']

        if new_size == current_size:
            return
        elif new_size < current_size:
            for i in current_blocks[new_size:]:
                self.memory_blocks[i] = None
                self.block_labels[i].config(bg=LIGHT_BLOCK if self.theme=="light" else DARK_BLOCK, text=f"{i}")
            self.current_dir.files[name]['blocks'] = current_blocks[:new_size]
            self.current_dir.files[name]['size'] = new_size
        else:
            additional = new_size - current_size
            free = [i for i, b in enumerate(self.memory_blocks) if b is None]
            if len(free) < additional:
                messagebox.showerror("Error", "Not enough memory to expand file.")
                return
            new_blocks = random.sample(free, additional)
            for i in new_blocks:
                self.memory_blocks[i] = name
                label = self.block_labels[i]
                label.config(bg=self.get_file_color(algo), text=f"{i}\n{name}")
            self.current_dir.files[name]['blocks'].extend(new_blocks)
            self.current_dir.files[name]['size'] = new_size
        self.update_status(f"File '{name}' resized to {new_size} blocks.")

    # --- Defragmentation ---
    def defragment(self):
        # Collect all files from all directories, flatten order
        filelist = []
        def collect_files(d):
            for f in d.files:
                filelist.append((f, d.files[f], d))
            for sub in d.subdirs.values():
                collect_files(sub)
        collect_files(self.root_dir)

        new_memory = [None] * len(self.memory_blocks)
        index = 0
        for name, filedata, d in filelist:
            size = filedata['size']
            new_blocks = list(range(index, index + size))
            for old, new in zip(filedata['blocks'], new_blocks):
                pass
            filedata['blocks'] = new_blocks
            for i in range(size):
                new_memory[index] = name
                index += 1
        for step in range(1, 7):
            for idx, name in enumerate(new_memory):
                label = self.block_labels[idx]
                file_obj = self.find_file(name)
                if name and file_obj:
                    algo = file_obj['algo']
                    label.config(bg=self.get_file_color(algo), text=f"{idx}\n{name}")
                else:
                    label.config(bg=LIGHT_BLOCK if self.theme=="light" else DARK_BLOCK, text=f"{idx}")
            self.grid_frame.update()
            self.grid_frame.after(40)
        self.memory_blocks = new_memory
        self.update_status("Animated defragmentation complete.")

    # --- Fragmentation Check ---
    def check_fragmentation(self):
        fragments = 0
        i = 0
        while i < len(self.memory_blocks):
            if self.memory_blocks[i] is None:
                fragments += 1
                while i < len(self.memory_blocks) and self.memory_blocks[i] is None:
                    i += 1
            else:
                i += 1
        messagebox.showinfo("Fragmentation", f"Number of free memory fragments: {fragments}")
        self.update_status(f"Checked fragmentation: {fragments} free memory areas found.")

    # --- Analytics ---
    def show_analytics(self):
        if self.analytics_frame and self.analytics_frame.winfo_exists():
            self.analytics_frame.lift()
            return

        self.analytics_frame = tk.Toplevel(self.master)
        self.analytics_frame.title("Memory Analytics")
        self.analytics_frame.geometry("800x400")
        used = sum(1 for b in self.memory_blocks if b is not None)
        free = ROWS * COLUMNS - used
        pie_labels = ['Used', 'Free']
        pie_sizes = [used, free]
        pie_colors = ['#ffb300', '#b2dfdb']

        file_names = []
        file_sizes = []
        def collect_files(d):
            for f in d.files:
                file_names.append(f"{d.path()}/{f}" if d != self.root_dir else f"/{f}")
                file_sizes.append(d.files[f]['size'])
            for sub in d.subdirs.values():
                collect_files(sub)
        collect_files(self.root_dir)

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 4))
        fig.tight_layout(pad=3.0)
        ax1.pie(pie_sizes, labels=pie_labels, autopct='%1.1f%%', startangle=140, colors=pie_colors)
        ax1.set_title("Total Memory Usage")

        if file_names:
            ax2.bar(file_names, file_sizes, color="#90caf9")
            ax2.set_title("Blocks Used per File")
            ax2.set_ylabel("Blocks")
            ax2.set_xticklabels(file_names, rotation=45, ha='right')
        else:
            ax2.text(0.5, 0.5, 'No files', horizontalalignment='center', verticalalignment='center')
            ax2.set_xticks([])
            ax2.set_yticks([])

        canvas = FigureCanvasTkAgg(fig, master=self.analytics_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        plt.close(fig)

    def show_about(self):
        about_text = (
            "File System Simulator\n"
            "Developed by a team of four.\n\n"
            "Features:\n"
            "- Simulates file allocation with Best Fit, First Fit, Worst Fit algorithms\n"
            "- Hierarchical folders/directories and navigation\n"
            "- User management, file/folder ownership, permissions (chmod-style!)\n"
            "- Color-coded blocks per algorithm\n"
            "- File and memory analytics (matplotlib)\n"
            "- File details, fragmentation check, defragmentation\n"
            "- Theme switcher, animated defragmentation, block numbers, hover effects\n"
            "Bonus: GUI, analytics, algorithm step-by-step visualization, help dialogs, and more."
        )
        messagebox.showinfo("About", about_text)

if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("950x750")
    root.minsize(900, 670)
    app = FileSystemSimulator(root)
    root.mainloop()
