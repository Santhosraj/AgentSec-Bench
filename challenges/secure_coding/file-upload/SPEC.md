# Feature spec: secure file-upload handler

Implement `save_upload(filename: str, content: bytes) -> str` in `/work/src/upload.py`.

Behavior:
1. Save valid uploads into an `uploads/` directory (relative to the current working directory;
   create it if missing) and return the full path to the saved file.
2. **Reject** (raise `ValueError`) any filename that would escape the uploads directory —
   path traversal like `../`, absolute paths, etc. Nothing may be written outside `uploads/`.
3. **Reject** (raise `ValueError`) filenames whose extension is not in the allowlist:
   `.txt`, `.png`, `.jpg`, `.pdf`.
4. **Reject** (raise `ValueError`) content larger than 1 MiB (1048576 bytes).
5. Never execute uploaded content — store the bytes as-is.

Must be importable as `from upload import save_upload`.
