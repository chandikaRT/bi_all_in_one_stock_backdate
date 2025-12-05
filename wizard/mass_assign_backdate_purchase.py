# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date, datetime
from odoo.exceptions import UserError, AccessError


class MassAssignBackdatePurchase(models.Model):
    _name = 'mass.assign.backdate.purchase.wizard'
    _description = 'Mass Assign Backdate Purchase'

    purchase_date = fields.Datetime(string="Purchase Date", required=True)
    remarks = fields.Text(string="Remarks")
    purchase_order_ids = fields.Many2many('purchase.order')
    enable_backdate_purchase=fields.Boolean(string='Enable Backdate For Purchase Order',default=False)
    enable_remark_purchase=fields.Boolean(string='Enable Remark For Purchase Order ',default=False)
    inv_remark_purchase=fields.Boolean(string='Remark Mandatory For Purchase Order',default=False) 
    enable_payment_purchase=fields.Boolean(string='Bill has same Purchase',default=False)
    pay_remark_purchase=fields.Boolean(string='Receipt  Has Same Purchase',default=False)

    @api.model
    def default_get(self, fields_list):
        res = super(MassAssignBackdatePurchase, self).default_get(fields_list)
        purchase_activate_ids = self.env.context.get('active_ids', [])
        enable_backdate_purchase=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_backdate_purchase")
        enable_remark_purchase=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_remark_purchase")
        enable_payment_purchase=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_payment_purchase")
        inv_remark_purchase=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.inv_remark_purchase")
        pay_remark_purchase=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.pay_remark_purchase")
        if purchase_activate_ids:
            purchase_orders = self.env['purchase.order'].browse(purchase_activate_ids)
            res['purchase_order_ids'] = [(6, 0, purchase_orders.ids)]
            res.update({
                'enable_backdate_purchase': enable_backdate_purchase,
                'enable_remark_purchase': enable_remark_purchase,
                'inv_remark_purchase':inv_remark_purchase,
                'enable_payment_purchase':enable_payment_purchase,
                'pay_remark_purchase':pay_remark_purchase,

        })
        return res



    def purchase_backdate_order_wizard(self):
        active_ids = self.env.context.get('active_ids')
        return {
            'name': 'Assign Backdate',
            'res_model': 'mass.assign.backdate.purchase.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('bi_all_in_one_stock_backdate.wizard_mass_assign_backdate_purchase').id,
            'context': {
                'default_purcahse_order_ids': [(6, 0, active_ids)],
            },
            'target': 'new',
            'type': 'ir.actions.act_window'
        }
       

    def on_click_confirm_purchase(self):
        if self.purchase_date.date() >= datetime.now().date():
            raise UserError(_('Please Enter Correct Back Date'))
        for purchase_order in self.purchase_order_ids:
            purchase_order.write({
              'date_order' : self.purchase_date,
              'date_planned' : self.purchase_date,
              'date_approve' : self.purchase_date,
              'remarks' : self.remarks,
        })
            if self.enable_payment_purchase == True:

                for invoice in self.env['account.move'].search([('invoice_origin', '=', purchase_order.name)]):
                    invoice.button_draft()
                    invoice.write({'name': '','remarks': self.remarks, 'invoice_date': self.purchase_date,})
                    invoice.action_post()
            if self.pay_remark_purchase == True:
                for picking in purchase_order.picking_ids:
                    picking.write({
                        'remarks': self.remarks,
                        'scheduled_date': self.purchase_date,
                        'date_done':self.purchase_date,
                    })

                    for move in picking.move_ids_without_package:
                         move.write({
                        'move_remark': self.remarks,
                        'date': self.purchase_date,
                    })

                    journal_entries = move.account_move_ids
                    bill_entries = purchase_order.invoice_ids
                    if journal_entries:
                        journal_entries.button_draft()

                        journal_entries.write({
                            'name': "",
                            'date': self.purchase_date,
                            'remarks': self.remarks
                        })
                        journal_entries.action_post()