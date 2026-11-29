"""Local synthetic controls for the credential scan. No usable credentials."""
import io
from zipfile import ZIP_DEFLATED, ZipFile

from scripts.audit_secrets import Scan


def test_nested_office_member_with_utf16_candidate():
    token=b"A"+b"Iza"+b"X"*35
    enclosed=io.BytesIO()
    with ZipFile(enclosed,"w",compression=ZIP_DEFLATED) as z:
        z.writestr("xl/sharedStrings.xml",token.decode().encode("utf-16-le"))
    outer=io.BytesIO()
    with ZipFile(outer,"w",compression=ZIP_DEFLATED) as z:
        z.writestr("workbook.xlsx",enclosed.getvalue())
    scan=Scan()
    scan.visit("submission.zip",outer.getvalue())
    assert scan.nested==2 and scan.hits["Google API key"]>0


def test_literal_and_credential_file_detection_preserves_empty_example():
    sample=Scan()
    sample.visit(".env.example",b"# GEMINI_API_KEY=\n")
    assert not sample.hits
    sample.visit(".env",b"client_secret="+b"T"*25)
    assert sample.hits["credential file name"] and sample.hits["Credential assignment"]
