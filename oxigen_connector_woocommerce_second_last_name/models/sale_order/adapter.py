# Copyright 2026 NuoBiT Solutions SL - Eric Antones <eantones@nuobit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tools import remove_accents

from odoo.addons.component.core import Component


class WooCommerceSaleOrderAdapter(Component):
    _inherit = "woocommerce.sale.order.adapter"

    def _has_both_last_names(self, last_name, second_last_name):
        """Whether ``last_name`` already ends with ``second_last_name``, as when
        the checkout fills it in from the buyer's account. A single word is only
        one last name, even if the two are equal."""
        words = remove_accents(last_name).lower().split()
        second_words = remove_accents(second_last_name).lower().split()
        return len(words) > 1 and words[-len(second_words) :] == second_words

    def _get_billing(self, value, hash_fields):
        meta_data = {item["key"]: item["value"] for item in value["meta_data"]}
        last_name = value["billing"]["last_name"]
        second_last_name = meta_data.get("_billing_second_last_name") or ""
        # The checkout requires the second last name, so a buyer who has none
        # types a dash or a dot
        has_second = any(char.isalpha() for char in second_last_name)
        if has_second and not self._has_both_last_names(last_name, second_last_name):
            value["billing"]["last_name"] = " ".join(
                last_name.split() + second_last_name.split()
            )
        return super()._get_billing(value, hash_fields)
