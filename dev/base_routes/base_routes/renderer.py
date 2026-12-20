"""Namespace each app's website pages under /apps/<app>/.

Frappe resolves ``www`` pages by searching installed apps in reverse order, so
when two apps ship the same route one of them silently disappears. This
renderer gives every installed app its own namespace and renders the requested
page from that app only.

It only covers file-based pages (``www`` and ``templates/pages``). Dynamic
routes and Web Forms are Frappe data pages, not app website pages; list any of
those that need preserving in ``routes.json`` and handle them separately.
"""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from functools import lru_cache

import frappe
from frappe.website.page_renderers.base_renderer import BaseRenderer
from frappe.website.page_renderers.template_page import TemplatePage, get_start_folders
from frappe.website.utils import is_binary_file

DEFAULT_PREFIX = "apps"


@lru_cache(maxsize=1)
def get_manifest() -> dict:
	path = os.path.join(os.path.dirname(__file__), "routes.json")
	with open(path, encoding="utf-8") as f:
		return json.load(f)


def get_prefix() -> str:
	return (get_manifest().get("prefix") or DEFAULT_PREFIX).strip("/")


def app_slug(app: str) -> str:
	"""URL segment for an app: ``digital_jamath`` -> ``digital-jamath``."""
	return app.replace("_", "-").lower()


def namespace_for(app: str) -> str:
	overrides = get_manifest().get("namespaces") or {}
	return (overrides.get(app) or app_slug(app)).strip("/")


def app_for_namespace(segment: str) -> str | None:
	for app in frappe.get_installed_apps():
		if namespace_for(app) == segment:
			return app
	return None


@contextmanager
def request_path(path: str):
	"""Present *path* as the request path while an app's renderer decides.

	Some renderers read ``frappe.request.path`` instead of the path they were
	constructed with (commera's storefront guard), so the namespace prefix must
	be stripped for their access checks to see the page they guard.
	"""
	request = getattr(frappe.local, "request", None)
	if request is None:
		yield
		return
	original = request.path
	request.path = "/" + (path or "").strip("/")
	try:
		yield
	finally:
		request.path = original


def parse_namespace(path: str) -> tuple[str, str] | None:
	"""Split ``/apps/<app>/<rest>`` into ``(app, rest)``, or return None."""
	parts = [part for part in (path or "").strip("/").split("/") if part]
	if len(parts) < 2 or parts[0] != get_prefix():
		return None
	if any(part in (".", "..") or "\\" in part or "\x00" in part for part in parts):
		return None
	app = app_for_namespace(parts[1])
	if not app:
		return None
	return app, "/".join(parts[2:])


class ForcedAppTemplatePage(TemplatePage):
	"""A TemplatePage that searches one app only, ignoring installed-app order."""

	def __init__(self, path: str, app: str, http_status_code=None):
		self.forced_app = app
		super().__init__(path, http_status_code)

	def set_template_path(self):
		app_path = frappe.get_app_path(self.forced_app)
		for dirname in get_start_folders():
			search_path = os.path.join(app_path, dirname, self.path)
			for file_path in self.get_index_path_options(search_path):
				if os.path.isfile(file_path) and not is_binary_file(file_path):
					self.app = self.forced_app
					self.app_path = app_path
					self.file_dir = dirname
					self.basename = os.path.splitext(file_path)[0]
					self.template_path = os.path.relpath(file_path, self.app_path)
					self.basepath = os.path.dirname(file_path)
					self.filename = os.path.basename(file_path)
					self.name = os.path.splitext(self.filename)[0]
					return

	def get_raw_template(self):
		# Read the file found under the forced app by path. TemplatePage asks the
		# shared Jinja loader by template name, which can resolve to another app.
		with open(os.path.join(self.app_path, self.template_path), encoding="utf-8") as f:
			return f.read()

	def render_template(self):
		# Render the source loaded from the forced app. TemplatePage otherwise
		# renders ``context.template``, a relative name the shared Jinja loader
		# can resolve to a different app's file.
		if self.template_path.endswith("min.js"):
			return self.source
		safe_render = self.context.safe_render if self.context.safe_render is not None else True
		return frappe.render_template(self.source, self.context, safe_render=safe_render)


class AppNamespaceRenderer(BaseRenderer):
	"""Serve ``/apps/<app>/<path>`` from that app's own www and templates/pages.

	The app's own custom page renderers are consulted first, so access checks
	(members-only, closed website, private storefront) behave as they do at root.
	"""

	def can_render(self) -> bool:
		parsed = parse_namespace(self.path)
		if not parsed:
			return False
		app, rest = parsed
		with request_path(rest):
			self.delegate = self.get_app_renderer(app, rest or "/")
		if self.delegate:
			return True
		page = ForcedAppTemplatePage(rest or "/", app, self.http_status_code)
		if not page.can_render():
			return False
		self.page = page
		return True

	@staticmethod
	def get_app_renderer(app: str, path: str):
		for dotted_path in frappe.get_hooks("page_renderer", app_name=app) or []:
			renderer = frappe.get_attr(dotted_path)(path)
			if renderer.can_render():
				return renderer
		return None

	def render(self):
		if self.delegate:
			return self.delegate.render()
		return self.page.render()
