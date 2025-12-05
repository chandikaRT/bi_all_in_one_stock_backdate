# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date, datetime
from odoo.exceptions import UserError, AccessError


class MassAssignBackdateSale(models.Model):
    _name = 'mass.assign.backdate.sale.wizard'
    _description = 'Mass Assign Backdate sale'

    order_date = fields.Datetime(string="Order Date", required=True)
    remarks = fields.Text(string="Remarks")
    sale_order_ids = fields.Many2many('sale.order')
    enable_backdate_sale=fields.Boolean(string='Enable Backdate For Sale Order',default=False)
    enable_remark_sale=fields.Boolean(string='Enable Remark For Sale Order ',default=False)
    inv_remark_sale=fields.Boolean(string='Remark Mandatory For Sale Order',default=False)
    pay_remark_sale=fields.Boolean(string='Delivery Order Has Same Backdate',default=False)
    enable_payment_sale=fields.Boolean(string='Pay Order Has Same Backdate',default=False)

    @api.model
    def default_get(self, fields):
        res = super(MassAssignBackdateSale, self).default_get(fields)
        active_ids = self._context.get('active_ids')
        enable_backdate_sale=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_backdate_sale")
        enable_remark_sale=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_remark_sale")
        inv_remark_sale=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.inv_remark_sale")
        pay_remark_sale=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.pay_remark_sale")
        enable_payment_sale=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_payment_sale")
        res.update({
                'enable_backdate_sale': enable_backdate_sale,
                'enable_remark_sale': enable_remark_sale,
                'inv_remark_sale':inv_remark_sale,
                'pay_remark_sale':pay_remark_sale,
                'enable_payment_sale':enable_payment_sale,
        })
        return res  

    def sale_backdate_order_wizard(self):
        active_ids = self.env.context.get('active_ids')
        dataa =  {
            'name': 'Assign Backdate',
            'res_model': 'mass.assign.backdate.sale.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('bi_all_in_one_stock_backdate.wizard_mass_assign_backdate_sale').id,
            'context': {
                'default_sale_order_ids': [(6, 0, active_ids)],
            },
            'target': 'new',
            'type': 'ir.actions.act_window'
        }
        return dataa

    def on_click_confirm_sale(self):
        if self.order_date.date() >= datetime.now().date():
            raise UserError(_('Please Enter Correct Back Date'))
        for sale_order in self.sale_order_ids:
            sale_order.write({
              'date_order' : self.order_date,
              'remarks' : self.remarks
            })
            if self.pay_remark_sale == True:
                for picking in sale_order.picking_ids:
                    picking.write({'remarks': self.remarks, 'scheduled_date': self.order_date, 'date_done' : self.order_date,})
                    for move in picking.move_ids_without_package:
                        move.write({'move_remark': self.remarks, 'date': self.order_date,})
                for invoice in sale_order.invoice_ids:
                    invoice.write({'remarks': self.remarks, 'invoice_date': self.order_date})
            if self.enable_payment_sale == True:
                for invoice in self.env['stock.move'].search([('reference', '=', picking.name)]):

                    journal_entries = invoice.account_move_ids
                    if journal_entries:

                        journal_entries.button_draft()

                        journal_entries.write({
                            'name':"",
                            'date': self.order_date,
                            'remarks': self.remarks
                        })
                        journal_entries.action_post()