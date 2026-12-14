# Batch Image Compression and Sanitation (BICS)

BICS is an offline browser tool for batch image compression and metadata removal.
It converts JPEG, PNG, BMP, and supported TIFF images to JPEG, with adjustable
quality or a target file size. Results can be saved to a folder or downloaded as
ZIP files while preserving subfolder structure. All processing happens locally;
images are never uploaded.

Open `BICS.html` in a modern desktop browser to get started.

## HDR JPEG input

BICS converts supported iPhone HDR and Ultra HDR JPEGs to standard sRGB
JPEGs. It reads the SDR base image, applies orientation and color conversion,
and discards the gain map. The result retains the standard exposure and loses
the extra highlight brightness visible on an HDR display. This happens even
with sanitation turned off. The status column identifies HDR to SDR conversions.

Supported files contain a base JPEG followed by a single recognized gain map
with an MPF index or supported Google Container XMP. BICS skips unrelated
multi-picture files, reverse gain maps with an HDR base, and invalid image
boundaries. Existing dimension and color profile limits still apply.

## Saving images

**Save images to** defaults to **Save as (one image)** on startup and after
**Clear**. Adding a second image switches to **Selected folder**, or **ZIP
download** if the browser lacks folder access. You can change the destination
before clicking **Process images**.

- **ZIP download** preserves subfolders and uses your browser's
  download settings. Click **Download ZIP & continue** for each part. Large
  batches split at about 64 MB. Extract the ZIP to use the JPEGs.
- **Selected folder** writes directly into a folder you choose. BICS preserves
  subfolders and adds numbers to avoid overwriting files. This option is
  disabled when the browser does not support direct folder access.
- **Save as (one image)** is disabled only for multiple images. After
  processing, click **Save As…** and choose a new filename. BICS suggests
  a name like `photo-BICS.jpg` and refuses to replace a nonempty file.
  You can also click **Download JPEG**. In browsers without a save picker,
  use **Download JPEG** directly.

### Windows 11 folder restrictions

Chrome or Edge may say “Can't open this folder” when you select Downloads,
Documents, or another protected location. The browser controls this warning.
Choose **Choose a different folder** and create or select a dedicated
subfolder such as `Downloads\BICS`. Alternatively, cancel the picker and
click **Use ZIP download** to process the same queue with the same settings.
Use **Choose another folder** to retry direct saving.

If you cancel Save As, the processed JPEG stays available until you save,
download, cancel the batch, or close the page. If a write fails after you
choose a new filename, the browser may leave an empty file.
