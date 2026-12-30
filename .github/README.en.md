<div align="center">
  <img src="../static/logo.svg" width="64" alt="ProjectBrain" />
  <h1>ProjectBrain</h1>
  <p><strong>Describe a project, document or picture to find it on your PC. Open the original to check the details.</strong></p>
  <p>v2.1.1 · Windows x64 · English / 中文 · Runs offline · MIT</p>
  <p><a href="https://github.com/huxinchen/ProjectBrain/releases/download/v2.1.1/ProjectBrain-2.1.1-Windows-x64.zip"><strong>Download for Windows x64 (1.42 GB)</strong></a> · <a href="README.md">中文</a> · <a href="../README.md">Run from source</a></p>
</div>

**“Which project did we use to check supplier photos?”** Ask the AI assistant in the sample library, then open the cited files to check the answer. Paste a new client request into **Brief matcher** to find work you can reuse.

![Six sample projects with descriptions, versions and technology tags](media/projects-en.png)

## Quick start

1. [Download the Windows ZIP](https://github.com/huxinchen/ProjectBrain/releases/tag/v2.1.1) and extract the entire archive. Keep `_internal` and `local-ai` next to `ProjectBrain.exe`. Run the unsigned executable to open the local dashboard in your browser. No Python installation, account or API key is required.
2. Select **EN**. In the sample library, press **Ctrl K** and try “review badminton training.” In **Image search**, try “blue sneaker” or select a reference picture to find similar images.
3. Choose **Add folder** and start with a small folder. After indexing, open it in **Folders**. The search bar now searches that folder and its subfolders. Choose **All files** to search the library again.
4. Open a project in **Projects** and select **Ask about project** to focus the conversation. Rescan after changing files or enable automatic refresh in settings.

**Why is a folder missing from Projects?** **Folders** lists every root you add. **Projects** recognizes projects using local Git metadata, manifests and entry points. You can search a regular document folder directly in **Folders**. The folder filter applies to file search. The AI assistant offers **Whole library** or an individual recognized project.

## What you can do

| Task | How it works |
| --- | --- |
| Find a quote, contract or deliverable | Search by name, date, phrase or description across code, PDFs, Word, Excel and PowerPoint files |
| Find product photos | Enter a description, a model number or text visible in a picture, or use a reference image |
| Review past work | Ask questions, open cited excerpts, inspect code outlines and local Git changes, and compare text from two versions |
| Prepare a proposal or delivery | Match a brief to past projects, check for missing materials and edit a portfolio draft |
| Organize loose files | Preview the plan before confirming moves. Undo works by batch and skips changed or conflicting files |
| Find duplicates | Check matching sizes and verify contents with SHA-256. Duplicate checks leave files in place |

## Setup and privacy

- The portable ZIP includes E5, CLIP, OCR and Qwen models. CPU-only mode is supported. We recommend 16 GB of RAM and 5 GB of free disk space. Initial indexing can take time, especially for large photo collections.
- Scans are read-only. Search and inference run locally. External links open the corresponding websites. Paths, excerpts, OCR results and embeddings are stored **unencrypted** in `%LOCALAPPDATA%\ProjectBrain-v2`. Skip sensitive folders.
- Confirmed filing moves originals to `ProjectBrain-Sorted` inside the selected folder. This can break references in other apps. Removing a folder or clearing the index drops its undo history.
- Each library supports up to 50,000 files and 1,500 projects. Image analysis prioritizes up to 600 recent pictures. Check generated answers, matches and delivery suggestions against the originals. [Limits and third-party components](../README.md)
- Upgrading from 1.0 requires adding your folders again. From 2.0, keep the index and rescan once. Version 2.1.1 rebuilds missing search embeddings from saved excerpts at startup.

[Release files and SHA-256 checksums](https://github.com/huxinchen/ProjectBrain/releases/tag/v2.1.1) · [MIT license](../LICENSE) · [Report an issue](https://github.com/huxinchen/ProjectBrain/issues/new)

If ProjectBrain helped you find an old project, a GitHub **Star** is appreciated. Please remove client information and personal paths from issue reports.
