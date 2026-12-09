# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-09

### Added

- Show the prefix name (Description, or a chosen custom field) as the link text in NetBox's
  prefix tables, with the CIDR in small grey text.
- `custom_field` and `show_prefix` settings.
- Safe fallback: if the NetBox template is not recognised, the table is left unchanged and
  a warning is logged.
- Support for NetBox 4.0 – 4.7, tested in CI.

[Unreleased]: https://github.com/Rexonix-Connect/netbox-prefix-as-name-plugin/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Rexonix-Connect/netbox-prefix-as-name-plugin/releases/tag/v0.1.0
