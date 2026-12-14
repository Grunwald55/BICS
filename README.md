# Batch Image Compression and Sanitation (BICS)

BICS is an offline browser tool for batch image compression and metadata removal.
It converts JPEG, PNG, BMP, and supported TIFF images to JPEG, with adjustable
quality or a target file size. Results can be saved to a folder or downloaded as
ZIP files while preserving subfolder structure. All processing happens locally;
images are never uploaded.

Open `BICS.html` in a modern desktop browser to get started.

## Saving images

Choose an option under **Save images to**, then click **Process images**.

- **ZIP download** (default) preserves subfolders and uses your browser's
  download settings. Click **Download ZIP & continue** for each part. Large
  batches split at about 64 MB. Extract the ZIP to use the JPEGs.
- **Selected folder** writes directly into a folder you choose. BICS preserves
  subfolders and adds numbers to avoid overwriting files. This option is
  disabled when the browser does not support direct folder access.
- **Save As (one JPEG)** is available with one image in the queue. After
  processing, click **Save As…** and choose a new filename. BICS suggests
  a name like `photo-BICS.jpg` and refuses to replace a nonempty file.
  You can also click **Download JPEG**. In browsers without a save picker,
  choose **JPEG download (one image)**.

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
