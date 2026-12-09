# NetBox Prefix as Name

A [NetBox](https://github.com/netbox-community/netbox) plugin that shows a prefix's **name**
instead of only its CIDR (for example `10.20.0.0/16`) in the IPAM prefix tables. It works
like phpIPAM's "show subnet name" option, and makes nested containers easier to follow.

![Prefix list with names](docs/img/prefix-list.png)

- Prefixes **with** a name show the name as the link, with the CIDR in small grey text.
- Prefixes **without** a name show the CIDR, exactly as before.
- The tree indentation (depth dots), sorting, filtering and CSV export are unchanged.
- The name comes from the prefix's **Description** field, or from a custom field you choose.

It changes every table that uses NetBox's `PrefixTable`, including:

- **IPAM → Prefixes**
- The **Child Prefixes** tab of a prefix
- Prefix lists on other objects (VLANs, VRFs, sites and so on)

## Compatibility

| NetBox version | Plugin version |
|----------------|----------------|
| 4.0 – 4.7      | 0.1.x          |

Each NetBox minor release above is tested in CI (see
[`.github/workflows/ci.yml`](.github/workflows/ci.yml)). NetBox 3.x is not supported.

## Installation

### 1. Install the package

The plugin is installed from this GitHub repository, pinned to a release tag (see
[Releases](https://github.com/Rexonix-Connect/netbox-prefix-as-name-plugin/releases)).
Install it into the same Python environment as NetBox (on a standard install,
`/opt/netbox/venv`):

```bash
source /opt/netbox/venv/bin/activate
pip install 'netbox-prefix-as-name @ git+https://github.com/Rexonix-Connect/netbox-prefix-as-name-plugin.git@v0.1.0'
```

The `netbox-prefix-as-name @` part names the package. Keep it: tools that read
requirement files use it to know which package the line installs.

So that NetBox's `upgrade.sh` reinstalls the plugin on every upgrade, also add the same
requirement to `local_requirements.txt`:

```bash
echo 'netbox-prefix-as-name @ git+https://github.com/Rexonix-Connect/netbox-prefix-as-name-plugin.git@v0.1.0' >> /opt/netbox/local_requirements.txt
```

For [netbox-docker](https://github.com/netbox-community/netbox-docker), add the same line to
`plugin_requirements.txt` and rebuild the image, as described in the netbox-docker
[plugin guide](https://github.com/netbox-community/netbox-docker/wiki/Using-Netbox-Plugins).

To upgrade later, change `@v0.1.0` to the new tag in both places.

### 2. Enable the plugin

In `configuration.py` (netbox-docker: `configuration/plugins.py`):

```python
PLUGINS = [
    "netbox_prefix_as_name",
]
```

### 3. Restart NetBox

```bash
sudo systemctl restart netbox netbox-rq
```

The plugin has no database tables, so no `migrate` is needed.

## Configuration

All settings are optional. Defaults:

```python
PLUGINS_CONFIG = {
    "netbox_prefix_as_name": {
        # Custom field on ipam.Prefix to use as the name.
        # None uses the built-in Description field.
        "custom_field": None,
        # Also show the CIDR, in small grey text, after the name.
        "show_prefix": True,
    },
}
```

### Use a custom field instead of Description

Useful if you already use Description for something else.

1. Go to **Customization → Custom Fields → Add**.
2. Object types: **IPAM > Prefix**. Name: `prefix_name`. Type: **Text**.
3. Set `"custom_field": "prefix_name"` in `PLUGINS_CONFIG` and restart NetBox.

If your plugin settings are kept in a JSON file rather than in `configuration.py`, write
the same settings in JSON, nested under the plugin's name:

```json
"netbox_prefix_as_name": {
  "custom_field": "prefix_name",
  "show_prefix": true
}
```

JSON spells the values `true`, `false` and `null`, not Python's `True`, `False` and `None`.

When the custom field is set, Description is ignored. Prefixes with an empty custom field
show their CIDR.

### Tips

- With Description as the source, the **Description** column repeats the name. Hide it with
  **Configure Table** on the prefix list.
- To set the table layout for all users, use `DEFAULT_USER_PREFERENCES` in
  `configuration.py`. See the
  [NetBox docs](https://github.com/netbox-community/netbox/blob/main/docs/configuration/default-values.md#default_user_preferences).

## How it works and limits

NetBox has no official plugin API to change a built-in table column. When NetBox starts, this
plugin takes NetBox's own template for the **Prefix** column, swaps only the link text, and
puts the new column back on `PrefixTable`. Everything else in the template (links, depth
dots, "Available" rows) stays as NetBox ships it. This technique is often called
"monkey-patching".

What that means for you:

- **Check after each NetBox upgrade.** If a new NetBox version changes the template so the
  plugin no longer recognises it, the plugin **does nothing** and logs this warning:

  ```
  netbox_prefix_as_name: PrefixTable 'prefix' column has an unexpected layout; prefix names are NOT shown.
  ```

  NetBox keeps working; prefixes just show as CIDRs again. Please open an issue.
- **The setting applies to all users.** There is no per-user on/off switch yet.
- **Sorting is by CIDR**, not by name, so the tree order stays correct.
- **Only prefix tables change.** Page titles, breadcrumbs, search results and the REST API
  still show the CIDR.

## Uninstall

1. Remove `netbox_prefix_as_name` from `PLUGINS` (and its `PLUGINS_CONFIG` entry).
2. Remove its line from `local_requirements.txt` (or `plugin_requirements.txt`).
3. `pip uninstall netbox-prefix-as-name`
4. Restart NetBox.

No data is stored, so nothing needs cleaning up.

## Development

Tests run inside a NetBox checkout, with PostgreSQL and Redis available:

```bash
git clone --branch v4.7.7 https://github.com/netbox-community/netbox.git
python -m venv venv && . venv/bin/activate
pip install -r netbox/requirements.txt -e /path/to/netbox-prefix-as-name-plugin
# Write netbox/netbox/netbox/configuration.py with your DATABASE, REDIS, SECRET_KEY and
# PLUGINS = ["netbox_prefix_as_name"]
cd netbox/netbox && python manage.py test netbox_prefix_as_name
```

Lint and format with [Ruff](https://docs.astral.sh/ruff/):

```bash
ruff check . && ruff format --check .
```

When adding support for a new NetBox release, add it to the CI matrix, to the
compatibility table above, and raise `max_version` in `netbox_prefix_as_name/__init__.py`.

## License

[Apache License 2.0](LICENSE)
