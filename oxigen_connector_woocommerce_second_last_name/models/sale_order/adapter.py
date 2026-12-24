# Copyright 2026 NuoBiT Solutions SL - Eric Antones <eantones@nuobit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tools import remove_accents

from odoo.addons.component.core import Component

# Words that belong to the last name they come before, as in "San Martín"
LAST_NAME_PARTICLES = {
    "da",
    "das",
    "de",
    "del",
    "dels",
    "do",
    "dos",
    "el",
    "els",
    "la",
    "las",
    "les",
    "los",
    "san",
    "sant",
    "santa",
    "santo",
}


class WooCommerceSaleOrderAdapter(Component):
    _inherit = "woocommerce.sale.order.adapter"

    def _has_both_last_names(self, last_name, second_last_name):
        """Whether ``last_name`` is another last name followed by
        ``second_last_name``, whatever their case and accents."""
        words = remove_accents(last_name).lower().split()
        second_words = remove_accents(second_last_name).lower().split()
        first_words = words[: len(words) - len(second_words)]
        ends_with_second = words == first_words + second_words
        # No words, or only particles, are not a last name of their own
        has_first = not LAST_NAME_PARTICLES.issuperset(first_words)
        return ends_with_second and has_first

    def _get_billing(self, value, hash_fields):
        meta_data = {item["key"]: item["value"] for item in value["meta_data"]}
        last_name = value["billing"]["last_name"]
        second_last_name = meta_data.get("_billing_second_last_name") or ""
        # The checkout requires the second last name, so a buyer who has none
        # types a dash or a dot. It also fills in the last name saved in the
        # buyer's account, which may already be both
        has_second = any(char.isalpha() for char in second_last_name)
        if has_second and not self._has_both_last_names(last_name, second_last_name):
            value["billing"]["last_name"] = " ".join(
                last_name.split() + second_last_name.split()
            )
        return super()._get_billing(value, hash_fields)
