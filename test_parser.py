import os
import sys
import json
import textwrap
import io
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageOps
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup

BOOKMARK_FILE = "bookmark.json"

class Day1ImageEreaderSimulator:
    def __init__(self, epub_path):
        self.width = 400
        self.height = 300
        self.epub_path = epub_path
        
        if not os.path.exists(epub_path):
            print(f"Error: Could not find '{epub_path}'!")
            sys.exit(1)
            
        self.font_size = 14
        try:
            self.font = ImageFont.truetype("Arial.ttf", self.font_size)
        except IOError:
            self.font = ImageFont.load_default()
            
        print("Parsing book architecture and generating page layouts...")
        self.book = epub.read_epub(epub_path)
        self.pages = self.generate_layout_engine()
        
        self.current_page = self.load_bookmark()
        if self.current_page >= len(self.pages):
            self.current_page = 0
        
        self.root = tk.Tk()
        self.root.title("E-Reader Image & Text Simulator")
        self.root.geometry(f"{self.width}x{self.height}")
        self.root.resizable(False, False)
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.screen_label = tk.Label(self.root)
        self.screen_label.pack()
        
        self.root.bind("<Right>", self.next_page)
        self.root.bind("<Left>", self.prev_page)
        
        self.update_virtual_screen()

    def generate_layout_engine(self):
        pages = []
        test_line = "M" * 100
        while self.font.getlength(test_line) > (self.width - 30):
            test_line = test_line[:-1]
        chars_per_line = len(test_line)
        
        bbox = self.font.getbbox("M")
        line_height = (bbox[3] - bbox[1]) + 6
        max_lines = (self.height - 30) // line_height
        
        current_text_lines = []

        for item in self.book.get_items():
            if item.get_type() == ebooklib.ITEM_DOCUMENT:
                soup = BeautifulSoup(item.get_content(), 'html.parser')
                for element in soup.find_all(['p', 'h1', 'h2', 'h3', 'img']):
                    if element.name == 'img':
                        while current_text_lines:
                            pages.append({"type": "text", "content": current_text_lines[:max_lines]})
                            current_text_lines = current_text_lines[max_lines:]
                        img_src = element.get('src')
                        for img_item in self.book.get_items():
                            if img_item.get_type() == ebooklib.ITEM_IMAGE and img_src in img_item.get_name():
                                pages.append({"type": "image", "content": img_item.get_content()})
                                break
                    else:
                        text_block = element.get_text().strip()
                        if not text_block:
                            continue
                        wrapped = textwrap.wrap(text_block, width=chars_per_line)
                        current_text_lines.extend(wrapped)
                        current_text_lines.append("")
                        
                        while len(current_text_lines) >= max_lines:
                            pages.append({"type": "text", "content": current_text_lines[:max_lines]})
                            current_text_lines = current_text_lines[max_lines:]

        while current_text_lines:
            pages.append({"type": "text", "content": current_text_lines[:max_lines]})
            current_text_lines = current_text_lines[max_lines:]
            
        return pages

    def update_virtual_screen(self):
        if not self.pages:
            return
            
        canvas = Image.new('1', (self.width, self.height), 255)
        page_data = self.pages[self.current_page]
        
        if page_data["type"] == "text":
            draw = ImageDraw.Draw(canvas)
            lines = page_data["content"]
            bbox = self.font.getbbox("M")
            line_height = (bbox[3] - bbox[1]) + 6
            y_cursor = 15
            
            for line in lines:
                draw.text((15, y_cursor), line, font=self.font, fill=0)
                y_cursor += line_height
                
        elif page_data["type"] == "image":
            raw_img = Image.open(io.BytesIO(page_data["content"]))
            raw_img = ImageOps.contain(raw_img, (self.width - 20, self.height - 40))
            raw_img = raw_img.convert('1')
            x_offset = (self.width - raw_img.width) // 2
            y_offset = (self.height - raw_img.height) // 2
            canvas.paste(raw_img, (x_offset, y_offset))

        draw_footer = ImageDraw.Draw(canvas)
        footer = f"Page {self.current_page + 1} of {len(self.pages)}  [<- Prev] [Next ->]"
        draw_footer.text((15, self.height - 20), footer, font=self.font, fill=0)
        
        self.tk_image = ImageTk.PhotoImage(canvas)
        self.screen_label.config(image=self.tk_image)

    def next_page(self, event):
        if self.current_page < len(self.pages) - 1:
            self.current_page += 1
            self.update_virtual_screen()

    def prev_page(self, event):
        if self.current_page > 0:
            self.current_page -= 1
            self.update_virtual_screen()

    def save_bookmark(self):
        bookmarks = {}
        if os.path.exists(BOOKMARK_FILE):
            try:
                with open(BOOKMARK_FILE, "r") as f:
                    bookmarks = json.load(f)
            except Exception:
                bookmarks = {}

        bookmarks[self.epub_path] = self.current_page

        with open(BOOKMARK_FILE, "w") as f:
            json.dump(bookmarks, f)
        print(f"Progress saved for '{self.epub_path}' at page: {self.current_page + 1}")

    def load_bookmark(self):
        if os.path.exists(BOOKMARK_FILE):
            try:
                with open(BOOKMARK_FILE, "r") as f:
                    bookmarks = json.load(f)
                    if self.epub_path in bookmarks:
                        saved_page = bookmarks[self.epub_path]
                        print(f"Resuming '{self.epub_path}' from Page {saved_page + 1}")
                        return saved_page
            except Exception:
                return 0
        return 0

    def on_close(self):
        self.save_bookmark()
        self.root.destroy()

    def start(self):
        self.root.mainloop()

if __name__ == "__main__":
    # 1. Look inside the current folder for any files ending in .epub
    epub_files = [f for f in os.listdir(".") if f.endswith(".epub")]
    
    if not epub_files:
        print("Error: No .epub files found in your project folder!")
        sys.exit(1)
        
    if len(epub_files) == 1:
        target_book = epub_files[0]
    else:
        # 2. If there are multiple books, force the terminal to print a selection menu
        print("\n=== AVAILABLE BOOKS IN FOLDER ===")
        for index, filename in enumerate(epub_files):
            print(f"[{index + 1}] {filename}")
        print("=================================")
        
        try:
            choice = int(input("Type the number of the book you want to read: "))
            target_book = epub_files[choice - 1]
        except (ValueError, IndexError):
            print("Invalid choice. Opening the first book by default.")
            target_book = epub_files[0]

    app = Day1ImageEreaderSimulator(target_book)
    app.start()