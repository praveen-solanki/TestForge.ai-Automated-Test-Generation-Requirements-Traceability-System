# GitHub Integration & Single-Project Model

This project allows for the end-to-end analysis of public GitHub repositories, mapping their code structure directly to technical specifications.

## Features
- **GitHub URL Analysis:** Paste a public repo link to clone and analyze.
- **Project Isolation:** Data is kept separate via project-scoped IDs (legacy) and the Single-Project wipe model.
- **Live Progress:** Real-time feedback on pipeline stages and completion.

## Single Active Project Model

Due to the constraints of the Neo4j AuraDB Free tier (which is limited to a single database instance), UKG now operates on a **Single Active Project** model. Only one project's data exists in the graph at any given time.

### Pipeline Flow:
1.  **Validation:** Checks the GitHub URL and verifies repo size/complexity.
2.  **Pre-Wipe:** Deletes ALL existing nodes and relationships from the database.
3.  **Verification:** Explicitly confirms the node count is zero. If the wipe fails (e.g., due to database latency), the pipeline stops to prevent data corruption.
4.  **Local Cleanup:** Deletes any previously cloned repositories from the `/repos` directory.
5.  **Ingestion:** Clones the new repository and processes the specification PDF.
6.  **Analysis:** Runs the full 12-stage pipeline (AST, Callgraph, Extraction, Bridge).

## Switching Projects
To switch projects, simply click **"New Project"** and provide the new repository details. The system will handle the transition, wipe the previous data, and update the dashboard automatically.

## Validation Limits
To ensure stability on shared infrastructure:
- **Python Files:** Maximum 500 `.py` files per repo.
- **Repository Size:** Maximum 100MB total size.
- **PDF Format:** Only `.pdf` files are supported for requirement extraction.

## Known Limitations
- Generating Test Stubs from the Reports screen calls an API endpoint but the generated text is returned in the API payload without a full modal viewer currently implemented in the frontend due to time constraints.
- Section filtering in Graph Explorer does a simplified 1-2 hop traversal rather than a deep cluster boundary mapping.
