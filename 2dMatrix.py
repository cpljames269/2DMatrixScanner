import os
import shutil
import fitz
import pyzxing
from PIL import Image
import io
import json

# Ensure the "cropped_images" folder exists and clear it before processing
output_folder = "cropped_images"
if os.path.exists(output_folder):
    for file in os.listdir(output_folder):
        if file.endswith(".png"):
            os.remove(os.path.join(output_folder, file))
else:
    os.makedirs(output_folder)  # Create folder if it doesn't exist


# Automatically detect the PDF file in the same directory
pdf_files = [f for f in os.listdir() if f.lower().endswith('.pdf')]

if len(pdf_files) == 0:
    print("❌ No PDF found in the directory.")
    exit()
elif len(pdf_files) > 1:
    print("❌ Multiple PDFs found. Ensure only one is present.")
    exit()

pdf_path = pdf_files[0]  # Use the found PDF file
print(f"📄 Processing file: {pdf_path}")

# Open the detected PDF
doc = fitz.open(pdf_path)

sets_info = []
page_idx = 0
reader = pyzxing.BarCodeReader()

corner_crop_size = 400  # Change up to 900 to increase DPI or lower to decrease DPI

# Arrays for split values
pages_per_set_list = []
global_page_number_list = []

# Check page to fix problems
check_to_fix_list = []

def crop_corner(image, corner_size, position):
    width, height = image.size
    if position == 'top_left':
        return image.crop((0, 0, corner_size, corner_size))
    elif position == 'top_right':
        return image.crop((width - corner_size, 0, width, corner_size))
    elif position == 'bottom_left':
        return image.crop((0, height - corner_size, corner_size, height))
    elif position == 'bottom_right':
        return image.crop((width - corner_size, height - corner_size, width, height))

while page_idx < len(doc):
    page = doc.load_page(page_idx)
    pix = page.get_pixmap(dpi=600)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    print(f"Processing page {page_idx + 1}")

    decoded = False
    for position in ['top_left', 'top_right', 'bottom_left', 'bottom_right']:
        cropped = crop_corner(image, corner_crop_size, position)
        temp_crop_path = f"temp_crop_{page_idx + 1}_{position}.png"
        cropped.save(temp_crop_path)

        barcode = reader.decode(temp_crop_path)
        if barcode:
            value = barcode[0].get('parsed', '').strip()
            print(f"Decoded from {position}: {value}")

            if value.isdigit() and (len(value) == 7 or len(value) == 8):
                page_in_set = int(value[:2])
                pages_per_set = int(value[2:4])
                global_page_number = int(value[4:])

                sets_info.append({
                    "page_in_set": page_in_set,
                    "pages_per_set": pages_per_set,
                    "set_start_global_page": global_page_number
                })

                # Append to split arrays
                pages_per_set_list.append(pages_per_set)
                global_page_number_list.append(global_page_number)

                # Check if page_in_set is 1, else mark for review
                if page_in_set != 1:
                    print(f"⚠️ Detected page_in_set != 1 at global page {global_page_number}. Marking for review.")
                    check_to_fix_list.append(global_page_number)

                print(f"✅ Set page number: {page_in_set}, Pages per set: {pages_per_set}, Global page number: {global_page_number}")
                page_idx += pages_per_set
                decoded = True
                break  # Move to next page set
            else:
                print(f"❌ Invalid barcode format: {value}")
        else:
            print(f"❌ No QR detected in {position}")

    if not decoded:
        print(f"⚠️ No valid barcode found on page {page_idx + 1}, moving to next page.")
        page_idx += 1  # Move to next page if no barcode found

# Save set information to JSON
with open("sets_info.json", "w") as f:
    json.dump(sets_info, f, indent=4)

# Save the two new arrays to separate JSON files
with open("pages_per_set.json", "w") as f:
    json.dump(pages_per_set_list, f, indent=4)

with open("global_page_numbers.json", "w") as f:
    json.dump(global_page_number_list, f, indent=4)

# Save check_to_fix_list to JSON
with open("check_to_fix.json", "w") as f:
    json.dump(check_to_fix_list, f, indent=4)

# Create the "cropped_images" folder if it doesn't exist
output_folder = "cropped_images"
os.makedirs(output_folder, exist_ok=True)

# Move all .png files to the "cropped_images" folder
for file in os.listdir():
    if file.endswith(".png"):
        shutil.move(file, os.path.join(output_folder, file))

print(f"Moved all cropped images to '{output_folder}' folder.")    


print("Saved set info to sets_info.json")
print("Saved pages_per_set to pages_per_set.json")
print("Saved global_page_number to global_page_numbers.json")
print("Saved check_to_fix to check_to_fix.json")



