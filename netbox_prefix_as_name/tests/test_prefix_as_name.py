from core.models import ObjectType
from django.test import TestCase, override_settings
from extras.models import CustomField
from ipam.models import Prefix
from ipam.tables import PrefixTable

from netbox_prefix_as_name import LABEL_TAG, patch_prefix_table
from netbox_prefix_as_name.templatetags.prefix_as_name import prefix_as_name_label


def plugin_settings(**kwargs):
    return override_settings(PLUGINS_CONFIG={"netbox_prefix_as_name": kwargs})


class PrefixTableColumnTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.named = Prefix.objects.create(prefix="10.20.0.0/16", description="Prague DC")
        cls.unnamed = Prefix.objects.create(prefix="10.30.0.0/16")

    def render_cell(self, prefix):
        table = PrefixTable(Prefix.objects.filter(pk=prefix.pk))
        return str(table.rows[0].get_cell("prefix"))

    def test_column_is_patched(self):
        self.assertIn(LABEL_TAG, PrefixTable.base_columns["prefix"].template_code)

    def test_patch_is_idempotent(self):
        before = PrefixTable.base_columns["prefix"]
        self.assertTrue(patch_prefix_table())
        self.assertIs(PrefixTable.base_columns["prefix"], before)

    def test_named_prefix_shows_name_and_cidr(self):
        html = self.render_cell(self.named)
        self.assertIn("Prague DC", html)
        self.assertIn(f'<small class="text-muted" id="prefix_{self.named.pk}">10.20.0.0/16</small>', html)
        self.assertIn(self.named.get_absolute_url(), html)

    def test_copy_button_target_holds_only_cidr(self):
        # NetBox's row copy button copies the element with id="prefix_<pk>": it must be the
        # CIDR alone, and appear exactly once (not also on the link).
        for prefix in (self.named, self.unnamed):
            html = self.render_cell(prefix)
            self.assertEqual(html.count(f'id="prefix_{prefix.pk}"'), 1)
            self.assertRegex(html, rf'id="prefix_{prefix.pk}">{prefix.prefix}</')

    def test_unnamed_prefix_shows_cidr_only(self):
        html = self.render_cell(self.unnamed)
        self.assertIn("10.30.0.0/16", html)
        self.assertNotIn("text-muted", html)

    def test_export_keeps_raw_prefix(self):
        table = PrefixTable(Prefix.objects.filter(pk=self.named.pk))
        self.assertEqual(str(table.rows[0].get_cell_value("prefix")), "10.20.0.0/16")


class LabelTagTest(TestCase):
    def test_name_is_html_escaped(self):
        prefix = Prefix(prefix="10.0.0.0/8", description="<b>evil</b>")
        html = prefix_as_name_label(prefix)
        self.assertIn("&lt;b&gt;evil&lt;/b&gt;", html)
        self.assertNotIn("<b>", html)

    def test_blank_description_falls_back_to_cidr(self):
        self.assertEqual(prefix_as_name_label(Prefix(prefix="10.0.0.0/8", description="  ")), "<span>10.0.0.0/8</span>")

    @plugin_settings(show_prefix=False)
    def test_show_prefix_false_hides_cidr(self):
        # The CIDR stays in the page, visually hidden, as the copy button's target
        prefix = Prefix(pk=7, prefix="10.0.0.0/8", description="Corp")
        self.assertEqual(
            prefix_as_name_label(prefix), 'Corp<span class="visually-hidden" id="prefix_7">10.0.0.0/8</span>'
        )

    @plugin_settings(custom_field="prefix_name")
    def test_custom_field_source(self):
        field = CustomField.objects.create(name="prefix_name", type="text")
        field.object_types.set([ObjectType.objects.get_for_model(Prefix)])
        prefix = Prefix.objects.create(
            prefix="10.0.0.0/8",
            description="ignored",
            custom_field_data={"prefix_name": "Corporate"},
        )
        prefix.refresh_from_db()
        with self.assertNumQueries(0):
            html = prefix_as_name_label(prefix)
        self.assertIn("Corporate", html)
        self.assertNotIn("ignored", html)

    @plugin_settings(custom_field="prefix_name")
    def test_custom_field_empty_falls_back_to_cidr(self):
        self.assertEqual(prefix_as_name_label(Prefix(prefix="10.0.0.0/8", description="x")), "<span>10.0.0.0/8</span>")
