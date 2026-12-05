from unittest import TestCase
from unittest.mock import Mock, patch

import frappe

from digital_subscriptions.portal import _make_get_default_path, has_app_permission, patch_portal_home


class TestPortalHome(TestCase):
    def setUp(self):
        self.original = Mock(return_value="/desk")
        self.patched = _make_get_default_path(self.original)

    def test_website_user_gets_none(self):
        with patch.object(
            frappe.local, "session", frappe._dict(user="customer@example.com"), create=True
        ), patch("digital_subscriptions.portal.is_website_user", return_value=True):
            self.assertIsNone(self.patched())

        self.original.assert_not_called()

    def test_guest_uses_original(self):
        with patch.object(frappe.local, "session", frappe._dict(user="Guest"), create=True):
            self.assertEqual(self.patched(), "/desk")

        self.original.assert_called_once()

    def test_system_user_uses_original(self):
        with patch.object(
            frappe.local, "session", frappe._dict(user="Administrator"), create=True
        ), patch("digital_subscriptions.portal.is_website_user", return_value=False):
            self.assertEqual(self.patched(), "/desk")

        self.original.assert_called_once()

    def test_wrapper_is_marked(self):
        self.assertTrue(getattr(self.patched, "_digital_subscriptions_portal_guard"))

    def test_patch_is_idempotent(self):
        self.assertIs(patch_portal_home(), patch_portal_home())

    def test_app_permission_hides_from_website_users(self):
        with patch("digital_subscriptions.portal.is_website_user", return_value=True):
            self.assertFalse(has_app_permission())

        with patch("digital_subscriptions.portal.is_website_user", return_value=False):
            self.assertTrue(has_app_permission())
