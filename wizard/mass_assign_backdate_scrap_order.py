# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date, datetime
from odoo.exceptions import UserError, AccessError


class MassAssignBackdateScrap(models.Model):
    _name = 'mass.assign.backdate.scrap.wizard'
    _description = 'Mass Assign Backdate Stock'

    scrap_date = fields.Datetime(string="Scrap Date", required=True)
    remarks = fields.Text(string="Remarks")
    scrap_order_ids = fields.Many2many('stock.scrap')
    enable_backdate_scrap=fields.Boolean(string='Enable Backdate For Purchase Order',default=False)
    enable_remark_scrap=fields.Boolean(string='Enable Remark For Purchase Order ',default=False)
    inv_remark_scrap=fields.Boolean(string='Remark Mandatory For Purchase Order',default=False) 

    @api.model
    def default_get(self, fields_list):
        res = super(MassAssignBackdateScrap, self).default_get(fields_list)
        scrap_activate_ids = self.env.context.get('active_ids', [])
        enable_backdate_scrap=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_backdate_scrap")
        enable_remark_scrap=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_remark_scrap")
        inv_remark_scrap=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.inv_remark_scrap")
        if scrap_activate_ids:
            stock_orders = self.env['stock.scrap'].browse(scrap_activate_ids)
            res['scrap_order_ids'] = [(6, 0, stock_orders.ids)]
            res.update({
                'enable_backdate_scrap': enable_backdate_scrap,
                'enable_remark_scrap': enable_remark_scrap,
                'inv_remark_scrap':inv_remark_scrap,
        })
        return res



    def stock_backdate_order_wizard(self):
        active_ids = self.env.context.get('active_ids')
        return {
            'name': 'Assign Backdate',
            'res_model': 'mass.assign.backdate.scrap.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('bi_all_in_one_stock_backdate.wizard_mass_assign_backdate_stock_scrap').id,
            'context': {
                'default_scrap_order_ids': [(6, 0, active_ids)],
            },
            'target': 'new',
            'type': 'ir.actions.act_window'
        }
    
    def on_click_confirm_scrap_order(self):
        if self.scrap_date.date() >= datetime.now().date():
            raise UserError(_('Please Enter Correct Back Date'))

        for scrap_order in self.scrap_order_ids:
            scrap_order.sudo().write({
                'date_done': self.scrap_date,
                'move_remarks_scrap': self.remarks,
            })

            if scrap_order.move_ids:
                scrap_order.move_ids.sudo().write({
                    'move_remark': self.remarks,
                    'date': self.scrap_date,
                })

                move_ids = scrap_order.move_ids.ids

                if move_ids:
                    move_lines = self.env['stock.move.line'].sudo().search([('move_id', 'in', move_ids)])

                    for move_line in move_lines:
                        move_line.sudo().write({
                            'line_remark': self.remarks,
                            'date': self.scrap_date,
                        })

                move_id = scrap_order.move_ids
                for move in move_id:
                    journal_entries = move.account_move_ids
                    if journal_entries:
                        journal_entries.button_draft()

                        journal_entries.write({
                            'name': "",
                            'date': self.scrap_date,
                            'remarks': self.remarks
                        })

                        journal_entries.action_post()
        return True

