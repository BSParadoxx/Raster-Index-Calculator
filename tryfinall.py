import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import numpy as np
import rasterio
from rasterio.transform import from_origin
import matplotlib.pyplot as plt

class RasterIndexCalculator:
    def __init__(self, root):
        self.root = root
        self.root.title("Raster Index Calculator")
        self.bands = {}  # To store individual bands
        self.band_files = {}  # To store file paths for metadata
        self.transform = None  # Transform information for output raster
        self.crs = None  # Coordinate Reference System
        self.origin = (300000.116, 2990220.049)  # Bottom-left corner of the raster

        # UI Components
        self.create_ui()

    def create_ui(self):
        tk.Button(self.root, text="Upload Red Band", command=lambda: self.upload_band('Red')).pack(pady=5)
        tk.Button(self.root, text="Upload Green Band", command=lambda: self.upload_band('Green')).pack(pady=5)
        tk.Button(self.root, text="Upload NIR Band", command=lambda: self.upload_band('NIR')).pack(pady=5)
        tk.Button(self.root, text="Upload SWIR Band", command=lambda: self.upload_band('SWIR')).pack(pady=5)
        tk.Button(self.root, text="Set Coordinate System", command=self.set_coordinate_system).pack(pady=5)

        self.index_frame = tk.Frame(self.root)
        self.index_frame.pack(pady=20)

    def upload_band(self, band_name):
        band_path = filedialog.askopenfilename(
            title=f"Select {band_name} Band Raster File", filetypes=[("TIFF files", "*.tif"), ("All files", "*.*")]
        )

        if not band_path:
            messagebox.showwarning("No File Selected", f"Please select a file for {band_name} band.")
            return

        try:
            with rasterio.open(band_path) as src:
                self.bands[band_name] = src.read(1)
                self.band_files[band_name] = band_path
                if not self.transform:
                    self.transform = src.transform
                if not self.crs:
                    self.crs = src.crs

            messagebox.showinfo("Success", f"{band_name} Band uploaded successfully.")
            self.check_all_bands_uploaded()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load {band_name} band: {e}")

    def check_all_bands_uploaded(self):
        if all(band in self.bands for band in ['Red', 'Green', 'NIR', 'SWIR']):
            self.create_index_buttons()

    def create_index_buttons(self):
        for widget in self.index_frame.winfo_children():
            widget.destroy()

        tk.Button(self.index_frame, text="Calculate NDVI", command=self.calculate_ndvi).pack(pady=5)
        tk.Button(self.index_frame, text="Calculate NDWI", command=self.calculate_ndwi).pack(pady=5)
        tk.Button(self.index_frame, text="Calculate NDBI", command=self.calculate_ndbi).pack(pady=5)

    def calculate_ndvi(self):
        if not all(band in self.bands for band in ['Red', 'NIR']):
            messagebox.showerror("Error", "Red and NIR bands are required for NDVI.")
            return

        red = self.bands['Red'].astype(float)
        nir = self.bands['NIR'].astype(float)

        ndvi = (nir - red) / (nir + red + 1e-10)
        ndvi = np.clip(ndvi, -1, 1)  # Ensure NDVI values are in the range [-1, 1]

        self.display_raster_with_coordinates(ndvi, "NDVI")
        self.save_raster(ndvi, "NDVI")

    def calculate_ndwi(self):
        if not all(band in self.bands for band in ['Green', 'NIR']):
            messagebox.showerror("Error", "Green and NIR bands are required for NDWI.")
            return

        green = self.bands['Green'].astype(float)
        nir = self.bands['NIR'].astype(float)

        ndwi = (green - nir) / (green + nir + 1e-10)
        ndwi = np.clip(ndwi, -1, 1)  # Ensure NDWI values are in the range [-1, 1]

        self.display_raster_with_coordinates(ndwi, "NDWI")
        self.save_raster(ndwi, "NDWI")

    def calculate_ndbi(self):
        if not all(band in self.bands for band in ['SWIR', 'NIR']):
            messagebox.showerror("Error", "SWIR and NIR bands are required for NDBI.")
            return

        swir = self.bands['SWIR'].astype(float)
        nir = self.bands['NIR'].astype(float)

        ndbi = (swir - nir) / (swir + nir + 1e-10)
        ndbi = np.clip(ndbi, -1, 1)  # Ensure NDBI values are in the range [-1, 1]

        self.display_raster_with_coordinates(ndbi, "NDBI")
        self.save_raster(ndbi, "NDBI")

    def display_raster_with_coordinates(self, index_array, title):
        # Raster dimensions
        height, width = index_array.shape

        # Calculate the spatial extent
        x_min = self.origin[0]
        y_min = self.origin[1]
        x_max = x_min + width * self.transform.a  # x_max = x_min + width * pixel_size_x
        y_max = y_min + height * abs(self.transform.e)  # y_max = y_min + height * pixel_size_y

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
            f"Origin: ({self.origin[0]}, {self.origin[1]})",
            xy=(x_min, y_min),
            xytext=(x_min + 0.05 * (x_max - x_min), y_min + 0.05 * (y_max - y_min)),
            arrowprops=dict(facecolor="black", arrowstyle="->"),
            fontsize=10,
            color="black",
        )
        plt.show()

    def save_raster(self, index_array, index_name):
        if not self.band_files:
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
                crs=self.crs,
                transform=self.transform
            ) as dst:
                dst.write(index_array.astype('float32'), 1)

            messagebox.showinfo("Success", f"{index_name} raster saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save {index_name} raster: {e}")
    def set_coordinate_system(self):
        crs_input = simpledialog.askstring("Set Coordinate System", "Enter EPSG code or WKT for the Coordinate System:")
        if not crs_input:
            messagebox.showwarning("Warning", "No CRS input provided.")
            return

        try:
            if crs_input.isdigit():
                self.crs = f"EPSG:{crs_input}"
            else:
                self.crs = crs_input
            messagebox.showinfo("Success", "Coordinate system set successfully.")
        except Exception as e:
            self.crs = None
            messagebox.showerror("Error", f"Failed to set coordinate system: {e}")
# Run the application
if __name__ == "__main__":
    root = tk.Tk()
    app = RasterIndexCalculator(root)
    root.mainloop()
       