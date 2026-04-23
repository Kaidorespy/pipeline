import tkinter as tk
from tkinter import ttk, messagebox
import pyperclip
import os
import re
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageGrab

# Image compression settings
MAX_DIMENSION = 1200  # Max width or height
JPEG_QUALITY = 70     # JPEG quality (1-100)

class ClipboardStash:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Clipboard Stash")
        self.root.geometry("500x600")
        self.root.attributes('-topmost', True)

        self.clipboard_history = []
        self.stash = []
        self.last_clipboard = ""
        self.ignore_next_copy = None  # To ignore our own clipboard writes
        self.output_dir = Path(__file__).parent / "shared"
        self.output_dir.mkdir(exist_ok=True)

        self.minimal_mode = False
        self.full_widgets = []  # Widgets to hide in minimal mode

        self.setup_ui()
        self.setup_minimal_ui()
        self.poll_clipboard()

    def setup_ui(self):
        # Top controls
        top_frame = ttk.Frame(self.root, padding=5)
        top_frame.pack(fill='x')
        self.top_frame = top_frame

        self.pin_var = tk.BooleanVar(value=True)
        pin_check = ttk.Checkbutton(top_frame, text="Pin on top", variable=self.pin_var,
                                     command=self.toggle_pin)
        pin_check.pack(side='left')

        # Minimal mode toggle
        self.minimal_btn = ttk.Button(top_frame, text="◀", width=3, command=self.toggle_minimal)
        self.minimal_btn.pack(side='left', padx=5)

        ttk.Button(top_frame, text="Clear History", command=self.clear_history).pack(side='right', padx=5)
        ttk.Button(top_frame, text="Clear Stash", command=self.clear_stash).pack(side='right')

        # Clipboard history section
        history_label = ttk.Label(self.root, text="Clipboard History (click to add to stash)",
                  font=('Segoe UI', 10, 'bold'))
        history_label.pack(anchor='w', padx=10, pady=(10,5))
        self.full_widgets.append(history_label)

        history_frame = ttk.Frame(self.root)
        history_frame.pack(fill='both', expand=True, padx=10, pady=5)
        self.history_frame = history_frame
        self.full_widgets.append(history_frame)

        self.history_listbox = tk.Listbox(history_frame, height=8, font=('Consolas', 12), selectmode='extended')
        history_scroll = ttk.Scrollbar(history_frame, orient='vertical', command=self.history_listbox.yview)
        self.history_listbox.configure(yscrollcommand=history_scroll.set)

        self.history_listbox.pack(side='left', fill='both', expand=True)
        history_scroll.pack(side='right', fill='y')
        self.history_listbox.bind('<Double-Button-1>', self.add_to_stash)

        # Buttons for adding to stash
        add_buttons_frame = ttk.Frame(self.root)
        add_buttons_frame.pack(pady=5)
        self.full_widgets.append(add_buttons_frame)
        ttk.Button(add_buttons_frame, text="Add Selected to Stash", command=self.add_to_stash).pack(side='left', padx=2)
        ttk.Button(add_buttons_frame, text="Add Selected as One", command=self.add_to_stash_combined).pack(side='left', padx=2)

        # Stash section
        stash_label = ttk.Label(self.root, text="Stash (items to share)",
                  font=('Segoe UI', 10, 'bold'))
        stash_label.pack(anchor='w', padx=10, pady=(10,5))
        self.full_widgets.append(stash_label)

        stash_frame = ttk.Frame(self.root)
        stash_frame.pack(fill='both', expand=True, padx=10, pady=5)
        self.full_widgets.append(stash_frame)

        self.stash_listbox = tk.Listbox(stash_frame, height=8, font=('Consolas', 12), selectmode='extended')
        stash_scroll = ttk.Scrollbar(stash_frame, orient='vertical', command=self.stash_listbox.yview)
        self.stash_listbox.configure(yscrollcommand=stash_scroll.set)

        self.stash_listbox.pack(side='left', fill='both', expand=True)
        stash_scroll.pack(side='right', fill='y')
        self.stash_listbox.bind('<Double-Button-1>', self.remove_from_stash)

        remove_btn = ttk.Button(self.root, text="Remove Selected from Stash", command=self.remove_from_stash)
        remove_btn.pack(pady=5)
        self.full_widgets.append(remove_btn)

        # Share buttons frame
        share_frame = ttk.Frame(self.root)
        share_frame.pack(pady=15)
        self.full_widgets.append(share_frame)

        share_btn = ttk.Button(share_frame, text="Share with Claude", command=self.share_with_claude)
        share_btn.pack(side='left', padx=5)

        # Quick share button with indicator
        self.quick_share_btn = tk.Button(share_frame, text="⚡ Quick Share", command=self.quick_share,
                                          bg='#e0e0e0', activebackground='#c0c0c0', relief='raised', bd=2)
        self.quick_share_btn.pack(side='left', padx=5)

        # Clean clipboard button
        self.clean_btn = tk.Button(share_frame, text="Clean", command=self.clean_clipboard,
                                    bg='#e0e0e0', activebackground='#c0c0c0', relief='raised', bd=2)
        self.clean_btn.pack(side='left', padx=5)

        # Output display
        self.output_text = tk.Text(self.root, height=4, font=('Consolas', 9), wrap='word')
        self.output_text.pack(fill='x', padx=10, pady=(0,10))
        self.output_text.insert('1.0', "File paths will appear here after sharing...")
        self.output_text.config(state='disabled')
        self.full_widgets.append(self.output_text)

    def setup_minimal_ui(self):
        """Create the minimal mode UI (hidden initially)."""
        self.minimal_frame = ttk.Frame(self.root)
        # Don't pack yet - will be shown when toggling to minimal

        # Left side: compact history listbox
        self.mini_history = tk.Listbox(self.minimal_frame, height=6, width=18, font=('Consolas', 9), selectmode='extended')
        self.mini_history.pack(side='left', fill='both', expand=True, padx=(5,2), pady=5)
        self.mini_history.bind('<Double-Button-1>', self.mini_add_to_stash)

        # Right side: button column
        btn_frame = ttk.Frame(self.minimal_frame)
        btn_frame.pack(side='right', fill='y', padx=(2,5), pady=5)

        btn_style = {'width': 3, 'font': ('Segoe UI', 11)}

        # + Add to stash
        self.mini_add_btn = tk.Button(btn_frame, text="+", command=self.mini_add_to_stash,
                                       bg='#e0e0e0', **btn_style)
        self.mini_add_btn.pack(pady=1)

        # ++ Add as one
        self.mini_combine_btn = tk.Button(btn_frame, text="++", command=self.mini_add_combined,
                                           bg='#e0e0e0', **btn_style)
        self.mini_combine_btn.pack(pady=1)

        # 📤 Share with Claude
        self.mini_share_btn = tk.Button(btn_frame, text="📤", command=self.share_with_claude,
                                         bg='#e0e0e0', **btn_style)
        self.mini_share_btn.pack(pady=1)

        # ⚡ Quick share
        self.mini_quick_btn = tk.Button(btn_frame, text="⚡", command=self.mini_quick_share,
                                         bg='#e0e0e0', **btn_style)
        self.mini_quick_btn.pack(pady=1)

        # 🧹 Clean
        self.mini_clean_btn = tk.Button(btn_frame, text="🧹", command=self.mini_clean,
                                         bg='#e0e0e0', **btn_style)
        self.mini_clean_btn.pack(pady=1)

        # ▶ Expand
        self.mini_expand_btn = tk.Button(btn_frame, text="▶", command=self.toggle_minimal,
                                          bg='#d0d0d0', **btn_style)
        self.mini_expand_btn.pack(pady=1)

    def toggle_minimal(self):
        """Toggle between full and minimal mode."""
        if self.minimal_mode:
            # Switch to full mode
            self.minimal_frame.pack_forget()
            self.top_frame.pack(fill='x')
            for w in self.full_widgets:
                w.pack()
            # Re-layout properly
            self.root.geometry("500x600")
            self.minimal_btn.config(text="◀")
            self.minimal_mode = False
            # Sync history
            self.refresh_history_list()
        else:
            # Switch to minimal mode
            self.top_frame.pack_forget()
            for w in self.full_widgets:
                w.pack_forget()
            self.minimal_frame.pack(fill='both', expand=True)
            self.root.geometry("200x180")
            self.minimal_mode = True
            # Sync history to mini listbox
            self.refresh_mini_history()

    def refresh_mini_history(self):
        """Refresh the minimal mode history listbox."""
        self.mini_history.delete(0, tk.END)
        for i, item in enumerate(self.clipboard_history):
            preview = item[:20].replace('\n', ' ').replace('\r', '')
            if len(item) > 20:
                preview += "…"
            self.mini_history.insert(tk.END, preview)

    def mini_add_to_stash(self, event=None):
        """Add selected items to stash (minimal mode)."""
        selection = self.mini_history.curselection()
        if selection:
            for idx in selection:
                item = self.clipboard_history[idx]
                if item not in self.stash:
                    self.stash.append(item)
            self.flash_button(self.mini_add_btn, '#90EE90')

    def mini_add_combined(self, event=None):
        """Add selected as one combined item (minimal mode)."""
        selection = self.mini_history.curselection()
        if selection:
            items = [self.clipboard_history[idx] for idx in reversed(selection)]
            combined = "\n\n".join(items)
            if combined not in self.stash:
                self.stash.append(combined)
            self.flash_button(self.mini_combine_btn, '#90EE90')

    def mini_quick_share(self):
        """Quick share with flash on mini button."""
        try:
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                self.quick_share_image_mini(img)
                return

            content = pyperclip.paste()
            if not content or not content.strip():
                self.flash_button(self.mini_quick_btn, '#ff6666')
                return

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"stash_{timestamp}_1.txt"
            filepath = self.output_dir / filename

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)

            path_str = str(filepath)
            self.ignore_next_copy = path_str
            self.last_clipboard = path_str
            pyperclip.copy(path_str)
            self.flash_button(self.mini_quick_btn, '#90EE90')
        except Exception:
            self.flash_button(self.mini_quick_btn, '#ff6666')

    def quick_share_image_mini(self, img):
        """Quick share image with mini button flash."""
        try:
            if img.mode in ('RGBA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[3])
                else:
                    background.paste(img)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')

            if max(img.size) > MAX_DIMENSION:
                ratio = MAX_DIMENSION / max(img.size)
                new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
                img = img.resize(new_size, Image.LANCZOS)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"img_{timestamp}.jpg"
            filepath = self.output_dir / filename
            img.save(filepath, "JPEG", quality=JPEG_QUALITY, optimize=True)

            path_str = str(filepath)
            self.ignore_next_copy = path_str
            self.last_clipboard = path_str
            pyperclip.copy(path_str)
            self.flash_button(self.mini_quick_btn, '#4ecdc4')
        except Exception:
            self.flash_button(self.mini_quick_btn, '#ff6666')

    def mini_clean(self):
        """Clean clipboard with mini button flash."""
        try:
            content = pyperclip.paste()
            if not content or not content.strip():
                self.flash_button(self.mini_clean_btn, '#ff6666')
                return

            text = content.replace('\r\n', '\n').replace('\r', '\n')
            text = text.replace('\n\n', '\x00PARA\x00')
            text = text.replace('\n', ' ')
            text = text.replace('\x00PARA\x00', '\n\n')
            text = re.sub(r' +', ' ', text)
            text = re.sub(r' *\n\n *', '\n\n', text)
            lines = [line.strip() for line in text.split('\n')]
            text = '\n'.join(lines).strip()

            self.ignore_next_copy = text
            self.last_clipboard = text
            pyperclip.copy(text)
            self.flash_button(self.mini_clean_btn, '#90EE90')
        except Exception:
            self.flash_button(self.mini_clean_btn, '#ff6666')

    def flash_button(self, btn, color):
        """Generic button flash."""
        original_bg = btn.cget('bg')
        btn.config(bg=color)
        self.root.after(300, lambda: btn.config(bg=original_bg))

    def toggle_pin(self):
        self.root.attributes('-topmost', self.pin_var.get())

    def poll_clipboard(self):
        try:
            current = pyperclip.paste()
            if current and current != self.last_clipboard and len(current.strip()) > 0:
                self.last_clipboard = current
                # Skip if this is our own clipboard write (file paths from sharing)
                if self.ignore_next_copy and current == self.ignore_next_copy:
                    self.ignore_next_copy = None
                else:
                    # Add to front, limit to 10
                    self.clipboard_history.insert(0, current)
                    self.clipboard_history = self.clipboard_history[:10]
                    if self.minimal_mode:
                        self.refresh_mini_history()
                    else:
                        self.refresh_history_list()
        except:
            pass
        self.root.after(500, self.poll_clipboard)

    def refresh_history_list(self):
        self.history_listbox.delete(0, tk.END)
        for i, item in enumerate(self.clipboard_history):
            preview = item[:80].replace('\n', ' ').replace('\r', '')
            if len(item) > 80:
                preview += "..."
            self.history_listbox.insert(tk.END, f"{i+1}. {preview}")
            # Zebra striping
            bg_color = '#ffffff' if i % 2 == 0 else '#f0f0f0'
            self.history_listbox.itemconfig(i, bg=bg_color)

    def refresh_stash_list(self):
        self.stash_listbox.delete(0, tk.END)
        for i, item in enumerate(self.stash):
            preview = item[:80].replace('\n', ' ').replace('\r', '')
            if len(item) > 80:
                preview += "..."
            self.stash_listbox.insert(tk.END, f"{i+1}. {preview}")
            # Zebra striping
            bg_color = '#ffffff' if i % 2 == 0 else '#f0f0f0'
            self.stash_listbox.itemconfig(i, bg=bg_color)

    def add_to_stash(self, event=None):
        selection = self.history_listbox.curselection()
        if selection:
            for idx in selection:
                item = self.clipboard_history[idx]
                if item not in self.stash:
                    self.stash.append(item)
            self.refresh_stash_list()

    def add_to_stash_combined(self, event=None):
        """Add multiple selected history items as a single combined stash entry."""
        selection = self.history_listbox.curselection()
        if selection:
            # Combine items in selection order (which is top-to-bottom in the list)
            # Reverse so oldest content comes first in the combined text
            items = [self.clipboard_history[idx] for idx in reversed(selection)]
            combined = "\n\n".join(items)
            if combined not in self.stash:
                self.stash.append(combined)
            self.refresh_stash_list()

    def remove_from_stash(self, event=None):
        selection = self.stash_listbox.curselection()
        if selection:
            # Delete in reverse order so indices don't shift
            for idx in reversed(selection):
                del self.stash[idx]
            self.refresh_stash_list()

    def clear_history(self):
        self.clipboard_history = []
        self.refresh_history_list()

    def clear_stash(self):
        self.stash = []
        self.refresh_stash_list()

    def share_with_claude(self):
        if not self.stash:
            if self.minimal_mode:
                self.flash_button(self.mini_share_btn, '#ff6666')
            else:
                messagebox.showinfo("Empty Stash", "Add items to stash first!")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_paths = []

        for i, content in enumerate(self.stash, 1):
            filename = f"stash_{timestamp}_{i}.txt"
            filepath = self.output_dir / filename
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            file_paths.append(str(filepath))

        # Copy paths to clipboard for easy sharing (and ignore it in history)
        paths_text = "\n".join(file_paths)
        self.ignore_next_copy = paths_text
        self.last_clipboard = paths_text  # Also update last_clipboard to prevent duplicate detection
        pyperclip.copy(paths_text)

        if self.minimal_mode:
            self.flash_button(self.mini_share_btn, '#90EE90')
        else:
            # Show paths
            self.output_text.config(state='normal')
            self.output_text.delete('1.0', tk.END)
            self.output_text.insert('1.0', "Files saved:\n" + "\n".join(file_paths))
            self.output_text.config(state='disabled')
            messagebox.showinfo("Shared!", f"Saved {len(file_paths)} file(s).\nPaths copied to clipboard!")

        # Clear stash after sharing
        self.stash = []
        if not self.minimal_mode:
            self.refresh_stash_list()

    def quick_share(self):
        """Instantly save clipboard to file and copy path - no dialogs."""
        try:
            # Check for image in clipboard first
            img = ImageGrab.grabclipboard()

            if isinstance(img, Image.Image):
                # Handle image: compress and save
                self.quick_share_image(img)
                return

            # Fall back to text handling
            content = pyperclip.paste()
            if not content or not content.strip():
                self.flash_quick_share('#ff6666')  # Red flash for empty
                return

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"stash_{timestamp}_1.txt"
            filepath = self.output_dir / filename

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)

            # Copy path to clipboard
            path_str = str(filepath)
            self.ignore_next_copy = path_str
            self.last_clipboard = path_str
            pyperclip.copy(path_str)

            # Green flash to indicate success
            self.flash_quick_share('#90EE90')

        except Exception:
            self.flash_quick_share('#ff6666')  # Red flash for error

    def quick_share_image(self, img):
        """Compress and save an image from clipboard."""
        try:
            # Convert to RGB if necessary (for JPEG)
            if img.mode in ('RGBA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[3])
                else:
                    background.paste(img)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')

            # Resize if too large
            if max(img.size) > MAX_DIMENSION:
                ratio = MAX_DIMENSION / max(img.size)
                new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
                img = img.resize(new_size, Image.LANCZOS)

            # Save compressed
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"img_{timestamp}.jpg"
            filepath = self.output_dir / filename
            img.save(filepath, "JPEG", quality=JPEG_QUALITY, optimize=True)

            # Copy path to clipboard
            path_str = str(filepath)
            self.ignore_next_copy = path_str
            self.last_clipboard = path_str
            pyperclip.copy(path_str)

            # Cyan flash for image success (distinct from green text)
            self.flash_quick_share('#4ecdc4')

        except Exception:
            self.flash_quick_share('#ff6666')

    def flash_quick_share(self, color):
        """Flash the quick share button to indicate action completed."""
        original_bg = self.quick_share_btn.cget('bg')
        self.quick_share_btn.config(bg=color)
        self.root.after(300, lambda: self.quick_share_btn.config(bg=original_bg))

    def clean_clipboard(self):
        """Clean up clipboard text: fix line breaks and normalize spaces."""
        try:
            content = pyperclip.paste()
            if not content or not content.strip():
                self.flash_clean('#ff6666')  # Red flash for empty
                return

            # Normalize line endings
            text = content.replace('\r\n', '\n').replace('\r', '\n')

            # Preserve paragraph breaks (double newlines) by replacing with placeholder
            text = text.replace('\n\n', '\x00PARA\x00')

            # Replace single newlines with spaces (these are the mid-sentence breaks)
            text = text.replace('\n', ' ')

            # Restore paragraph breaks
            text = text.replace('\x00PARA\x00', '\n\n')

            # Normalize multiple spaces to single space
            text = re.sub(r' +', ' ', text)

            # Clean up spaces around paragraph breaks
            text = re.sub(r' *\n\n *', '\n\n', text)

            # Strip leading/trailing whitespace from each line
            lines = text.split('\n')
            lines = [line.strip() for line in lines]
            text = '\n'.join(lines)

            # Final trim
            text = text.strip()

            # Update clipboard
            self.ignore_next_copy = text
            self.last_clipboard = text
            pyperclip.copy(text)

            # Green flash for success
            self.flash_clean('#90EE90')

        except Exception:
            self.flash_clean('#ff6666')

    def flash_clean(self, color):
        """Flash the clean button to indicate action completed."""
        original_bg = self.clean_btn.cget('bg')
        self.clean_btn.config(bg=color)
        self.root.after(300, lambda: self.clean_btn.config(bg=original_bg))

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = ClipboardStash()
    app.run()
