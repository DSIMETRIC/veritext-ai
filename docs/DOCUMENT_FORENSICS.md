# Document Forensics (v0.5 development)

Local PDF and DOCX extraction with bounded input size (5 MiB), text length (30,000 characters), PDF page count (100), and DOCX archive limits. PDF text uses pypdf; DOCX body paragraphs use safe XML parsing. Extracted facts include SHA-256, byte count, format, structure and selected self-reported metadata. Author names are deliberately omitted. No OCR, digital signature verification, revision history recovery, embedded image analysis or source verification.

```mermaid
flowchart TD
    File[PDF or DOCX] --> Gate[Size and format checks]
    Gate --> Registry[Extractor registry]
    Registry --> PDF[PDF extractor]
    Registry --> Word[DOCX extractor]
    PDF --> Facts[Text and file facts]
    Word --> Facts
    Facts --> Engine[Investigation engine]
    Engine --> Agent[Document specialist]
    Agent --> Review[Synthesis and critic]
    Review --> Result[Report plus extracted facts]
```

Upload raw bytes to POST /analyze/document?format=pdf or format=docx. The optional context query parameter is deliberately not supported to avoid putting sensitive context into access logs. The endpoint returns extracted file facts separately from model output. Short or image-only documents abstain without inference. The file is not deliberately persisted. Metadata can be modified and never establishes authorship; a digest identifies bytes, not a person. PDF parsing is not sandboxed and size limits alone cannot prevent resource exhaustion; deploy only locally with trusted files until isolated parser workers, resource limits and security testing are available.

```bash
curl -X POST 'http://localhost:8000/analyze/document?format=pdf' \
  -H 'Content-Type: application/octet-stream' --data-binary @document.pdf
```

Future extractors implement Extractor.extract and register with DocumentRegistry. No external conversion services or AI API required.
