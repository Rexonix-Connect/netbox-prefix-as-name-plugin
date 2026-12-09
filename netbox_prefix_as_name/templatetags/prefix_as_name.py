from django import template
from django.conf import settings
from django.utils.html import format_html

register = template.Library()

PLUGIN_NAME = "netbox_prefix_as_name"


def get_setting(key, default=None):
    return settings.PLUGINS_CONFIG.get(PLUGIN_NAME, {}).get(key, default)


def get_prefix_name(prefix):
    """Return the name configured for this prefix, or an empty string."""
    custom_field = get_setting("custom_field")
    if custom_field:
        # Read the raw stored value. Prefix.cf would deserialize every custom field,
        # which costs a database query per row for object-type fields.
        value = (getattr(prefix, "custom_field_data", None) or {}).get(custom_field)
    else:
        value = getattr(prefix, "description", "")
    return str(value).strip() if value else ""


@register.simple_tag
def prefix_as_name_label(prefix):
    """
    Link text for a prefix: its name (with the CIDR in small grey text), or just the CIDR
    when the prefix has no name. All values are HTML-escaped.

    The element holding the CIDR carries id="prefix_<pk>", the target of NetBox's row copy
    button, so that button copies a plain CIDR. When the CIDR is not shown, it is kept in a
    visually hidden element for the same reason.
    """
    cidr = prefix.prefix
    name = get_prefix_name(prefix)
    id_attr = format_html(' id="prefix_{}"', prefix.pk) if prefix.pk else ""

    if not name:
        return format_html("<span{}>{}</span>", id_attr, cidr)
    if get_setting("show_prefix", True):
        return format_html('{} <small class="text-muted"{}>{}</small>', name, id_attr, cidr)
    return format_html('{}<span class="visually-hidden"{}>{}</span>', name, id_attr, cidr)
