# Copyright 2026 NuoBiT Solutions SL - Eric Antones <eantones@nuobit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import copy
from unittest.mock import patch

from odoo import fields

from odoo.addons.component.tests.common import SavepointComponentCase


class TestSaleOrderImport(SavepointComponentCase):
    """Shop orders imported by the connector, only the shop's API faked."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pricelist = cls.env["product.pricelist"].create(
            {"name": "WooCommerce test pricelist"}
        )
        cls.backend = cls.env["woocommerce.backend"].create(
            {
                "name": "WooCommerce test backend",
                "url": "http://127.0.0.1:1",
                "consumer_key": "ck_test",
                "consumer_secret": "cs_test",
                # No export languages: with connector_woocommerce_wpml
                # installed, each of them needs a WPML code
                "language_id": cls.env.ref("base.lang_en").id,
                "client_order_ref_prefix": "WC",
                "stock_location_ids": [
                    (6, 0, cls.env.ref("stock.stock_location_stock").ids)
                ],
                "discount_pricelist_id": cls.pricelist.id,
            }
        )

    def _address_block(self, last_name):
        """A checkout address block as the shop's API sends it."""
        return {
            "first_name": "Buyer",
            "last_name": last_name,
            "company": "",
            "address_1": "Carrer de Mallorca 1",
            "address_2": "",
            "city": "Barcelona",
            "state": "B",
            "postcode": "08001",
            "country": "ES",
            "phone": "",
        }

    def _import_order(self, order_id, last_name, meta_data):
        """Import, as its job does, a shop order with ``last_name`` in its billing
        and delivery details, and return the order created. It has no products:
        only its contacts matter here."""
        order = {
            "id": order_id,
            "customer_id": 0,
            "status": "on-hold",
            "currency": self.env.company.currency_id.name,
            "payment_method": "",
            "customer_note": "",
            "billing": {
                **self._address_block(last_name),
                "email": "buyer@example.com",
            },
            "shipping": self._address_block(last_name),
            "meta_data": meta_data,
            "line_items": [],
            "shipping_lines": [],
        }
        with self.backend.work_on("woocommerce.sale.order") as work:
            adapter = work.component(usage="backend.adapter")
        # The adapter reorganizes what it reads in place: each read gets a copy
        with patch.object(
            type(adapter),
            "_exec",
            side_effect=lambda *args, **kwargs: [copy.deepcopy(order)],
        ):
            self.env["woocommerce.sale.order"].import_record(
                self.backend, [order_id], fields.Datetime.now()
            )
        return (
            self.env["woocommerce.sale.order"]
            .search(
                [
                    ("backend_id", "=", self.backend.id),
                    ("woocommerce_idsaleorder", "=", order_id),
                ]
            )
            .odoo_id
        )

    def _second_last_name(self, second_last_name):
        """The checkout's second last name, as the shop keeps it in the order's
        meta data."""
        return [
            {"id": 1, "key": "_billing_second_last_name", "value": second_last_name}
        ]

    def test_customer_and_invoice_address_get_both_last_names(self):
        sale = self._import_order(30001, "Alpha", self._second_last_name("Beta"))
        self.assertEqual(sale.partner_id.name, "Buyer Alpha Beta")
        self.assertEqual(sale.partner_invoice_id.name, "Buyer Alpha Beta")

    def test_delivery_address_keeps_its_one_last_name(self):
        sale = self._import_order(30001, "Alpha", self._second_last_name("Beta"))
        self.assertEqual(sale.partner_shipping_id.name, "Buyer Alpha")

    def test_order_without_a_second_last_name_keeps_the_last_name(self):
        sale = self._import_order(30001, "Alpha", [])
        self.assertEqual(sale.partner_id.name, "Buyer Alpha")
        self.assertEqual(sale.partner_invoice_id.name, "Buyer Alpha")

    def test_second_last_name_without_letters_is_left_out(self):
        first_sale = self._import_order(30001, "Alpha", [])
        dash_sale = self._import_order(30002, "Alpha", self._second_last_name("-"))
        dots_sale = self._import_order(30003, "Alpha", self._second_last_name(". ."))
        empty_sale = self._import_order(30004, "Alpha", self._second_last_name(""))
        null_sale = self._import_order(30005, "Alpha", self._second_last_name(None))
        # The same billing details as the first order: its contacts are found
        self.assertEqual(first_sale.partner_invoice_id.name, "Buyer Alpha")
        self.assertEqual(dash_sale.partner_invoice_id, first_sale.partner_invoice_id)
        self.assertEqual(dots_sale.partner_invoice_id, first_sale.partner_invoice_id)
        self.assertEqual(empty_sale.partner_invoice_id, first_sale.partner_invoice_id)
        self.assertEqual(null_sale.partner_invoice_id, first_sale.partner_invoice_id)

    def test_second_last_name_in_another_alphabet_is_joined(self):
        sale = self._import_order(30001, "Alpha", self._second_last_name("Бета"))
        self.assertEqual(sale.partner_invoice_id.name, "Buyer Alpha Бета")

    def test_second_last_name_after_the_first_one_is_not_repeated(self):
        sale = self._import_order(30001, "Alpha Bêta", self._second_last_name("BETA"))
        self.assertEqual(sale.partner_invoice_id.name, "Buyer Alpha Bêta")

    def test_both_last_names_in_each_field_are_not_repeated(self):
        sale = self._import_order(
            30001, "Alpha Beta", self._second_last_name("Alpha Beta")
        )
        self.assertEqual(sale.partner_invoice_id.name, "Buyer Alpha Beta")

    def test_two_equal_last_names_are_both_kept(self):
        sale = self._import_order(30001, "Alpha", self._second_last_name("Alpha"))
        self.assertEqual(sale.partner_invoice_id.name, "Buyer Alpha Alpha")

    def test_second_order_of_a_buyer_reuses_its_contacts(self):
        first_sale = self._import_order(30001, "Alpha", self._second_last_name("Beta"))
        contacts = self.env["res.partner"].with_context(active_test=False).search([])
        second_sale = self._import_order(
            30002, "Alpha", self._second_last_name(" Beta ")
        )
        self.assertEqual(second_sale.partner_id, first_sale.partner_id)
        self.assertEqual(second_sale.partner_invoice_id, first_sale.partner_invoice_id)
        self.assertEqual(
            self.env["res.partner"].with_context(active_test=False).search([]), contacts
        )

    def test_contact_with_both_last_names_is_the_customer(self):
        # The connector finds a customer by name among the contacts with addresses
        customer = self.env["res.partner"].create(
            {
                "name": "Buyer Alpha Beta",
                "child_ids": [(0, 0, {"name": "Buyer address", "type": "other"})],
            }
        )
        sale = self._import_order(30001, "Alpha", self._second_last_name("Beta"))
        self.assertEqual(sale.partner_id, customer)
