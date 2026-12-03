import io
import unittest
import zipfile
from pypdf import PdfWriter
from veritext.documents import DocumentRegistry, DocumentError, MAX_BYTES, DocumentTool
from veritext.domain import DocumentRequest

def docx(xml):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z: z.writestr('word/document.xml',xml)
    return buf.getvalue()

XML='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Texto de ejemplo</w:t></w:r></w:p></w:body></w:document>'

class DocumentTests(unittest.IsolatedAsyncioTestCase):
    def test_docx(self):
        r=DocumentRegistry().extract('docx',docx(XML))
        self.assertEqual(r.text,'Texto de ejemplo')
        self.assertEqual(r.facts['paragraphs'],1)
        self.assertEqual(len(r.facts['sha256']),64)
    def test_pdf(self):
        writer=PdfWriter()
        writer.add_blank_page(width=100,height=100)
        buf=io.BytesIO()
        writer.write(buf)
        r=DocumentRegistry().extract('pdf',buf.getvalue())
        self.assertEqual(r.facts['pages'],1)
        self.assertEqual(r.facts['empty_pages'],1)
    def test_bad_file(self):
        with self.assertRaises(DocumentError): DocumentRegistry().extract('pdf',b'bad')
    def test_size(self):
        with self.assertRaises(DocumentError): DocumentRegistry().extract('docx',b'x'*(MAX_BYTES+1))
    def test_unsupported(self):
        with self.assertRaises(DocumentError): DocumentRegistry().extract('exe',b'x')
    def test_entities_rejected(self):
        xml='<!DOCTYPE x [<!ENTITY x "boom">]>'+XML.replace('Texto de ejemplo','&x;')
        with self.assertRaises(DocumentError): DocumentRegistry().extract('docx',docx(xml))
    async def test_tool(self):
        req=DocumentRequest(text='texto '*20,document={'format':'pdf'})
        self.assertTrue(DocumentTool().available(req))
        self.assertEqual(await DocumentTool().run(req),{'format':'pdf'})

    def test_api_short_document(self):
        from app import app
        from fastapi.testclient import TestClient
        with TestClient(app) as client:
            response=client.post('/analyze/document?format=docx',content=docx(XML))
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()['report']['assessment'],'insuficiente')
            self.assertEqual(response.json()['document']['format'],'docx')

    def test_api_invalid_document(self):
        from app import app
        from fastapi.testclient import TestClient
        with TestClient(app) as client:
            self.assertEqual(client.post('/analyze/document?format=pdf',content=b'bad').status_code,422)

    def test_plain_text_registry_unchanged(self):
        from veritext.bootstrap import build_engine
        from veritext.domain import Request
        engine=build_engine(None,object())
        self.assertNotIn('document',engine.registry.catalog(Request(text='texto '*20)))
        self.assertIn('document',engine.registry.catalog(DocumentRequest(text='texto '*20,document={'format':'pdf'})))
