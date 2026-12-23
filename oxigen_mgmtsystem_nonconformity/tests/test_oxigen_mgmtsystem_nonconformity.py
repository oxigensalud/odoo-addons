# Copyright 2026 NuoBiT Solutions SL - Eric Antones <eantones@nuobit.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from lxml import etree

from odoo.tests.common import TransactionCase, tagged
from odoo.tools.safe_eval import safe_eval


# After the install: while modules load, the form leaves out the views of no
# loaded module's XML-ID, so a view created by a test would not apply
@tagged("post_install", "-at_install")
class TestOxigenMgmtsystemNonconformity(TransactionCase):
    def setUp(self):
        super().setUp()
        self.page_model = self.env["document.page"]
        self.form = self.env.ref(
            "mgmtsystem_nonconformity.view_mgmtsystem_nonconformity_form"
        )

    def _procedures_domain(self):
        # The domain the procedures picker of the nonconformity form carries
        view = self.env["mgmtsystem.nonconformity"].fields_view_get(
            view_id=self.form.id, view_type="form"
        )
        [node] = etree.fromstring(view["arch"]).xpath("//field[@name='procedure_ids']")
        return safe_eval(node.get("domain"))

    def test_procedures_offered(self):
        """Every document is offered as a procedure, whatever its category or
        without one; a category never is."""
        category = self.page_model.create({"name": "Records", "type": "category"})
        document = self.page_model.create(
            {
                "name": "Cleaning record",
                "type": "content",
                "parent_id": category.id,
                "content": "Test",
            }
        )
        subcategory = self.page_model.create(
            {"name": "Laboratory", "type": "category", "parent_id": category.id}
        )
        nested_document = self.page_model.create(
            {
                "name": "Spill response",
                "type": "content",
                "parent_id": subcategory.id,
                "content": "Test",
            }
        )
        loose_document = self.page_model.create(
            {"name": "Visitor guide", "type": "content", "content": "Test"}
        )
        offered = self.page_model.search(self._procedures_domain())
        self.assertIn(document, offered)
        self.assertIn(nested_document, offered)
        self.assertIn(loose_document, offered)
        self.assertNotIn(category, offered)
        self.assertNotIn(subcategory, offered)

    def test_domain_kept_over_another_view(self):
        """The domain stays this module's when another view of the form sets
        one with the default priority, as
        mgmtsystem_nonconformity_document_category does."""
        self.env["ir.ui.view"].create(
            {
                "name": "mgmtsystem.nonconformity.form - restricted procedures",
                "model": "mgmtsystem.nonconformity",
                "inherit_id": self.form.id,
                "arch": "<field name='procedure_ids' position='attributes'>"
                "<attribute name='domain'>[('id', '=', 0)]</attribute>"
                "</field>",
            }
        )
        self.assertEqual(self._procedures_domain(), [("type", "=", "content")])
