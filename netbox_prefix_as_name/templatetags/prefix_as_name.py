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
        value = (getattr(prefix, "cf", None) or {}).get(custom_field)
    else:
        value = getattr(prefix, "description", "")
    return str(value).strip() if value else ""


@register.simple_tag
def prefix_as_name_label(prefix):
    """
    Link text for a prefix: its name (with the CIDR in small grey text), or just the CIDR
    when the prefix has no name. All values are HTML-escaped.
    """
    name = get_prefix_name(prefix)
    if not name:
        return format_html("{}", prefix.prefix)
    if get_setting("show_prefix", True):
        return format_html('{} <small class="text-muted">{}</small>', name, prefix.prefix)
    return format_html("{}", name)
