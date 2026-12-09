"""NetBox plugin that shows a prefix's name instead of its CIDR in prefix tables."""

import logging

from netbox.plugins import PluginConfig

__version__ = "0.1.0"

logger = logging.getLogger(__name__)

# The text in NetBox's own prefix-link template that this plugin swaps out.
PREFIX_PLACEHOLDER = "{{ record.prefix }}"
LABEL_TAG = "{% prefix_as_name_label record %}"
LOAD_TAG = "{% load prefix_as_name %}"
# NetBox's row copy button copies the element with this id. It is moved from the link to
# the element that holds only the CIDR, so the button still copies a plain CIDR.
COPY_TARGET_ID = ' id="prefix_{{ record.pk }}"'


class PrefixAsNameConfig(PluginConfig):
    name = "netbox_prefix_as_name"
    verbose_name = "Prefix as Name"
    description = "Show a prefix's name (description or custom field) instead of its CIDR."
    version = __version__
    author = "Rexonix Connect"
    base_url = "prefix-as-name"
    min_version = "4.0.0"
    max_version = "4.7.99"
    default_settings = {
        # Name of a custom field on ipam.Prefix to use as the name.
        # None (default) uses the built-in Description field.
        "custom_field": None,
        # Also show the CIDR, in small grey text, after the name.
        "show_prefix": True,
    }

    def ready(self):
        super().ready()
        patch_prefix_table()


def patch_prefix_table():
    """
    Replace the "Prefix" column of NetBox's PrefixTable with a copy whose link text is the
    prefix's name.

    NetBox has no official API to change a built-in column, so this reuses NetBox's own
    template (keeping the depth indicators and links) and swaps only the link text. If the
    template no longer looks as expected (for example after a NetBox upgrade), the table is
    left unchanged and a warning is logged, so NetBox keeps working.

    Returns True if the column was patched.
    """
    from ipam.tables import PrefixTable
    from netbox.tables import columns

    original = PrefixTable.base_columns.get("prefix")
    template_code = getattr(original, "template_code", None) or ""
    if LABEL_TAG in template_code:
        return True  # Already patched
    if PREFIX_PLACEHOLDER not in template_code:
        logger.warning(
            "netbox_prefix_as_name: PrefixTable 'prefix' column has an unexpected layout; "
            "prefix names are NOT shown. This NetBox version may not be supported."
        )
        return False

    PrefixTable.base_columns["prefix"] = columns.TemplateColumn(
        template_code=LOAD_TAG + template_code.replace(COPY_TARGET_ID, "").replace(PREFIX_PLACEHOLDER, LABEL_TAG),
        verbose_name=original.verbose_name,
        order_by=("prefix",),
        export_raw=getattr(original, "export_raw", True),
        attrs=original.attrs,
    )
    return True


config = PrefixAsNameConfig
