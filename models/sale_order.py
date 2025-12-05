# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _



class SaleOrders(models.Model):
	_inherit = "sale.order"

	remarks = fields.Char(string="Remarks")
	enable_payment_sale=fields.Boolean(string='Invoice Has Same Backdate',default=False)
	pay_remark_sale=fields.Boolean(string='Delivery Order Has Same Backdate',default=False)

	@api.model
	def default_get(self, fields):
		res = super(SaleOrders, self).default_get(fields)
		active_ids = self._context.get('active_ids')
		enable_payment_sale=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_payment_sale")
		res.update({
			'enable_payment_sale': enable_payment_sale,
		})
		return res

	def _prepare_invoice(self):
		res = super()._prepare_invoice()
		for order in self:
			res['remarks'] = order.remarks
			if order.enable_payment_sale == True:
				res['invoice_date'] = order.effective_date if order.effective_date else order.date_order
		return res

	def action_confirm(self):
		res = super(SaleOrders, self).action_confirm()
		for order in self:
			for picking in order.picking_ids:
				picking.remarks = order.remarks 
		return res
