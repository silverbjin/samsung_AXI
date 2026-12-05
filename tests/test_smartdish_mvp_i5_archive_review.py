import hashlib
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smartdish_mvp_i5_archive_review as audit


def archive(root, index_override=None):
    contents = {name: b"verified\n" for name in audit.FILES}
    index = {name: hashlib.sha256(value).hexdigest() for name, value in contents.items()}
    if index_override:
        index.update(index_override)
    contents["unused-spool.cdr"] = b"irrelevant"
    contents["SHA256SUMS"] = "".join(f"{sha}  ./{name}\n" for name, sha in index.items()).encode()
    target = root / "a04-live.tar.gz"
    with tarfile.open(target, "w:gz") as tar:
        for name, data in contents.items():
            member = tarfile.TarInfo("a04_live/" + name)
            member.size = len(data)
            tar.addfile(member, io.BytesIO(data))
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_name(target.name + ".sha256").write_text(digest + "  " + target.name + "\n")
    return target, digest


class SelectedArchiveTests(unittest.TestCase):
    def test_extracts_only_verified_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target, digest = archive(root)
            out = root / "selected"
            result = audit.select_files(target, digest, out)
            self.assertEqual(result["selected_file_count"], len(audit.FILES))
            self.assertFalse((out / "unused-spool.cdr").exists())
            self.assertTrue(all((out / name).read_bytes() == b"verified\n" for name in audit.FILES))

    def test_rejects_both_bad_archive_and_bad_selected_file_index(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target, digest = archive(root, {sorted(audit.FILES)[0]: "0" * 64})
            with self.assertRaisesRegex(ValueError, "I5_ARCHIVE_SHA"):
                audit.select_files(target, "0" * 64, root / "bad-archive")
            with self.assertRaisesRegex(ValueError, "I5_INDEX_MISMATCH"):
                audit.select_files(target, digest, root / "bad-index")
