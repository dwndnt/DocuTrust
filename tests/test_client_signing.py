import io
import subprocess
import tempfile
import unittest
from pathlib import Path

from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation import validate_pdf_signature


ROOT = Path(__file__).resolve().parents[1]


class ClientSigningIntegrityTests(unittest.TestCase):
    def test_multiple_signatures_validate_and_detect_tampering(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            signed_path = Path(temp_dir) / "signed.pdf"
            subprocess.run(
                [
                    "node",
                    str(ROOT / "tests" / "create_signed_fixture.mjs"),
                    str(signed_path),
                ],
                cwd=ROOT,
                check=True,
            )

            signed_bytes = signed_path.read_bytes()
            reader = PdfFileReader(io.BytesIO(signed_bytes), strict=False)
            self.assertEqual(len(reader.embedded_signatures), 2)
            statuses = [
                validate_pdf_signature(signature)
                for signature in reader.embedded_signatures
            ]
            self.assertTrue(all(status.intact for status in statuses))

            tampered_bytes = signed_bytes.replace(
                b"/Title (Untitled)",
                b"/Title (Tampered)",
                1,
            )
            self.assertNotEqual(tampered_bytes, signed_bytes)
            tampered_reader = PdfFileReader(io.BytesIO(tampered_bytes), strict=False)
            tampered_statuses = [
                validate_pdf_signature(signature)
                for signature in tampered_reader.embedded_signatures
            ]
            self.assertTrue(all(not status.intact for status in tampered_statuses))


if __name__ == "__main__":
    unittest.main()
