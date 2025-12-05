# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _



class StockPicking(models.Model):
	_inherit = "stock.picking"

	remarks = fields.Char(string="Remarks")
	enable_remark_inv=fields.Boolean(string='Delivery Order Has Same Backdate',default=False)
	inv_remark_inv=fields.Boolean(string='Invoice Has Same Backdate',default=False)

	@api.model
	def default_get(self, fields):
		res = super(StockPicking, self).default_get(fields)
		active_ids = self._context.get('active_ids')
		enable_remark_inv=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_remark_inv")
		res.update({
				'enable_remark_inv': enable_remark_inv,
			   
		})
		return res
	
	def _set_scheduled_date(self):
		for picking in self:
			picking.move_ids.write({'date': picking.scheduled_date})

	def button_validate(self):
		res = super().button_validate() # Call the original button method
		for picking in self:
			if picking.remark:
				picking.move_ids.write({'remark': picking.remark}) # Update stock.move
		return res

	def write(self, vals):
		res = super().write(vals) 
		if 'remark' in vals and not self.env.context.get('from_purchase'):
			for picking in self:
				purchase_order = self.env['purchase.order'].search([('name', '=', picking.origin)], limit=1)
				if purchase_order:
					purchase_order.with_context(from_picking=True).write({'remark': vals['remark']})
		return res


	def _action_done(self):
		"""Call `_action_done` on the `stock.move` of the `stock.picking` in `self`.
		This method makes sure every `stock.move.line` is linked to a `stock.move` by either
		linking them to an existing one or a newly created one.

		If the context key `cancel_backorder` is present, backorders won't be created.

		:return: True
		:rtype: bool
		"""
		self._check_company()

		todo_moves = self.move_ids.filtered(
			lambda self: self.state in ['draft', 'waiting', 'partially_available', 'assigned', 'confirmed'])
		for picking in self:
			if picking.owner_id:
				picking.move_ids.write({'restrict_partner_id': picking.owner_id.id})
				picking.move_line_ids.write({'owner_id': picking.owner_id.id})
		todo_moves._action_done(cancel_backorder=self.env.context.get('cancel_backorder'))
		to_date = fields.Datetime.now()
		if self.env.context.get('back_date', False):
			to_date = self.env.context.get('back_date', False)
		self.write({'date_done': to_date, 'priority': '0'})

		# if incoming/internal moves make other confirmed/partially_available moves available, assign them
		done_incoming_moves = self.filtered(
			lambda p: p.picking_type_id.code in ('incoming', 'internal')).move_ids.filtered(
			lambda m: m.state == 'done')
		done_incoming_moves._trigger_assign()

		self._send_confirmation_email()
		return True
