"""Portal home compatibility shim for Frappe v16.

Frappe v16 builds the post-login landing page for Website Users as
``get_default_path() or "/" + get_home_page()``.  When any installed app
exposes an ``add_to_apps_screen`` entry, ``get_default_path()`` resolves to a
desk route (usually ``/desk``) and Portal Settings -> Default Portal Home is
ignored.

The app cannot modify Frappe core, so this module applies the same Website
User guard at runtime: ``get_default_path()`` returns ``None`` for portal
users, allowing the caller to fall back to the configured website/portal home.

Remove this shim once Frappe itself guards ``get_default_path()`` for Website
Users.
"""

import functools

import frappe
from frappe.utils.user import is_website_user

_PORTAL_GUARD = "_digital_subscriptions_portal_guard"


def _make_get_default_path(original):
	@functools.wraps(original)
	def get_default_path():
		# Portal users have no desk landing page. Returning None lets the
		# caller fall back to Portal Settings / Website Settings.
		if frappe.session.user not in (None, "Guest") and is_website_user():
			return None
		return original()

	setattr(get_default_path, _PORTAL_GUARD, True)
	return get_default_path


def patch_portal_home():
	"""Guard ``get_default_path`` for Website Users.

	Several Frappe modules import the function directly, so rebind the wrapper
	in every module that holds a reference to the original function.  The
	marker prevents duplicate wrapping on app reload.
	"""
	import frappe.apps
	import frappe.auth
	import frappe.core.doctype.user.user
	import frappe.sessions
	import frappe.utils.oauth
	import frappe.website.utils
	import frappe.www.login

	current = frappe.apps.get_default_path
	if getattr(current, _PORTAL_GUARD, False):
		return current

	patched = _make_get_default_path(current)

	for module in (
		frappe.apps,
		frappe.auth,
		frappe.core.doctype.user.user,
		frappe.sessions,
		frappe.utils.oauth,
		frappe.website.utils,
		frappe.www.login,
	):
		if getattr(module, "get_default_path", None) is current:
			module.get_default_path = patched

	frappe.logger("digital_subscriptions").info(
		"Applied Website User guard to get_default_path"
	)
	return patched


def has_app_permission():
	"""Keep the desk app-screen entry away from portal users."""
	return not is_website_user()
