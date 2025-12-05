# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, exceptions, api, _
from datetime import datetime
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_confirm_inherit(self):
        if self.env.user.has_group('bi_all_in_one_stock_backdate.group_backdate_administrator'):
            context = dict(self._context or {})
            data_obj = self.env['ir.model.data']
            view_id = self.env.ref('bi_all_in_one_stock_backdate.confirmation_date_wizard')

            return {
                'name': "Select Confirmation Force Date",
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'confirmation.date.wizard',
                'view_id': False,
                'context': context,
                'views': [(view_id.id, 'form')],
                'type': 'ir.actions.act_window',
                'target': 'new',
                'nodestroy': True,
            }
        else:
            return super().action_confirm()


class ConfirmDateWizard(models.TransientModel):
    _name = 'confirmation.date.wizard'
    _description = 'Confirmation Date Wizard'

    pay_remark_sale = fields.Boolean(string='Delivery Order Has Same Backdate', default=False)

    confirmation_force_date = fields.Datetime(string='Confirm Force Date', index=True,
                                              help="Date on which the sales order is confirmed.", copy=False)
    remarks = fields.Char(string="Remarks")

    def action_confirm(self):
        if not self.env.user.has_group('bi_all_in_one_stock_backdate.group_backdate_administrator'):
            raise UserError(
                _('You do not have permission to backdate stock transfers. Please contact your administrator.'))

        context = dict(self._context) or {}
        if context.get('active_id', False):
            sale_obj = self.env['sale.order'].browse(context.get('active_id'))
            sale_obj.action_confirm()
            if self.confirmation_force_date:
                if self.confirmation_force_date.date() >= datetime.now().date():
                    raise UserError(_('Please Enter Correct Back Date'))
                sale_obj.date_order = self.confirmation_force_date
                # sale_obj.remarks = self.remarks
                # sale_obj.date_deadline = self.confirmation_force_date
            picking = self.env['stock.picking'].search([('sale_id', '=', sale_obj.id), ('state', 'not in', ['cancel'])])
            if not sale_obj.commitment_date:
                for pic in picking:
                    if self.confirmation_force_date:
                        picking.scheduled_date = self.confirmation_force_date
                        # picking.remarks = self.remarks

        return True

    def skip_backdate(self):
        context = dict(self._context) or {}
        if context.get('active_id', False):
            sale_obj = self.env['sale.order'].browse(context.get('active_id'))
            sale_obj.action_confirm()

        # vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
