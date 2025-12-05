# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _



class AccountPayment(models.Model):
	_inherit = "account.payment"

	remarks = fields.Text(string="Remarks")


class AccountPaymentRegister(models.TransientModel):
	_inherit = "account.payment.register"


	@api.model
	def default_get(self, fields):
		res = super(AccountPaymentRegister, self).default_get(fields)
		active_id = self.env.context.get('active_id',[])

		if active_id:
			invoice_id = self.env['account.move'].sudo().browse(active_id)
			if invoice_id:
				res.update({'remarks': invoice_id.remarks,'payment_date':invoice_id.invoice_date})	
		return res

	remarks = fields.Text(string="Remarks")


	def _create_payment_vals_from_wizard(self, batch_result):
		res = super(AccountPaymentRegister, self)._create_payment_vals_from_wizard(batch_result)
		
		res['date'] = self.payment_date
		res['remarks'] = self.remarks
		return res
