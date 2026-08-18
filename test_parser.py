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
        """Processes the EPUB file element by element to build text and image pages."""
        pages = []
        
        # Calculate text boundaries
        test_line = "M" * 100
        while self.font.getlength(test_line) > (self.width - 30):
            test_line = test_line[:-1]
        chars_per_line = len(test_line)
        
        bbox = self.font.getbbox("M")
        line_height = (bbox[3] - bbox[1]) + 6
        max_lines = (self.height - 30) // line_height
        
        current_text_lines = []

        # Loop through every internal file inside the EPUB package
        for item in self.book.get_items():
            if item.get_type() == ebooklib.ITEM_DOCUMENT:
                soup = BeautifulSoup(item.get_content(), 'html.parser')
                
                # Walk through the HTML structure body line by line
                for element in soup.find_all(['p', 'h1', 'h2', 'h3', 'img']):
                    
                    # CASE 1: The element is an embedded image tag
                    if element.name == 'img':
                        # If we have leftover text lines waiting, flush them to a page first
                        while current_text_lines:
                            pages.append({"type": "text", "content": current_text_lines[:max_lines]})
                            current_text_lines = current_text_lines[max_lines:]
                            
                        # Extract the raw graphic file name from the HTML tag
                        img_src = element.get('src')
                        # Find the corresponding image data chunk inside the EPUB package
                        for img_item in self.book.get_items():
                            if img_item.get_type() == ebooklib.ITEM_IMAGE and img_src in img_item.get_name():
                                pages.append({"type": "image", "content": img_item.get_content()})
                                break
                                
                    # CASE 2: The element is a text paragraph or header block
                    else:
                        text_block = element.get_text().strip()
                        if not text_block:
                            continue
                        wrapped = textwrap.wrap(text_block, width=chars_per_line)
                        current_text_lines.extend(wrapped)
                        current_text_lines.append("") # Empty space between paragraphs
                        
                        # Pack complete line sets into distinct pages
                        while len(current_text_lines) >= max_lines:
                            pages.append({"type": "text", "content": current_text_lines[:max_lines]})
                            current_text_lines = current_text_lines[max_lines:]

        # Catch any trailing text lines at the end of the book
        while current_text_lines:
            pages.append({"type": "text", "content": current_text_lines[:max_lines]})
            current_text_lines = current_text_lines[max_lines:]
            
        return pages

    def update_virtual_screen(self):
        if not self.pages:
            return
            
        # Create a fresh 1-bit monochrome digital canvas
        canvas = Image.new('1', (self.width, self.height), 255)
        page_data = self.pages[self.current_page]
        
        if page_data["type"] == "text":
            # RENDER TEXT PAGE
            draw = ImageDraw.Draw(canvas)
            lines = page_data["content"]
            bbox = self.font.getbbox("M")
            line_height = (bbox[3] - bbox[1]) + 6
            y_cursor = 15
            
            for line in lines:
                draw.text((15, y_cursor), line, font=self.font, fill=0)
                y_cursor += line_height
                
        elif page_data["type"] == "image":
            # RENDER IMAGE PAGE
            # Read the raw byte array data directly out of the memory cache stack
            raw_img = Image.open(io.BytesIO(page_data["content"]))
            
            # Convert image to pure greyscale/monochrome layout style to match E-ink panels
            raw_img = ImageOps.contain(raw_img, (self.width - 20, self.height - 40))
            raw_img = raw_img.convert('1')
            
            # Center the image perfectly on our canvas frame
            x_offset = (self.width - raw_img.width) // 2
            y_offset = (self.height - raw_img.height) // 2
            canvas.paste(raw_img, (x_offset, y_offset))

        # Add a unified footer to all page layouts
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
        data = {"last_page": self.current_page}
        with open(BOOKMARK_FILE, "w") as f:
            json.dump(data, f)
        print(f"Progress saved! Saved page: {self.current_page + 1}")

    def load_bookmark(self):
        if os.path.exists(BOOKMARK_FILE):
            try:
                with open(BOOKMARK_FILE, "r") as f:
                    data = json.load(f)
                    print(f"Resuming from previous bookmark: Page {data['last_page'] + 1}")
                    return data.get("last_page", 0)
            except Exception:
                return 0
        return 0

    def on_close(self):
        self.save_bookmark()
        self.root.destroy()

    def start(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = Day1ImageEreaderSimulator("book.epub")
    app.start()