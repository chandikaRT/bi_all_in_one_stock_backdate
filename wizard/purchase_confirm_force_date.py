# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, exceptions, api, _
from datetime import datetime
from odoo.exceptions import UserError

class PurchaseOrder(models.Model):
    _inherit= 'purchase.order'
    
    def action_confirm_inherit(self):
        if self.env.user.has_group('bi_all_in_one_stock_backdate.group_backdate_administrator'):

            context = dict(self._context or {})
            data_obj = self.env['ir.model.data']

            return {
                'name': "Select Confirmation Force Date",
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'confirmation.date.wizard.purchase',
                'view_id': False,
                'context': context,
                'type': 'ir.actions.act_window',
                'target': 'new',
                'nodestroy': True,
            }
        else:
            return super().button_confirm()


class ConfirmDateWizard(models.TransientModel):
    _name = 'confirmation.date.wizard.purchase'
    _description = 'Confirmation Date Wizard'


    confirmation_force_date = fields.Datetime(string='Confirm Force Date', index=True, help="Date on which the sales order is confirmed.", copy=False)
    remarks =fields.Char(string='Remarks')
    pay_remark_purchase=fields.Boolean(string='Delivery Order Has Same Backdate',default=False)


    @api.model
    def default_get(self, fields):
        res = super(ConfirmDateWizard, self).default_get(fields)
        active_ids = self._context.get('active_ids')
        pay_remark_purchase=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.pay_remark_purchase")
        res.update({
                'pay_remark_purchase': pay_remark_purchase,
               
        })
        return res



    def action_confirm(self):
        if not self.env.user.has_group('bi_all_in_one_stock_backdate.group_backdate_administrator'):
            raise UserError(
                _('You do not have permission to backdate stock transfers. Please contact your administrator.'))

        context = dict(self._context) or {}
        if context.get('active_id', False):
            po_obj = self.env['purchase.order'].browse(context.get('active_id'))
            po_obj.button_confirm()
            if self.confirmation_force_date:

            # if not isinstance(self.confirmation_force_date, datetime):
            #     raise UserError(_('Invalid Confirmation Force date.'))
                if self.confirmation_force_date.date() >= datetime.now().date():
                    raise UserError(_('Please Enter Correct Back Date'))
                po_obj.date_approve = self.confirmation_force_date
                picking = self.env['stock.picking'].search([('purchase_id', '=', po_obj.id), ('state', 'not in', ['cancel'])])
                if not po_obj.date_planned:
                    for pic in picking:
                        picking.scheduled_date = self.confirmation_force_date
                else:
                    for pic in picking:
                        picking.scheduled_date = self.confirmation_force_date
        return True

    def skip_backdate(self):
        context = dict(self._context) or {}
        if context.get('active_id', False):
            po_obj = self.env['purchase.order'].browse(context.get('active_id'))
            po_obj.button_confirm()
            

            
# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
