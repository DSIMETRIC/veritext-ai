"""Bounded local document extraction. Metadata is self-reported, not provenance."""
import hashlib
import io
import zipfile
from dataclasses import dataclass
from typing import Protocol
from defusedxml.ElementTree import fromstring
from pypdf import PdfReader

MAX_BYTES=5*1024*1024
MAX_TEXT=30000
MAX_PAGES=100

class DocumentError(ValueError): pass

@dataclass
class ExtractedDocument:
    text: str
    facts: dict

class Extractor(Protocol):
    def extract(self, data: bytes) -> ExtractedDocument: ...

def finish(data,text,facts):
    if len(text)>MAX_TEXT: raise DocumentError('Extracted text exceeds limit')
    facts.update(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
    return ExtractedDocument(text,facts)

class PDFExtractor:
    def extract(self,data):
        if not data.startswith(b'%PDF-'): raise DocumentError('Invalid PDF signature')
        reader=PdfReader(io.BytesIO(data),strict=True)
        if reader.is_encrypted: raise DocumentError('Encrypted PDF unsupported')
        if len(reader.pages)>MAX_PAGES: raise DocumentError('Page limit exceeded')
        parts=[]
        for page in reader.pages:
            parts.append(page.extract_text() or '')
            if sum(map(len,parts))>MAX_TEXT: raise DocumentError('Text limit exceeded')
        metadata=reader.metadata or {}
        fields={k:str(metadata[k])[:300] for k in ('/Creator','/Producer','/CreationDate','/ModDate') if k in metadata}
        return finish(data,'\n\n'.join(parts),{'format':'pdf','pages':len(parts),'metadata':fields,'empty_pages':sum(not p.strip() for p in parts)})

class DOCXExtractor:
    def extract(self,data):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries=archive.infolist()
            if len(entries)>500 or sum(e.file_size for e in entries)>20*1024*1024:
                raise DocumentError('Archive expansion limit exceeded')
            if len({e.filename for e in entries})!=len(entries):
                raise DocumentError('Duplicate archive entry')
            if any(e.flag_bits & 1 for e in entries): raise DocumentError('Encrypted archive unsupported')
            if any('vbaproject' in e.filename.lower() for e in entries): raise DocumentError('Macros unsupported')
            root=fromstring(archive.read('word/document.xml'))
            ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
            body=root.find(ns+'body')
            if body is None: raise DocumentError('Missing document body')
            paragraphs=[''.join(t.text or '' for t in p.iter(ns+'t')) for p in body.iter(ns+'p')]
            metadata={}
            if 'docProps/core.xml' in archive.namelist():
                core=fromstring(archive.read('docProps/core.xml'))
                for node in core:
                    key=node.tag.split('}')[-1]
                    if key in ('created','modified','revision'):
                        metadata[key]=(node.text or '')[:300]
            return finish(data,'\n\n'.join(paragraphs),{'format':'docx','paragraphs':len(paragraphs),'metadata':metadata})

class DocumentRegistry:
    def __init__(self,extractors=None):
        self.extractors=extractors if extractors is not None else {'pdf':PDFExtractor(),'docx':DOCXExtractor()}
    def extract(self,kind,data):
        if not data or len(data)>MAX_BYTES: raise DocumentError('Invalid file size')
        if kind not in self.extractors: raise DocumentError('Unsupported format')
        try: return self.extractors[kind].extract(data)
        except DocumentError: raise
        except Exception as exc: raise DocumentError('Invalid or unsupported document') from exc

class DocumentTool:
    name='document'
    description='Locally extracted file structure and self-reported metadata, not proof of authorship.'
    def available(self,request): return getattr(request,'document',None) is not None
    async def run(self,request): return request.document
