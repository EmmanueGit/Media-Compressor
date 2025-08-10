import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import os
import threading
import re
import sys
import zipfile
import requests
import platform
from pathlib import Path
from PIL import Image, ImageTk, ExifTags
import io
from tkinter import font as tkfont

class MediaCompressor:
    def __init__(self, root):
        self.root = root
        self.ffmpeg_path = None
        self.ffprobe_path = None
        
        # Setup custom styles and fonts
        self.setup_styles()
        
        self.setup_ffmpeg()
        self.setup_gui()
        self.compression_process = None
        self.is_compressing = False
        self.current_mode = "video"  # "video" or "photo"
    
    def setup_styles(self):
        """Configure futuristic styles for the application with adaptive sizing"""
        style = ttk.Style()
        
        # Theme configuration
        self.root.configure(bg='#000000')
        style.theme_use('clam')
        
        # Get screen size for adaptive scaling
        try:
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()
        except:
            screen_width = 1920
            screen_height = 1080
        
        # Calculate scaling factor based on screen size
        base_width = 1920
        scale_factor = min(max(screen_width / base_width, 0.7), 1.3)  # Between 70% and 130%
        
        # Futuristic color scheme
        bg_color = '#000000'  # Pure black
        fg_color = '#00ffff'  # Neon cyan/blue
        accent_color = '#00bfff'  # Bright neon blue
        secondary_color = '#111111'  # Slightly lighter black
        highlight_color = '#00ffff'  # Neon highlight
        border_color = '#0066ff'  # Blue border
        
        # Adaptive font sizes
        title_size = int(16 * scale_factor)
        section_size = int(12 * scale_factor)
        normal_size = int(10 * scale_factor)
        button_size = int(11 * scale_factor)
        
        # Custom fonts with adaptive sizing
        self.title_font = tkfont.Font(family='Courier New', size=title_size, weight='bold')
        self.section_font = tkfont.Font(family='Courier New', size=section_size, weight='bold')
        self.normal_font = tkfont.Font(family='Courier New', size=normal_size)
        self.button_font = tkfont.Font(family='Courier New', size=button_size, weight='bold')
        
        # Adaptive padding and sizing
        button_padding = (int(10 * scale_factor), int(8 * scale_factor))
        tab_padding = [int(20 * scale_factor), int(8 * scale_factor)]
        radio_padding = int(5 * scale_factor)
        
        # Configure styles
        style.configure('.', 
                       background=bg_color, 
                       foreground=fg_color,
                       font=self.normal_font)
        
        style.configure('TFrame', 
                       background=bg_color, 
                       relief='flat',
                       borderwidth=2,
                       bordercolor=border_color)
        
        style.configure('TLabel', 
                       background=bg_color, 
                       foreground=fg_color,
                       font=self.normal_font)
        
        style.configure('TButton', 
                       background=secondary_color, 
                       foreground=highlight_color,
                       font=self.button_font,
                       borderwidth=2,
                       relief='raised',
                       padding=button_padding)
        
        style.map('TButton', 
                 background=[('active', '#003333'), ('disabled', '#0a0a0a')],
                 foreground=[('active', highlight_color), ('disabled', '#333333')])
        
        style.configure('TEntry', 
                       fieldbackground=secondary_color, 
                       foreground=fg_color,
                       insertcolor=fg_color,
                       bordercolor=border_color,
                       lightcolor=border_color,
                       darkcolor=border_color)
        
        # Dropdown (Combobox) styling with improved readability
        style.configure('TCombobox', 
                       fieldbackground=secondary_color,
                       background=secondary_color,
                       foreground=fg_color,
                       selectbackground=accent_color,
                       selectforeground='#000000',  # Black text on selection for contrast
                       bordercolor=border_color,
                       lightcolor=border_color,
                       darkcolor=border_color,
                       arrowcolor=fg_color,  # Arrow color
                       arrowsize=int(12 * scale_factor))  # Adaptive arrow size
        
        style.map('TCombobox',
                 fieldbackground=[('readonly', secondary_color)],
                 selectbackground=[('readonly', accent_color)],
                 selectforeground=[('readonly', '#000000')],
                 background=[('readonly', secondary_color)])
        
        style.configure('TProgressbar', 
                       background=accent_color, 
                       troughcolor=secondary_color,
                       bordercolor=border_color,
                       lightcolor=border_color,
                       darkcolor=border_color)
        
        style.configure('TLabelFrame', 
                       background=bg_color, 
                       foreground=highlight_color,
                       bordercolor=border_color,
                       relief='flat',
                       labelmargins=(int(10 * scale_factor), int(5 * scale_factor), 
                                   int(10 * scale_factor), int(5 * scale_factor)))
        
        style.configure('TLabelFrame.Label', 
                       background=bg_color, 
                       foreground=highlight_color,
                       font=self.section_font)
        
        style.configure('TNotebook', 
                       background=bg_color,
                       bordercolor=border_color)
        
        style.configure('TNotebook.Tab', 
                       background=secondary_color, 
                       foreground=fg_color,
                       font=self.button_font,
                       padding=tab_padding,
                       bordercolor=border_color,
                       lightcolor=border_color,
                       darkcolor=border_color)
        
        style.map('TNotebook.Tab', 
                 background=[('selected', bg_color), ('active', '#002222')],
                 foreground=[('selected', highlight_color), ('active', highlight_color)])
        
        style.configure('TRadiobutton', 
                       background=bg_color, 
                       foreground=fg_color,
                       font=self.button_font,
                       focuscolor=highlight_color,
                       indicatorcolor=accent_color,
                       padding=radio_padding)
        
        style.map('TRadiobutton',
                 background=[('active', bg_color)],
                 foreground=[('active', highlight_color)])
        
        style.configure('TCheckbutton', 
                       background=bg_color, 
                       foreground=fg_color,
                       font=self.normal_font,
                       focuscolor=highlight_color)
        
        style.map('TCheckbutton',
                 background=[('active', bg_color)],
                 foreground=[('active', highlight_color)])
        
        style.configure('Horizontal.TScale', 
                       background=bg_color,
                       troughcolor=secondary_color)
        
        # Store scale factor for later use
        self.scale_factor = scale_factor
    
    def get_resource_path(self, relative_path):
        """Get absolute path to resource, works for dev and for PyInstaller"""
        try:
            # PyInstaller creates a temp folder and stores path in _MEIPASS
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        
        return os.path.join(base_path, relative_path)
    
    def setup_ffmpeg(self):
        """Setup FFmpeg paths - check bundled first, then system PATH"""
        # Check for bundled FFmpeg first
        if getattr(sys, 'frozen', False):
            # Running as executable
            ffmpeg_dir = os.path.join(os.path.dirname(sys.executable), 'ffmpeg')
        else:
            # Running as script
            ffmpeg_dir = os.path.join(os.path.dirname(__file__), 'ffmpeg')
        
        system = platform.system().lower()
        
        if system == "windows":
            ffmpeg_exe = os.path.join(ffmpeg_dir, 'ffmpeg.exe')
            ffprobe_exe = os.path.join(ffmpeg_dir, 'ffprobe.exe')
        else:
            ffmpeg_exe = os.path.join(ffmpeg_dir, 'ffmpeg')
            ffprobe_exe = os.path.join(ffmpeg_dir, 'ffprobe')
        
        # Check bundled FFmpeg
        if os.path.exists(ffmpeg_exe) and os.path.exists(ffprobe_exe):
            self.ffmpeg_path = ffmpeg_exe
            self.ffprobe_path = ffprobe_exe
            return
        
        # Fall back to system PATH
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
            self.ffmpeg_path = "ffmpeg"
            self.ffprobe_path = "ffprobe"
            return
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
        
        # FFmpeg not found - will show error only when needed for video
        self.ffmpeg_path = None
        self.ffprobe_path = None
    
    def offer_ffmpeg_download(self):
        """Offer to download FFmpeg automatically"""
        response = messagebox.askyesno(
            "FFmpeg Not Found",
            "FFmpeg is required for video compression but was not found.\n\n"
            "Would you like to download it automatically?\n"
            "(This will download ~50MB)",
            parent=self.root
        )
        
        if response:
            self.download_ffmpeg()
        else:
            messagebox.showinfo(
                "Manual Installation",
                "Please install FFmpeg manually:\n\n"
                "1. Download from https://ffmpeg.org/download.html\n"
                "2. Extract to a folder\n"
                "3. Add the folder to your system PATH\n"
                "4. Restart this application",
                parent=self.root
            )
    
    def download_ffmpeg(self):
        """Download and extract FFmpeg"""
        try:
            # Create download dialog
            download_window = tk.Toplevel(self.root)
            download_window.title("Downloading FFmpeg")
            download_window.geometry("400x150")
            download_window.transient(self.root)
            download_window.grab_set()
            download_window.configure(bg='#000000')
            
            tk.Label(download_window, text="Downloading FFmpeg...", 
                    bg='#000000', fg='#00ffff', font=self.section_font).pack(pady=10)
            
            progress = ttk.Progressbar(download_window, mode='indeterminate')
            progress.pack(pady=10, padx=20, fill='x')
            progress.start()
            
            status_label = tk.Label(download_window, text="Starting download...", 
                                  bg='#000000', fg='#00ffff', font=self.normal_font)
            status_label.pack(pady=5)
            
            def download_thread():
                try:
                    system = platform.system().lower()
                    
                    if system == "windows":
                        # Windows FFmpeg download
                        url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
                        filename = "ffmpeg-windows.zip"
                    elif system == "darwin":  # macOS
                        messagebox.showerror("Error", "Automatic download not supported on macOS.\nPlease install via Homebrew: brew install ffmpeg")
                        return
                    else:  # Linux
                        messagebox.showerror("Error", "Automatic download not supported on Linux.\nPlease install via package manager: sudo apt install ffmpeg")
                        return
                    
                    # Download
                    self.root.after(0, lambda: status_label.config(text="Downloading..."))
                    
                    response = requests.get(url, stream=True)
                    response.raise_for_status()
                    
                    # Save to temp location
                    temp_dir = os.path.join(os.path.dirname(__file__), 'temp')
                    os.makedirs(temp_dir, exist_ok=True)
                    zip_path = os.path.join(temp_dir, filename)
                    
                    with open(zip_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                    
                    # Extract
                    self.root.after(0, lambda: status_label.config(text="Extracting..."))
                    
                    ffmpeg_dir = os.path.join(os.path.dirname(__file__), 'ffmpeg')
                    os.makedirs(ffmpeg_dir, exist_ok=True)
                    
                    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                        # Find ffmpeg.exe and ffprobe.exe in the zip
                        for file_info in zip_ref.filelist:
                            if file_info.filename.endswith('ffmpeg.exe') or file_info.filename.endswith('ffprobe.exe'):
                                # Extract to our ffmpeg directory
                                file_info.filename = os.path.basename(file_info.filename)
                                zip_ref.extract(file_info, ffmpeg_dir)
                    
                    # Clean up
                    os.remove(zip_path)
                    os.rmdir(temp_dir)
                    
                    # Update paths
                    self.ffmpeg_path = os.path.join(ffmpeg_dir, 'ffmpeg.exe')
                    self.ffprobe_path = os.path.join(ffmpeg_dir, 'ffprobe.exe')
                    
                    self.root.after(0, lambda: self.download_complete(download_window))
                    
                except Exception as e:
                    self.root.after(0, lambda: self.download_error(download_window, str(e)))
            
            thread = threading.Thread(target=download_thread)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("Download Error", f"Failed to download FFmpeg: {e}")
    
    def download_complete(self, window):
        window.destroy()
        messagebox.showinfo("Success", "FFmpeg downloaded successfully!")
    
    def download_error(self, window, error):
        window.destroy()
        messagebox.showerror("Download Error", f"Failed to download FFmpeg: {error}")
        
    def setup_gui(self):
        self.root.title("NEO MEDIA COMPRESSOR")
        
        # Get screen dimensions and calculate adaptive size
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Calculate window size (80% of screen size, but with reasonable limits)
        window_width = max(min(int(screen_width * 0.8), 1200), 850)  # Between 850-1200px
        window_height = max(min(int(screen_height * 0.8), 900), 700)  # Between 700-900px
        
        # Calculate position to center the window
        x = (screen_width // 2) - (window_width // 2)
        y = (screen_height // 2) - (window_height // 2)
        
        # Set adaptive geometry
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.minsize(750, 600)
        self.root.resizable(True, True)
        self.root.configure(bg='#000000')
        
        # Store screen info for adaptive scaling
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.window_width = window_width
        self.window_height = window_height
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Create main canvas and scrollbar for scrolling
        self.main_canvas = tk.Canvas(self.root, bg='#000000', highlightthickness=0)
        self.main_canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Scrollbar with adaptive width
        scrollbar_width = max(12, int(window_width * 0.015))  # Adaptive scrollbar width
        scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=self.main_canvas.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        
        # Configure grid weights for canvas
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Create scrollable frame
        self.scrollable_frame = ttk.Frame(self.main_canvas)
        self.canvas_window = self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        # Main container frame with adaptive padding
        padding = max(15, int(window_width * 0.025))  # Adaptive padding
        main_frame = ttk.Frame(self.scrollable_frame, padding=str(padding))
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        main_frame.columnconfigure(0, weight=1)
        
        # Header with glowing effect
        header_frame = ttk.Frame(main_frame)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, int(20 * getattr(self, 'scale_factor', 1))))
        header_frame.columnconfigure(0, weight=1)
        
        # Futuristic title with adaptive sizing
        title_label = tk.Label(header_frame, text="NEO MEDIA COMPRESSOR", 
                             font=self.title_font, bg='#000000', fg='#00ffff')
        title_label.pack()
        
        # Version label with adaptive sizing
        version_font_size = max(8, int(10 * getattr(self, 'scale_factor', 1)))
        version_label = tk.Label(header_frame, text="v2.0 Enhanced + Adaptive", bg='#000000', fg='#0066ff',
                               font=('Courier New', version_font_size))
        version_label.pack(pady=(5, 0))
        
        # Mode Selection with adaptive spacing
        mode_padding = int(20 * getattr(self, 'scale_factor', 1))
        mode_frame = ttk.LabelFrame(main_frame, text=" COMPRESSION MODE ", padding=str(mode_padding))
        mode_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, int(20 * getattr(self, 'scale_factor', 1))))
        mode_frame.columnconfigure(0, weight=1)
        
        # Radio button container
        radio_container = ttk.Frame(mode_frame)
        radio_container.pack(expand=True)
        
        self.mode_var = tk.StringVar(value="video")
        
        radio_spacing = int(30 * getattr(self, 'scale_factor', 1))
        video_radio = ttk.Radiobutton(radio_container, text="VIDEO COMPRESSION", 
                                     variable=self.mode_var, value="video", 
                                     command=self.switch_mode)
        video_radio.pack(side=tk.LEFT, padx=(0, radio_spacing))
        
        photo_radio = ttk.Radiobutton(radio_container, text="PHOTO COMPRESSION", 
                                     variable=self.mode_var, value="photo", 
                                     command=self.switch_mode)
        photo_radio.pack(side=tk.LEFT)
        
        # File Selection Section with adaptive padding
        file_padding = int(15 * getattr(self, 'scale_factor', 1))
        file_frame = ttk.LabelFrame(main_frame, text=" INPUT FILE ", padding=str(file_padding))
        file_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, int(20 * getattr(self, 'scale_factor', 1))))
        file_frame.columnconfigure(0, weight=1)
        
        # File selection row
        file_row = ttk.Frame(file_frame)
        file_row.grid(row=0, column=0, sticky=(tk.W, tk.E))
        file_row.columnconfigure(0, weight=1)
        
        self.file_path = tk.StringVar()
        self.file_entry = ttk.Entry(file_row, textvariable=self.file_path)
        self.file_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        browse_btn = ttk.Button(file_row, text="BROWSE", command=self.browse_file)
        browse_btn.grid(row=0, column=1)
        
        # File info label with adaptive styling
        self.file_info = tk.Label(file_frame, text="", fg="#00bfff", bg='#000000', font=self.normal_font)
        self.file_info.grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
        
        # Preview frame with adaptive sizing
        preview_padding = int(15 * getattr(self, 'scale_factor', 1))
        self.preview_frame = ttk.LabelFrame(main_frame, text=" PREVIEW ", padding=str(preview_padding))
        self.preview_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, int(20 * getattr(self, 'scale_factor', 1))))
        self.preview_frame.columnconfigure(0, weight=1)
        
        # Canvas with adaptive sizing for preview
        canvas_width = int(350 * getattr(self, 'scale_factor', 1))
        canvas_height = int(250 * getattr(self, 'scale_factor', 1))
        self.canvas_width = canvas_width
        self.canvas_height = canvas_height
        
        self.preview_canvas = tk.Canvas(self.preview_frame, bg='#111111', 
                                      width=canvas_width, height=canvas_height,
                                      highlightthickness=2, highlightcolor='#0066ff', 
                                      highlightbackground='#0066ff')
        self.preview_canvas.grid(row=0, column=0)
        
        # Add subtle grid pattern to canvas for futuristic look
        self.draw_canvas_grid()
        
        preview_center_x = canvas_width // 2
        preview_center_y = canvas_height // 2
        self.preview_label = tk.Label(self.preview_canvas, text="NO PREVIEW AVAILABLE", 
                                    bg='#111111', fg='#0066ff', font=self.normal_font)
        self.preview_canvas.create_window(preview_center_x, preview_center_y, window=self.preview_label)
        
        # Settings Notebook with futuristic tabs
        self.settings_notebook = ttk.Notebook(main_frame)
        self.settings_notebook.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, int(20 * getattr(self, 'scale_factor', 1))))
        
        # Create tabs with adaptive padding
        tab_padding = int(20 * getattr(self, 'scale_factor', 1))
        self.video_tab = ttk.Frame(self.settings_notebook, padding=str(tab_padding))
        self.photo_tab = ttk.Frame(self.settings_notebook, padding=str(tab_padding))
        self.settings_notebook.add(self.video_tab, text="VIDEO SETTINGS")
        self.settings_notebook.add(self.photo_tab, text="PHOTO SETTINGS")
        
        # Output Settings Section with adaptive elements
        output_padding = int(15 * getattr(self, 'scale_factor', 1))
        output_frame = ttk.LabelFrame(main_frame, text=" OUTPUT SETTINGS ", padding=str(output_padding))
        output_frame.grid(row=5, column=0, sticky=(tk.W, tk.E), pady=(0, int(20 * getattr(self, 'scale_factor', 1))))
        output_frame.columnconfigure(1, weight=1)
        
        spacing = int(10 * getattr(self, 'scale_factor', 1))
        ttk.Label(output_frame, text="OUTPUT DIRECTORY:").grid(row=0, column=0, sticky=tk.W, pady=(0, spacing))
        self.output_dir = tk.StringVar()
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_dir)
        self.output_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 10), pady=(0, spacing))
        
        ttk.Button(output_frame, text="BROWSE", command=self.browse_output_dir).grid(row=0, column=2, pady=(0, spacing))
        
        # Filename suffix with adaptive styling
        ttk.Label(output_frame, text="FILENAME SUFFIX:").grid(row=1, column=0, sticky=tk.W)
        self.suffix_var = tk.StringVar(value="_compressed")
        suffix_width = max(15, int(20 * getattr(self, 'scale_factor', 1)))
        ttk.Entry(output_frame, textvariable=self.suffix_var, width=suffix_width).grid(row=1, column=1, sticky=tk.W, padx=(10, 0))
        
        # Progress Section with adaptive elements
        progress_padding = int(15 * getattr(self, 'scale_factor', 1))
        progress_frame = ttk.LabelFrame(main_frame, text=" PROGRESS ", padding=str(progress_padding))
        progress_frame.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(0, int(20 * getattr(self, 'scale_factor', 1))))
        progress_frame.columnconfigure(0, weight=1)
        
        self.progress_var = tk.DoubleVar()
        # Adaptive progress bar length
        progress_length = max(300, int(400 * getattr(self, 'scale_factor', 1)))
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, 
                                          maximum=100, length=progress_length)
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, spacing))
        
        # Progress details with adaptive styling
        self.progress_details = tk.Label(progress_frame, text="", bg='#000000', fg='#00bfff', font=self.normal_font)
        self.progress_details.grid(row=1, column=0, sticky=tk.W, pady=(0, 5))
        
        # Status label with adaptive sizing
        status_font_size = max(9, int(11 * getattr(self, 'scale_factor', 1)))
        self.status_label = tk.Label(progress_frame, text="READY TO COMPRESS", 
                                   font=('Courier New', status_font_size, 'bold'), bg='#000000', fg='#00ffff')
        self.status_label.grid(row=2, column=0, sticky=tk.W)
        
        # Control Buttons with adaptive layout
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=7, column=0, pady=(int(10 * getattr(self, 'scale_factor', 1)), 0))
        
        button_spacing = int(15 * getattr(self, 'scale_factor', 1))
        self.compress_btn = ttk.Button(button_frame, text="COMPRESS", 
                                     command=self.start_compression)
        self.compress_btn.pack(side=tk.LEFT, padx=(0, button_spacing))
        
        self.cancel_btn = ttk.Button(button_frame, text="CANCEL", 
                                   command=self.cancel_compression, state="disabled")
        self.cancel_btn.pack(side=tk.LEFT)
        
        # Initially hide preview frame
        self.preview_frame.grid_remove()
        
        # Setup initial mode
        self.switch_mode()
        
        # Configure scrolling
        self.configure_scrolling()
        
        # Bind window resize event for dynamic adaptation
        self.root.bind('<Configure>', self.on_window_resize)

    def on_window_resize(self, event):
        """Handle window resize events for dynamic adaptation"""
        if event.widget == self.root:
            # Update canvas scroll region when window is resized
            self.root.after_idle(lambda: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
    
    def configure_scrolling(self):
        """Configure the scrolling functionality"""
        # Bind mousewheel events
        def _on_mousewheel(event):
            self.main_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        def _on_mousewheel_linux(event):
            self.main_canvas.yview_scroll(-1, "units")
            
        def _on_mousewheel_linux_up(event):
            self.main_canvas.yview_scroll(1, "units")
        
        # Bind mouse wheel events
        self.main_canvas.bind("<MouseWheel>", _on_mousewheel)  # Windows
        self.main_canvas.bind("<Button-4>", _on_mousewheel_linux_up)  # Linux
        self.main_canvas.bind("<Button-5>", _on_mousewheel_linux)  # Linux
        
        # Update scroll region when frame changes
        def _configure_scroll_region(event=None):
            self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
        
        def _configure_canvas_width(event=None):
            canvas_width = self.main_canvas.winfo_width()
            self.main_canvas.itemconfig(self.canvas_window, width=canvas_width)
        
        self.scrollable_frame.bind('<Configure>', _configure_scroll_region)
        self.main_canvas.bind('<Configure>', _configure_canvas_width)
        
        # Bind mouse enter/leave for scrolling focus
        def _bind_to_mousewheel(event):
            self.main_canvas.bind_all("<MouseWheel>", _on_mousewheel)
            self.main_canvas.bind_all("<Button-4>", _on_mousewheel_linux_up)
            self.main_canvas.bind_all("<Button-5>", _on_mousewheel_linux)
        
        def _unbind_from_mousewheel(event):
            self.main_canvas.unbind_all("<MouseWheel>")
            self.main_canvas.unbind_all("<Button-4>")
            self.main_canvas.unbind_all("<Button-5>")
        
        self.main_canvas.bind('<Enter>', _bind_to_mousewheel)
        self.main_canvas.bind('<Leave>', _unbind_from_mousewheel)
    
    def draw_canvas_grid(self):
        """Draw a subtle grid pattern on the preview canvas for futuristic effect with adaptive sizing"""
        width = getattr(self, 'canvas_width', 350)
        height = getattr(self, 'canvas_height', 250)
        spacing = max(15, int(20 * getattr(self, 'scale_factor', 1)))
        
        # Clear canvas first
        self.preview_canvas.delete("grid_line")
        
        for x in range(0, width, spacing):
            self.preview_canvas.create_line(x, 0, x, height, fill='#003333', width=1, tags="grid_line")
        
        for y in range(0, height, spacing):
            self.preview_canvas.create_line(0, y, width, y, fill='#003333', width=1, tags="grid_line")
    
    def switch_mode(self):
        """Switch between video and photo compression modes"""
        self.current_mode = self.mode_var.get()
        
        # Clear settings tabs
        for widget in self.video_tab.winfo_children():
            widget.destroy()
        for widget in self.photo_tab.winfo_children():
            widget.destroy()
        
        if self.current_mode == "video":
            self.setup_video_settings()
            self.settings_notebook.select(self.video_tab)
            self.preview_frame.grid_remove()
            self.compress_btn.config(text="COMPRESS VIDEO")
        else:
            self.setup_photo_settings()
            self.settings_notebook.select(self.photo_tab)
            self.preview_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 20))
            self.compress_btn.config(text="COMPRESS PHOTO(S)")
        
        # Clear file selection
        self.file_path.set("")
        self.file_info.config(text="")
        self.clear_preview()
    
    def setup_video_settings(self):
        """Setup video compression settings with futuristic styling"""
        # Create a grid layout for better organization
        self.video_tab.columnconfigure(1, weight=1)
        
        # Quality setting
        ttk.Label(self.video_tab, text="QUALITY:").grid(row=0, column=0, sticky=tk.W, pady=(0, 10), padx=(0, 10))
        self.video_quality_var = tk.StringVar(value="Medium")
        quality_combo = ttk.Combobox(self.video_tab, textvariable=self.video_quality_var, 
                                   values=["Low", "Medium", "High", "Ultra High", "Custom"], 
                                   state="readonly", width=15)
        quality_combo.grid(row=0, column=1, sticky=tk.W, pady=(0, 10))
        quality_combo.bind('<<ComboboxSelected>>', self.on_video_quality_change)
        
        # Custom CRF setting (initially hidden)
        self.crf_frame = ttk.Frame(self.video_tab)
        self.crf_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(self.crf_frame, text="CUSTOM CRF (0-51):").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.crf_var = tk.StringVar(value="23")
        self.crf_spinbox = ttk.Spinbox(self.crf_frame, from_=0, to=51, textvariable=self.crf_var, width=10)
        self.crf_spinbox.grid(row=0, column=1, sticky=tk.W)
        
        # Resolution setting
        ttk.Label(self.video_tab, text="RESOLUTION:").grid(row=2, column=0, sticky=tk.W, pady=(0, 10), padx=(0, 10))
        self.resolution_var = tk.StringVar(value="Keep Original")
        resolution_combo = ttk.Combobox(self.video_tab, textvariable=self.resolution_var,
                                      values=["Keep Original", "1920x1080", "1280x720", "854x480", "640x360"],
                                      state="readonly", width=15)
        resolution_combo.grid(row=2, column=1, sticky=tk.W, pady=(0, 10))
        
        # Preset setting
        ttk.Label(self.video_tab, text="ENCODING SPEED:").grid(row=3, column=0, sticky=tk.W, padx=(0, 10))
        self.preset_var = tk.StringVar(value="medium")
        preset_combo = ttk.Combobox(self.video_tab, textvariable=self.preset_var,
                                  values=["ultrafast", "superfast", "veryfast", "faster", "fast", 
                                         "medium", "slow", "slower", "veryslow"],
                                  state="readonly", width=15)
        preset_combo.grid(row=3, column=1, sticky=tk.W)
        
        # Initially hide custom CRF frame
        self.crf_frame.grid_remove()
    
    def setup_photo_settings(self):
        """Setup photo compression settings with futuristic styling"""
        # Create a grid layout for better organization
        self.photo_tab.columnconfigure(1, weight=1)
        
        # Quality setting
        ttk.Label(self.photo_tab, text="QUALITY:").grid(row=0, column=0, sticky=tk.W, pady=(0, 10), padx=(0, 10))
        self.photo_quality_var = tk.StringVar(value="High")
        quality_combo = ttk.Combobox(self.photo_tab, textvariable=self.photo_quality_var, 
                                   values=["Low (60%)", "Medium (80%)", "High (90%)", "Very High (95%)", "Custom"], 
                                   state="readonly", width=20)
        quality_combo.grid(row=0, column=1, sticky=tk.W, pady=(0, 10))
        quality_combo.bind('<<ComboboxSelected>>', self.on_photo_quality_change)
        
        # Custom quality setting (initially hidden)
        self.photo_quality_frame = ttk.Frame(self.photo_tab)
        self.photo_quality_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(self.photo_quality_frame, text="CUSTOM QUALITY (1-100):").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.custom_quality_var = tk.StringVar(value="85")
        self.quality_spinbox = ttk.Spinbox(self.photo_quality_frame, from_=1, to=100, 
                                          textvariable=self.custom_quality_var, width=10)
        self.quality_spinbox.grid(row=0, column=1, sticky=tk.W)
        
        # Resize option
        ttk.Label(self.photo_tab, text="RESIZE:").grid(row=2, column=0, sticky=tk.W, pady=(0, 10), padx=(0, 10))
        self.resize_var = tk.StringVar(value="Keep Original")
        resize_combo = ttk.Combobox(self.photo_tab, textvariable=self.resize_var,
                                  values=["Keep Original", "1920x1080", "1280x720", "800x600", "640x480", "Custom"],
                                  state="readonly", width=20)
        resize_combo.grid(row=2, column=1, sticky=tk.W, pady=(0, 10))
        resize_combo.bind('<<ComboboxSelected>>', self.on_resize_change)
        
        # Custom resize setting (initially hidden)
        self.custom_resize_frame = ttk.Frame(self.photo_tab)
        self.custom_resize_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(self.custom_resize_frame, text="WIDTH:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.custom_width_var = tk.StringVar(value="1920")
        ttk.Spinbox(self.custom_resize_frame, from_=100, to=8000, textvariable=self.custom_width_var, 
                   width=8).grid(row=0, column=1, sticky=tk.W, padx=(0, 15))
        
        ttk.Label(self.custom_resize_frame, text="HEIGHT:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        self.custom_height_var = tk.StringVar(value="1080")
        ttk.Spinbox(self.custom_resize_frame, from_=100, to=8000, textvariable=self.custom_height_var, 
                   width=8).grid(row=0, column=3, sticky=tk.W)
        
        # Format conversion
        ttk.Label(self.photo_tab, text="OUTPUT FORMAT:").grid(row=4, column=0, sticky=tk.W, pady=(0, 10), padx=(0, 10))
        self.format_var = tk.StringVar(value="Keep Original")
        format_combo = ttk.Combobox(self.photo_tab, textvariable=self.format_var,
                                  values=["Keep Original", "JPEG", "PNG", "WEBP"],
                                  state="readonly", width=15)
        format_combo.grid(row=4, column=1, sticky=tk.W, pady=(0, 10))
        
        # Batch processing option
        self.batch_var = tk.BooleanVar()
        ttk.Checkbutton(self.photo_tab, text="BATCH PROCESS (COMPRESS ALL IMAGES IN FOLDER)", 
                       variable=self.batch_var).grid(row=5, column=0, columnspan=2, sticky=tk.W, pady=(10, 0))
        
        # Initially hide custom frames
        self.photo_quality_frame.grid_remove()
        self.custom_resize_frame.grid_remove()
    
    def on_video_quality_change(self, event=None):
        if hasattr(self, 'video_quality_var') and self.video_quality_var.get() == "Custom":
            self.crf_frame.grid()
        else:
            self.crf_frame.grid_remove()
    
    def on_photo_quality_change(self, event=None):
        if hasattr(self, 'photo_quality_var') and self.photo_quality_var.get() == "Custom":
            self.photo_quality_frame.grid()
        else:
            self.photo_quality_frame.grid_remove()
    
    def on_resize_change(self, event=None):
        if hasattr(self, 'resize_var') and self.resize_var.get() == "Custom":
            self.custom_resize_frame.grid()
        else:
            self.custom_resize_frame.grid_remove()
    
    def browse_file(self):
        if self.current_mode == "video":
            file_path = filedialog.askopenfilename(
                title="Select a video file",
                filetypes=[
                    ("Video Files", "*.mp4 *.mov *.avi *.mkv *.flv *.wmv *.webm *.m4v *.3gp"),
                    ("MP4 Files", "*.mp4"),
                    ("All Files", "*.*")
                ]
            )
        else:
            if hasattr(self, 'batch_var') and self.batch_var.get():
                # Batch mode - select directory
                file_path = filedialog.askdirectory(title="Select folder containing images")
            else:
                # Single file mode
                file_path = filedialog.askopenfilename(
                    title="Select an image file",
                    filetypes=[
                        ("Image Files", "*.jpg *.jpeg *.png *.bmp *.tiff *.webp *.gif"),
                        ("JPEG Files", "*.jpg *.jpeg"),
                        ("PNG Files", "*.png"),
                        ("All Files", "*.*")
                    ]
                )
        
        if file_path:
            self.file_path.set(file_path)
            if self.current_mode == "video":
                self.update_file_info(file_path)
            else:
                if os.path.isdir(file_path):
                    self.update_batch_info(file_path)
                else:
                    self.update_photo_info(file_path)
                    self.show_photo_preview(file_path)
            
            # Set default output directory to same as input file/folder
            if not self.output_dir.get():
                if os.path.isdir(file_path):
                    self.output_dir.set(file_path)
                else:
                    self.output_dir.set(os.path.dirname(file_path))
    
    def browse_output_dir(self):
        directory = filedialog.askdirectory(title="Select output directory")
        if directory:
            self.output_dir.set(directory)
    
    def update_file_info(self, file_path):
        try:
            size = os.path.getsize(file_path)
            size_mb = size / (1024 * 1024)
            self.file_info.config(text=f"FILE SIZE: {size_mb:.1f} MB")
        except:
            self.file_info.config(text="")
    
    def update_photo_info(self, file_path):
        try:
            with Image.open(file_path) as img:
                size = os.path.getsize(file_path)
                size_mb = size / (1024 * 1024)
                self.file_info.config(text=f"SIZE: {size_mb:.1f} MB | DIMENSIONS: {img.size[0]}x{img.size[1]} | FORMAT: {img.format}")
        except:
            self.file_info.config(text="")
    
    def update_batch_info(self, folder_path):
        try:
            image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp', '.gif'}
            image_files = [f for f in os.listdir(folder_path) 
                          if os.path.splitext(f.lower())[1] in image_extensions]
            
            total_size = sum(os.path.getsize(os.path.join(folder_path, f)) for f in image_files)
            size_mb = total_size / (1024 * 1024)
            
            self.file_info.config(text=f"FOUND {len(image_files)} IMAGES | TOTAL SIZE: {size_mb:.1f} MB")
        except:
            self.file_info.config(text="")
    
    def show_photo_preview(self, file_path):
        try:
            with Image.open(file_path) as img:
                # Get adaptive canvas dimensions
                canvas_width = getattr(self, 'canvas_width', 350)
                canvas_height = getattr(self, 'canvas_height', 250)
                
                # Create adaptive thumbnail for preview
                max_size = (int(canvas_width * 0.85), int(canvas_height * 0.85))
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # Clear canvas and redraw grid
                self.preview_canvas.delete("all")
                self.draw_canvas_grid()
                
                # Calculate position to center the image
                x_pos = (canvas_width - img.size[0]) // 2
                y_pos = (canvas_height - img.size[1]) // 2
                
                # Convert image to PhotoImage
                photo = ImageTk.PhotoImage(img)
                
                # Display image on canvas
                self.preview_canvas.create_image(x_pos, y_pos, image=photo, anchor=tk.NW)
                self.preview_canvas.image = photo  # Keep a reference
        except Exception as e:
            self.preview_canvas.delete("all")
            self.draw_canvas_grid()
            canvas_width = getattr(self, 'canvas_width', 350)
            canvas_height = getattr(self, 'canvas_height', 250)
            self.preview_canvas.create_text(canvas_width//2, canvas_height//2, 
                                          text=f"PREVIEW NOT AVAILABLE: {str(e)}", 
                                          fill='#0066ff', font=self.normal_font)
            self.preview_canvas.image = None
    
    def clear_preview(self):
        self.preview_canvas.delete("all")
        self.draw_canvas_grid()
        canvas_width = getattr(self, 'canvas_width', 350)
        canvas_height = getattr(self, 'canvas_height', 250)
        self.preview_canvas.create_text(canvas_width//2, canvas_height//2, 
                                      text="NO PREVIEW AVAILABLE", 
                                      fill='#0066ff', font=self.normal_font)
        self.preview_canvas.image = None
    
    def get_output_path(self, input_path):
        input_file = Path(input_path)
        output_dir = self.output_dir.get() or input_file.parent
        suffix = self.suffix_var.get() or "_compressed"
        
        if self.current_mode == "photo" and hasattr(self, 'format_var'):
            # Handle format conversion
            if self.format_var.get() != "Keep Original":
                format_ext = {
                    "JPEG": ".jpg",
                    "PNG": ".png", 
                    "WEBP": ".webp"
                }
                ext = format_ext.get(self.format_var.get(), input_file.suffix)
            else:
                ext = input_file.suffix
        else:
            ext = input_file.suffix
        
        output_name = f"{input_file.stem}{suffix}{ext}"
        return os.path.join(output_dir, output_name)
    
    def get_video_compression_settings(self):
        quality_presets = {
            "Low": "28",
            "Medium": "23", 
            "High": "18",
            "Ultra High": "15"
        }
        
        if hasattr(self, 'video_quality_var') and self.video_quality_var.get() == "Custom":
            crf_value = self.crf_var.get()
        else:
            crf_value = quality_presets.get(self.video_quality_var.get(), "23")
        
        return {
            'crf': crf_value,
            'preset': self.preset_var.get(),
            'resolution': self.resolution_var.get()
        }
    
    def get_photo_compression_settings(self):
        quality_presets = {
            "Low (60%)": 60,
            "Medium (80%)": 80,
            "High (90%)": 90,
            "Very High (95%)": 95
        }
        
        if hasattr(self, 'photo_quality_var') and self.photo_quality_var.get() == "Custom":
            quality = int(self.custom_quality_var.get())
        else:
            quality = quality_presets.get(self.photo_quality_var.get(), 85)
        
        resize_settings = None
        if hasattr(self, 'resize_var'):
            if self.resize_var.get() == "Custom":
                resize_settings = (int(self.custom_width_var.get()), int(self.custom_height_var.get()))
            elif self.resize_var.get() != "Keep Original":
                size_map = {
                    "1920x1080": (1920, 1080),
                    "1280x720": (1280, 720),
                    "800x600": (800, 600),
                    "640x480": (640, 480)
                }
                resize_settings = size_map.get(self.resize_var.get())
        
        output_format = None
        if hasattr(self, 'format_var') and self.format_var.get() != "Keep Original":
            output_format = self.format_var.get()
        
        return {
            'quality': quality,
            'resize': resize_settings,
            'format': output_format
        }
    
    def build_ffmpeg_command(self, input_file, output_file):
        settings = self.get_video_compression_settings()
        
        cmd = [
            self.ffmpeg_path, "-i", input_file,
            "-y",  # Overwrite output files
            "-vcodec", "libx264",
            "-crf", settings['crf'],
            "-preset", settings['preset'],
        ]
        
        # Add resolution scaling if specified
        if settings['resolution'] != "Keep Original":
            cmd.extend(["-vf", f"scale={settings['resolution']}"])
        
        # Add audio codec
        cmd.extend(["-acodec", "aac", "-b:a", "128k"])
        
        cmd.append(output_file)
        return cmd
    
    def compress_photo(self, input_file, output_file, settings):
        """Compress a single photo"""
        try:
            with Image.open(input_file) as img:
                # Handle EXIF orientation
                try:
                    for orientation in ExifTags.TAGS.keys():
                        if ExifTags.TAGS[orientation] == 'Orientation':
                            break
                    exif = img._getexif()
                    if exif is not None:
                        orientation_value = exif.get(orientation)
                        if orientation_value == 3:
                            img = img.rotate(180, expand=True)
                        elif orientation_value == 6:
                            img = img.rotate(270, expand=True)
                        elif orientation_value == 8:
                            img = img.rotate(90, expand=True)
                except:
                    pass  # No EXIF data or other error
                
                # Resize if specified
                if settings['resize']:
                    img = img.resize(settings['resize'], Image.Resampling.LANCZOS)
                
                # Convert format if needed
                save_format = settings['format'] if settings['format'] else img.format
                if save_format == "JPEG" and img.mode in ("RGBA", "P"):
                    # Convert to RGB for JPEG
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == "P":
                        img = img.convert("RGBA")
                    background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
                    img = background
                
                # Save with compression
                save_kwargs = {}
                if save_format in ["JPEG", "WEBP"]:
                    save_kwargs['quality'] = settings['quality']
                    save_kwargs['optimize'] = True
                elif save_format == "PNG":
                    save_kwargs['optimize'] = True
                
                img.save(output_file, format=save_format, **save_kwargs)
                return True
                
        except Exception as e:
            raise Exception(f"Failed to compress {os.path.basename(input_file)}: {str(e)}")
    
    def compress_photos_batch(self, folder_path, settings):
        """Compress all photos in a folder"""
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp', '.gif'}
        image_files = [f for f in os.listdir(folder_path) 
                      if os.path.splitext(f.lower())[1] in image_extensions]
        
        total_files = len(image_files)
        processed = 0
        errors = []
        
        for i, filename in enumerate(image_files):
            if not self.is_compressing:
                break
            
            input_path = os.path.join(folder_path, filename)
            output_path = self.get_output_path(input_path)
            
            try:
                self.compress_photo(input_path, output_path, settings)
                processed += 1
            except Exception as e:
                errors.append(str(e))
            
            # Update progress
            progress = ((i + 1) / total_files) * 100
            self.root.after(0, self.update_progress, progress, f"PROCESSING {i+1}/{total_files}: {filename}")
        
        return processed, errors
    
    def parse_ffmpeg_progress(self, line):
        # Parse ffmpeg progress output
        if "time=" in line:
            time_match = re.search(r'time=(\d+):(\d+):(\d+\.\d+)', line)
            if time_match:
                hours, minutes, seconds = time_match.groups()
                total_seconds = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
                return total_seconds
        return None
    
    def run_video_compression(self, input_file, output_file):
        try:
            cmd = self.build_ffmpeg_command(input_file, output_file)
            
            # First, get video duration for progress calculation
            duration_cmd = [
                self.ffprobe_path, "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", input_file
            ]
            
            try:
                duration_result = subprocess.run(duration_cmd, capture_output=True, text=True, check=True)
                total_duration = float(duration_result.stdout.strip())
            except:
                total_duration = None
            
            # Run ffmpeg compression
            self.compression_process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                text=True, universal_newlines=True
            )
            
            # Monitor progress
            for line in iter(self.compression_process.stderr.readline, ''):
                if not self.is_compressing:
                    break
                
                current_time = self.parse_ffmpeg_progress(line)
                if current_time and total_duration:
                    progress = min((current_time / total_duration) * 100, 100)
                    time_remaining = (total_duration - current_time)
                    
                    # Format time remaining
                    if time_remaining > 3600:
                        time_str = f"{int(time_remaining/3600)}H {int((time_remaining%3600)/60)}M REMAINING"
                    elif time_remaining > 60:
                        time_str = f"{int(time_remaining/60)}M {int(time_remaining%60)}S REMAINING"
                    else:
                        time_str = f"{int(time_remaining)}S REMAINING"
                    
                    self.root.after(0, self.update_progress, progress, 
                                  f"PROCESSING... {current_time:.1f}S OF {total_duration:.1f}S | {time_str}")
            
            # Wait for process to complete
            return_code = self.compression_process.wait()
            
            if return_code == 0 and self.is_compressing:
                self.root.after(0, self.compression_complete, output_file)
            elif self.is_compressing:
                self.root.after(0, self.compression_error, "COMPRESSION FAILED")
            
        except Exception as e:
            self.root.after(0, self.compression_error, str(e).upper())
    
    def run_photo_compression(self, input_path):
        try:
            settings = self.get_photo_compression_settings()
            
            if os.path.isdir(input_path):
                # Batch processing
                processed, errors = self.compress_photos_batch(input_path, settings)
                
                if self.is_compressing:
                    if errors:
                        error_msg = f"COMPLETED WITH {len(errors)} ERRORS:\n" + "\n".join(errors[:5])
                        if len(errors) > 5:
                            error_msg += f"\n... AND {len(errors) - 5} MORE ERRORS"
                        self.root.after(0, self.compression_complete_with_errors, processed, error_msg)
                    else:
                        self.root.after(0, self.batch_compression_complete, processed)
                        
            else:
                # Single file processing
                output_path = self.get_output_path(input_path)
                self.root.after(0, self.update_progress, 50, "COMPRESSING IMAGE...")
                
                self.compress_photo(input_path, output_path, settings)
                
                if self.is_compressing:
                    self.root.after(0, self.compression_complete, output_path)
                    
        except Exception as e:
            self.root.after(0, self.compression_error, str(e).upper())
    
    def start_compression(self):
        input_path = self.file_path.get()
        
        if not input_path:
            messagebox.showerror("ERROR", "PLEASE SELECT A FILE FIRST!")
            return
        
        if not os.path.exists(input_path):
            messagebox.showerror("ERROR", "SELECTED FILE/FOLDER DOES NOT EXIST!")
            return
        
        if self.current_mode == "video":
            # Check FFmpeg availability
            if not self.ffmpeg_path or not os.path.exists(self.ffmpeg_path):
                self.offer_ffmpeg_download()
                return
            
            output_file = self.get_output_path(input_path)
            
            # Check if output directory exists
            output_dir = os.path.dirname(output_file)
            if not os.path.exists(output_dir):
                try:
                    os.makedirs(output_dir)
                except:
                    messagebox.showerror("ERROR", f"CANNOT CREATE OUTPUT DIRECTORY: {output_dir}")
                    return
        else:
            # Photo compression - check output directory
            output_dir = self.output_dir.get()
            if output_dir and not os.path.exists(output_dir):
                try:
                    os.makedirs(output_dir)
                except:
                    messagebox.showerror("ERROR", f"CANNOT CREATE OUTPUT DIRECTORY: {output_dir}")
                    return
        
        self.is_compressing = True
        self.compress_btn.config(state="disabled")
        self.cancel_btn.config(state="normal")
        self.progress_var.set(0)
        self.status_label.config(text="STARTING COMPRESSION...")
        self.progress_details.config(text="")
        
        # Start compression in separate thread
        if self.current_mode == "video":
            output_file = self.get_output_path(input_path)
            self.compression_thread = threading.Thread(
                target=self.run_video_compression, 
                args=(input_path, output_file)
            )
        else:
            self.compression_thread = threading.Thread(
                target=self.run_photo_compression, 
                args=(input_path,)
            )
        
        self.compression_thread.daemon = True
        self.compression_thread.start()
    
    def cancel_compression(self):
        self.is_compressing = False
        if self.compression_process:
            self.compression_process.terminate()
        self.reset_ui()
        self.status_label.config(text="COMPRESSION CANCELLED")
        self.progress_details.config(text="")
    
    def update_progress(self, progress, status):
        self.progress_var.set(progress)
        self.status_label.config(text=status)
        
        # Update progress details (time remaining, etc.)
        if "REMAINING" in status:
            self.progress_details.config(text=status.split("|")[-1].strip())
    
    def compression_complete(self, output_file):
        self.reset_ui()
        self.progress_var.set(100)
        self.status_label.config(text="COMPRESSION COMPLETED SUCCESSFULLY!")
        self.progress_details.config(text="")
        
        # Show file size comparison
        try:
            input_size = os.path.getsize(self.file_path.get())
            output_size = os.path.getsize(output_file)
            compression_ratio = (1 - output_size/input_size) * 100
            
            message = (f"FILE COMPRESSED SUCCESSFULLY!\n\n"
                      f"ORIGINAL SIZE: {input_size/(1024*1024):.1f} MB\n"
                      f"COMPRESSED SIZE: {output_size/(1024*1024):.1f} MB\n"
                      f"SIZE REDUCTION: {compression_ratio:.1f}%\n\n"
                      f"SAVED AS:\n{output_file}")
        except:
            message = f"FILE COMPRESSED SUCCESSFULLY!\nSAVED AS:\n{output_file}"
        
        messagebox.showinfo("SUCCESS", message)
    
    def batch_compression_complete(self, processed_count):
        self.reset_ui()
        self.progress_var.set(100)
        self.status_label.config(text="BATCH COMPRESSION COMPLETED SUCCESSFULLY!")
        self.progress_details.config(text="")
        
        messagebox.showinfo("BATCH COMPLETE", f"SUCCESSFULLY COMPRESSED {processed_count} IMAGES!")
    
    def compression_complete_with_errors(self, processed_count, error_msg):
        self.reset_ui()
        self.progress_var.set(100)
        self.status_label.config(text="BATCH COMPRESSION COMPLETED WITH ERRORS")
        self.progress_details.config(text="")
        
        messagebox.showwarning("BATCH COMPLETE WITH ERRORS", 
                             f"PROCESSED {processed_count} IMAGES.\n\n{error_msg}")
    
    def compression_error(self, error_msg):
        self.reset_ui()
        self.status_label.config(text="COMPRESSION FAILED")
        self.progress_details.config(text="")
        messagebox.showerror("ERROR", f"COMPRESSION FAILED:\n{error_msg}")
    
    def reset_ui(self):
        self.is_compressing = False
        self.compress_btn.config(state="normal")
        self.cancel_btn.config(state="disabled")

def main():
    root = tk.Tk()
    app = MediaCompressor(root)
    root.mainloop()

if __name__ == "__main__":
    main()
