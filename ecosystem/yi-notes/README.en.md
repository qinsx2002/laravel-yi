# Yi Notes · 易笺

[中文（默认）](README.md) · [Laravel Yi](../../README.en.md)

**[Open the live demo →](https://qinsx2002.github.io/laravel-yi/demo/yi-notes/)**

Try editing, persistence, search, archives and file import/export without installing anything. The GitHub Pages demo stores notes in this browser's IndexedDB, without uploading or sharing them. Clearing site data deletes demo notes; the confirmed reset action restores the three guides. The demo does not run the native E language backend or measure its performance.

A personal Markdown workspace built on **Laravel Yi**, demonstrating a complete Web application in the legacy E language. A native Windows x86 process serves the interface, HTTP API and SQLite storage. No Node, Python, PHP or cloud service is required at runtime.

Features include a responsive three-column workspace, sanitized Markdown preview, full-text client-side search, notebook groups, pinning, archives, recoverable trash, explicit saves, revision conflict detection, Markdown file import/export and JSON backups. Empty databases contain no fabricated activity; introductory documents are added only by an explicit user action.

## Run on Windows

With the native executable at `build/yi-notes.exe` and its runtime library beside it:

```powershell
cd ecosystem/yi-notes
.\serve.ps1
```

Open <http://127.0.0.1:18765/>. The script migrates the database and starts the server. Storage defaults to `storage/notes.sqlite`; use `-Port` and `-Database` to change it. Stop with Ctrl+C.

## Build

Run `python tools/prepare.py` from this application directory in a complete Laravel Yi checkout. It composes framework source with this application's native code under `build/src`, then writes `build/yi-notes.eproject`. Restore it with TextECode 0.2.4 and compile a Windows x86 console program using the E language IDE. Place the result at `build/yi-notes.exe` with the required runtime library.

An optional `tools/build.ps1` supports compatible `eplc` command-line compilers. Actual verification used TextECode and IDE compilation; `eplc`, static builds and official compiler distribution compatibility remain unverified. Compilers, licensing files and runtime libraries are excluded from the source distribution.

## Verify

```bash
python tools/check.py
```

On Windows, run `tests/native_regression.py --executable build/yi-notes.exe --output C:\Temp\yi-notes-check\native.json` with a 60-second outer timeout and a fresh output directory. It launches the real executable, checks HTTP behavior and SQLite fields, and restarts the process to verify persistence.

With an empty test database and a running native server, Node 22+ and Chrome can run `tests/browser.mjs <origin> <absolute-external-artifact-directory>`. The browser regression uses the real API and covers editing, sanitization, conflicts, file transfers, lifecycle operations and five viewport sizes.

## Scope and data

This is a single-user local application, bound to `127.0.0.1` by default. It retains the framework's synchronous single-thread HTTP architecture and short connections. Authentication, multi-user permissions, collaboration, TLS and attachments are outside the MVP.

In the native application, all content lives in SQLite. Local storage holds only theme and selected-document preferences. Markdown imports create documents; exports include the current draft. JSON exports include saved active, archived and trashed documents; this version has no JSON restore UI. Copying the SQLite file while the application is stopped provides a full backup and restore path.

The research objective is to document actual Web capabilities and limitations of the E language in the AI era. Failures and slow results are reported as observed.

## License

[MIT](../../LICENSE). Marked, DOMPurify and Host Grotesk retain their bundled licenses; see [third-party notices](THIRD-PARTY-NOTICES.md). This independent ecosystem project is not affiliated with or endorsed by Laravel.
