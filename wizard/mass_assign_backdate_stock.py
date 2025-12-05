# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date, datetime
from odoo.exceptions import UserError, AccessError


class MassAssignBackdateStock(models.Model):
    _name = 'mass.assign.backdate.stock.wizard'
    _description = 'Mass Assign Backdate Stock'

    stock_date = fields.Datetime(string="Stock Date", required=True)
    remarks = fields.Text(string="Remarks")
    stock_order_ids = fields.Many2many('stock.picking')
    enable_backdate_inv=fields.Boolean(string='Enable Backdate For Purchase Order',default=False)
    enable_remark_inv=fields.Boolean(string='Enable Remark For Purchase Order ',default=False)
    inv_remark_inv=fields.Boolean(string='Remark Mandatory For Purchase Order',default=False) 

    @api.model
    def default_get(self, fields_list):
        res = super(MassAssignBackdateStock, self).default_get(fields_list)
        stock_activate_ids = self.env.context.get('active_ids', [])
        enable_backdate_inv=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_backdate_inv")
        enable_remark_inv=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_remark_inv")
        inv_remark_inv=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.inv_remark_inv")
        res.update({
                'enable_backdate_inv': enable_backdate_inv,
                'enable_remark_inv': enable_remark_inv,
                'inv_remark_inv':inv_remark_inv,
        })
        return res  



    def stock_backdate_order_wizard(self):
        active_ids = self.env.context.get('active_ids')
        return {
            'name': 'Assign Backdate',
            'res_model': 'mass.assign.backdate.stock.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('bi_all_in_one_stock_backdate.wizard_mass_assign_backdate_stock').id,
            'context': {
                'default_stock_order_ids': [(6, 0, active_ids)],
            },
            'target': 'new',
            'type': 'ir.actions.act_window'
        }
    
    def on_click_confirm_stock(self):
        if self.stock_date.date() >= datetime.now().date():
            raise UserError(_('Please Enter Correct Back Date'))
        for stock_order in self.stock_order_ids:
            stock_order.write({
              'scheduled_date' : self.stock_date,
              # 'date_planned' : self.purchase_date,
              'date_done' : self.stock_date,
              'remarks' : self.remarks,
        })

        if hasattr(stock_order, 'purchase_id') and stock_order.purchase_id:

            for picking in stock_order.purchase_id.picking_ids:
                picking.write({
                    'remarks': self.remarks,
                    'scheduled_date': self.stock_date,
                })

                for move in picking.move_ids_without_package:

                    move.write({
                        'move_remark': self.remarks,
                        'date': self.stock_date,
                    })

                    journal_entries = move.account_move_ids
                    if journal_entries:
                        journal_entries.button_draft()

                        journal_entries.write({
                            'name': "",
                            'date': self.stock_date,
                            'remarks': self.remarks
                        })
                        journal_entries.action_post()
