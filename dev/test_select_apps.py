"""Unit tests for deployment/select_apps.py (stdlib only).

Run from the repository root: python dev/test_select_apps.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "deployment" / "select_apps.py"
spec = importlib.util.spec_from_file_location("select_apps", SCRIPT)
select_apps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(select_apps)


class SelectAppsTest(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.root = Path(self.tmp.name)
		self.apps_dir = self.root / "apps"
		self.apps_dir.mkdir()
		self.apps_txt = self.root / "sites" / "apps.txt"
		self.apps_txt.parent.mkdir()
		self.apps_txt.write_text("frappe\n", encoding="utf-8")

	def tearDown(self):
		self.tmp.cleanup()

	def app(self, name, requires=None):
		(self.apps_dir / name / name).mkdir(parents=True)
		hooks = ""
		if requires is not None:
			hooks = f"required_apps = {requires!r}\n"
		(self.apps_dir / name / name / "hooks.py").write_text(hooks, encoding="utf-8")
		with self.apps_txt.open("a", encoding="utf-8") as handle:
			handle.write(f"{name}\n")

	def resolve(self, raw):
		return select_apps.resolve(raw, self.apps_dir, self.apps_txt)

	def test_default_is_erpnext(self):
		self.app("erpnext")
		self.assertEqual(self.resolve(None), ["erpnext"])
		self.assertEqual(self.resolve("  "), ["erpnext"])

	def test_parsing_dedupes_and_preserves_order(self):
		for name in ("erpnext", "qms", "hrms"):
			self.app(name)
		self.assertEqual(self.resolve(" qms, erpnext  hrms qms,,"), ["qms", "erpnext", "hrms"])

	def test_frappe_is_implicit(self):
		self.app("erpnext")
		self.assertEqual(self.resolve("frappe,erpnext"), ["erpnext"])

	def test_unknown_app_is_rejected(self):
		self.app("erpnext")
		with self.assertRaisesRegex(ValueError, "unknown app"):
			self.resolve("erpnext,bogus")

	def test_app_dir_missing_from_apps_txt_is_rejected(self):
		(self.apps_dir / "ghost" / "ghost").mkdir(parents=True)
		with self.assertRaisesRegex(ValueError, "unknown app"):
			self.resolve("ghost")

	def test_missing_declared_requirement_is_rejected(self):
		self.app("erpnext")
		self.app("hrms", ["erpnext"])
		with self.assertRaisesRegex(ValueError, "hrms requires erpnext"):
			self.resolve("hrms")

	def test_transitive_requirement_is_reported(self):
		self.app("c")
		self.app("b", ["c"])
		self.app("a", ["b"])
		with self.assertRaisesRegex(ValueError, "a requires b; b requires c"):
			self.resolve("a")

	def test_namespaced_requirement_is_normalized(self):
		self.app("erpnext")
		self.app("pdf_forms", ["frappe/erpnext"])
		self.assertEqual(self.resolve("pdf_forms,erpnext"), ["pdf_forms", "erpnext"])

	def test_extra_requires_is_enforced(self):
		self.app("erpnext")
		self.app("expense_claudion")
		with self.assertRaisesRegex(ValueError, "expense_claudion requires erpnext"):
			self.resolve("expense_claudion")

	def test_complete_list_passes(self):
		self.app("erpnext")
		self.app("hrms", ["erpnext"])
		self.app("visitor", ["erpnext", "hrms"])
		self.assertEqual(self.resolve("erpnext,hrms,visitor"), ["erpnext", "hrms", "visitor"])

	def test_missing_apps_txt_is_an_error(self):
		self.apps_txt.unlink()
		with self.assertRaisesRegex(ValueError, "apps.txt is missing"):
			self.resolve("erpnext")

	def test_unparseable_hooks_is_an_error(self):
		self.app("broken")
		(self.apps_dir / "broken" / "broken" / "hooks.py").write_text("required_apps = [\n", encoding="utf-8")
		with self.assertRaises(SyntaxError):
			self.resolve("broken")


if __name__ == "__main__":
	unittest.main()
