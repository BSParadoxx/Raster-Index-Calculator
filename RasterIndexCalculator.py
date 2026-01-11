
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import numpy as np
import rasterio
import matplotlib.pyplot as plt

class RasterIndexCalculator:
    def __init__(top, root):
        top.root = root
        top.root.title("Raster Index Calculator")
        top.root.geometry("400x600")
        top.root.configure(bg="#f0f8ff")  # Light blue background

        top.bands = {}
        top.band_files = {}
        top.transform = None
        top.crs = None
        top.origin = (300000.116, 2990220.049)

        # UI Components
        top.create_ui()

    def create_ui(top):
        title_label = tk.Label(
            top.root, text="Raster Index Calculator",
            font=("Arial", 18, "bold"), bg="#4682b4", fg="white", pady=10
        )
        title_label.pack(fill="x")

        button_frame = tk.Frame(top.root, bg="#f0f8ff")
        button_frame.pack(pady=20)

        button_style = {"padx": 10, "pady": 5, "bg": "#4682b4", "fg": "white", "font": ("Arial", 12, "bold")}
        tk.Button(button_frame, text="Upload Red Band", command=lambda: top.upload_band('Red'), **button_style).pack(pady=5)
        tk.Button(button_frame, text="Upload Green Band", command=lambda: top.upload_band('Green'), **button_style).pack(pady=5)
        tk.Button(button_frame, text="Upload NIR Band", command=lambda: top.upload_band('NIR'), **button_style).pack(pady=5)
        tk.Button(button_frame, text="Upload SWIR Band", command=lambda: top.upload_band('SWIR'), **button_style).pack(pady=5)

        tk.Button(top.root, text="Set Coordinate System", command=top.set_coordinate_system, **button_style).pack(pady=10)

        top.index_frame = tk.Frame(top.root, bg="#f0f8ff")
        top.index_frame.pack(pady=20)

        footer_label = tk.Label(
            top.root, text="Developed using Python Libraries by [Pragyan, Shisir and Rishav]",
            font=("Arial", 10, "italic"), bg="#f0f8ff", fg="#4682b4"
        )
        footer_label.pack(side="bottom", pady=10)

    def upload_band(top, band_name):
        band_path = filedialog.askopenfilename(
            title=f"Select {band_name} Band Raster File", filetypes=[("TIFF files", "*.tif"), ("All files", "*.*")]
        )

        if not band_path:
            messagebox.showwarning("No File Selected", f"Please select a file for {band_name} band.")
            return

        try:
            with rasterio.open(band_path) as src:
                top.bands[band_name] = src.read(1)
                top.band_files[band_name] = band_path
                if not top.transform:
                    top.transform = src.transform
                if not top.crs:
                    top.crs = src.crs

            messagebox.showinfo("Success", f"{band_name} Band uploaded successfully.")
            top.check_all_bands_uploaded()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load {band_name} band: {e}")

    def check_all_bands_uploaded(top):
        if all(band in top.bands for band in ['Red', 'Green', 'NIR', 'SWIR']):
            top.create_index_buttons()

    def create_index_buttons(top):
        for widget in top.index_frame.winfo_children():
            widget.destroy()

        button_style = {"padx": 10, "pady": 5, "bg": "#32cd32", "fg": "white", "font": ("Arial", 12, "bold")}
        tk.Button(top.index_frame, text="Calculate NDVI", command=top.calculate_ndvi, **button_style).pack(pady=5)
        tk.Button(top.index_frame, text="Calculate NDWI", command=top.calculate_ndwi, **button_style).pack(pady=5)
        tk.Button(top.index_frame, text="Calculate NDBI", command=top.calculate_ndbi, **button_style).pack(pady=5)

    def calculate_ndvi(top):
        if not all(band in top.bands for band in ['Red', 'NIR']):
            messagebox.showerror("Error", "Red and NIR bands are required for NDVI.")
            return

        red = top.bands['Red'].astype(float)
        nir = top.bands['NIR'].astype(float)

        ndvi = (nir - red) / (nir + red + 1e-10)
        ndvi = np.clip(ndvi, -1, 1)  # Ensure NDVI values are in the range [-1, 1]

        top.display_raster_with_coordinates(ndvi, "NDVI")
        top.save_raster(ndvi, "NDVI")

    def calculate_ndwi(top):
        if not all(band in top.bands for band in ['Green', 'NIR']):
            messagebox.showerror("Error", "Green and NIR bands are required for NDWI.")
            return

        green = top.bands['Green'].astype(float)
        nir = top.bands['NIR'].astype(float)

        ndwi = (green - nir) / (green + nir + 1e-10)
        ndwi = np.clip(ndwi, -1, 1)  # Ensure NDWI values are in the range [-1, 1]

        top.display_raster_with_coordinates(ndwi, "NDWI")
        top.save_raster(ndwi, "NDWI")

    def calculate_ndbi(top):
        if not all(band in top.bands for band in ['SWIR', 'NIR']):
            messagebox.showerror("Error", "SWIR and NIR bands are required for NDBI.")
            return

        swir = top.bands['SWIR'].astype(float)
        nir = top.bands['NIR'].astype(float)

        ndbi = (swir - nir) / (swir + nir + 1e-10)
        ndbi = np.clip(ndbi, -1, 1)  # Ensure NDBI values are in the range [-1, 1]

        top.display_raster_with_coordinates(ndbi, "NDBI")
        top.save_raster(ndbi, "NDBI")

    def display_raster_with_coordinates(top, index_array, title):
        # Raster dimensions
        height, width = index_array.shape

        # Calculate the spatial extent
        x_min = top.origin[0]
        y_min = top.origin[1]
        x_max = x_min + width * top.transform.a  # x_max = x_min + width * pixel_size_x
        y_max = y_min + height * abs(top.transform.e)  # y_max = y_min + height * pixel_size_y

        # Plot the raster data with real-world extent
        plt.figure(figsize=(10, 8))
        plt.imshow(
            index_array,
            extent=[x_min, x_max, y_min, y_max],
            cmap="RdYlGn",
            interpolation="nearest",
            origin="upper",
        )
        plt.colorbar(label=title)
        plt.title(title)
        plt.xlabel("Easting (X) [Real-World Coordinates]")
        plt.ylabel("Northing (Y) [Real-World Coordinates]")
        plt.grid(color="white", linestyle="--", linewidth=0.5)

        # Annotate the origin coordinate
        plt.annotate(
            f"Origin: ({top.origin[0]}, {top.origin[1]})",
            xy=(x_min, y_min),
            xytext=(x_min + 0.05 * (x_max - x_min), y_min + 0.05 * (y_max - y_min)),
            arrowprops=dict(facecolor="black", arrowstyle="->"),
            fontsize=10,
            color="black",
        )
        plt.show()

    def save_raster(top, index_array, index_name):
        if not top.band_files:
            messagebox.showerror("Error", "No metadata available to save raster.")
            return

        try:
            output_path = filedialog.asksaveasfilename(
                title=f"Save {index_name} Raster",
                defaultextension=".tif",
                filetypes=[("TIFF files", "*.tif"), ("All files", "*.*")]
            )

            if not output_path:
                return

            with rasterio.open(
                output_path, 'w',
                driver='GTiff',
                height=index_array.shape[0],
                width=index_array.shape[1],
                count=1,
                dtype='float32',
                crs=top.crs,
                transform=top.transform
            ) as dst:
                dst.write(index_array.astype('float32'), 1)

            messagebox.showinfo("Success", f"{index_name} raster saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save {index_name} raster: {e}")
    def set_coordinate_system(top):
        crs_input = simpledialog.askstring("Set Coordinate System", "Enter EPSG code or WKT for the Coordinate System:")
        if not crs_input:
            messagebox.showwarning("Warning", "No CRS input provided.")
            return

        try:
            if crs_input.isdigit():
                top.crs = f"EPSG:{crs_input}"
            else:
                top.crs = crs_input
            messagebox.showinfo("Success", "Coordinate system set successfully.")
        except Exception as e:
            top.crs = None
            messagebox.showerror("Error", f"Failed to set coordinate system: {e}")

   

if __name__ == "__main__":
    root = tk.Tk()
    app = RasterIndexCalculator(root)
    root.mainloop()
