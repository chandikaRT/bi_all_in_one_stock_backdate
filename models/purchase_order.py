# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

class PurchaseOrders(models.Model):
	_inherit = "purchase.order"

	remarks = fields.Char(string="Remarks")
	date = fields.Datetime(string="Date")
	pay_remark_purchase=fields.Boolean(string='Receipt  Has Same Purchase',default=False)
	enable_payment_purchase=fields.Boolean(string='Bill  Has Same Purchase',default=False)

	@api.model
	def default_get(self, fields):
		res = super(PurchaseOrders, self).default_get(fields)
		active_ids = self._context.get('active_ids')
		enable_payment_purchase=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_payment_purchase")
		pay_remark_purchase=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.pay_remark_purchase")
		res.update({
			'enable_payment_purchase': enable_payment_purchase,
			'pay_remark_purchase': pay_remark_purchase,
		})
		return res

	def action_create_invoice(self):
		res = super(PurchaseOrders, self).action_create_invoice()
		for order in self:
			if order.invoice_ids:
				invoice = order.invoice_ids[-1]
				invoice.remarks = order.remarks
				if order.enable_payment_purchase == True:
					invoice.invoice_date = order.effective_date if order.effective_date else order.date_approve
		return res

	def button_confirm(self):
		res = super(PurchaseOrders, self).button_confirm()
		for order in self:
			for picking in order.picking_ids:
				picking.remarks = order.remarks  
		return res
