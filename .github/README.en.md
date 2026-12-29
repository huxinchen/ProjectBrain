# ProjectBrain

**Paste a client brief to rediscover relevant projects, documents and deliverables on your own PC.**

[Download for Windows x64 · 122 MB](https://github.com/huxinchen/ProjectBrain/releases/download/v1.0.0/ProjectBrain-1.0.0-Windows-x64.zip) · [中文](README.md) · [Build from source](../README.md) · [MIT license](../LICENSE)

![Sample project library with six cases, suggested technology tags and linked repositories](media/projects-en.png)

## Try the six sample cases

1. Extract the entire Windows ZIP, keep the adjacent `_internal` directory and run `ProjectBrain.exe`. The executable is unsigned. The portable package includes the local multilingual E5 model. No account or API key is needed.
2. Select **EN**, press **Ctrl K** and type “review badminton training.” Open the project to see the evidence behind a version number and inspect the indexed files.
3. In **Brief matcher**, try “Check supplier photos for incorrect colors and model numbers, then export an Excel report.” Review the suggested projects, missing requirements and related documents. Edit the draft before sharing it.
4. Choose **Add folder** to index a local folder. Select **Rescan** after changes. Close the small launcher window to stop the local service.

## Scope and privacy

- Project cards use local Git metadata, manifests and entry points. GitHub links open on request. Version hints come from local records and do not indicate live publication status.
- Search uses filenames, paths, text excerpts and multilingual embeddings. Images and videos are searched by name and path only. Exact duplicate checks use file size and SHA-256. The app never reorganizes or deletes your originals.
- Index records including paths, text excerpts and embeddings are stored **unencrypted** under `%LOCALAPPDATA%\ProjectBrain`. Skip sensitive folders. Clear the personal index in **Index settings**.
- Up to 50,000 files and 1,500 recognized projects per library. Semantic search covers up to 500 projects and the opening text of 2,400 prioritized files. [How indexing and matching work](../README.md).

[Release files and checksums](https://github.com/huxinchen/ProjectBrain/releases/tag/v1.0.0) · [Report an issue](https://github.com/huxinchen/ProjectBrain/issues/new)

If this saves you a search through old folders, a GitHub star is appreciated. Please remove any sensitive paths or client information from issue reports.
