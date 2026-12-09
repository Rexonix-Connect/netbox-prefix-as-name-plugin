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
        self.assertIn('<small class="text-muted">10.20.0.0/16</small>', html)
        self.assertIn(self.named.get_absolute_url(), html)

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
        self.assertEqual(prefix_as_name_label(Prefix(prefix="10.0.0.0/8", description="  ")), "10.0.0.0/8")

    @plugin_settings(show_prefix=False)
    def test_show_prefix_false_hides_cidr(self):
        self.assertEqual(prefix_as_name_label(Prefix(prefix="10.0.0.0/8", description="Corp")), "Corp")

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
        html = prefix_as_name_label(prefix)
        self.assertIn("Corporate", html)
        self.assertNotIn("ignored", html)

    @plugin_settings(custom_field="prefix_name")
    def test_custom_field_empty_falls_back_to_cidr(self):
        self.assertEqual(prefix_as_name_label(Prefix(prefix="10.0.0.0/8", description="x")), "10.0.0.0/8")
