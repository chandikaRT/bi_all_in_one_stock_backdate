# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date, datetime
from odoo.exceptions import UserError, AccessError


class MassAssignBackdateMrp(models.Model):
    _name = 'mass.assign.backdate.mrp.wizard'
    _description = 'Mass Assign Backdate MRP'

    mrp_date = fields.Datetime(string="MRP Date", required=True)
    remarks = fields.Text(string="Remarks")
    mrp_order_ids = fields.Many2many('mrp.production')
    enable_backdate_mrp=fields.Boolean(string='Enable Backdate For Purchase Order',default=False)
    enable_remark_mrp=fields.Boolean(string='Enable Remark For Purchase Order ',default=False)
    inv_remark_mrp=fields.Boolean(string='Remark Mandatory For Purchase Order',default=False) 

    @api.model
    def default_get(self, fields_list):
        res = super(MassAssignBackdateMrp, self).default_get(fields_list)
        mrp_order_ids = self.env.context.get('active_ids', [])
        enable_backdate_mrp=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_backdate_mrp")
        enable_remark_mrp=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_remark_mrp")
        inv_remark_mrp=self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.inv_remark_mrp")
        if mrp_order_ids:
            mrp_order_ids = self.env['mrp.production'].browse(mrp_order_ids)
            res['mrp_order_ids'] = [(6, 0, mrp_order_ids.ids)]
            res.update({
                'enable_backdate_mrp': enable_backdate_mrp,
                'enable_remark_mrp': enable_remark_mrp,
                'inv_remark_mrp':inv_remark_mrp,
        })
        return res



    def mrp_backdate_order_wizard(self):
        active_ids = self.env.context.get('active_ids')
        return {
            'name': 'Assign Backdate',
            'res_model': 'mass.assign.backdate.mrp.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('bi_all_in_one_stock_backdate.wizard_mass_assign_backdate_mrp').id,
            'context': {
                'default_mrp_order_ids': [(6, 0, active_ids)],
            },
            'target': 'new',
            'type': 'ir.actions.act_window'
        }

    def on_click_confirm_mrp_order(self):
        if self.mrp_date.date() >= datetime.now().date():
            raise UserError(_('Please Enter Correct Back Date'))
        for mrp_order in self.mrp_order_ids:
            mrp_order.write({
                'date_start': self.mrp_date,
                'date_finished': self.mrp_date,
                'line_remark': self.remarks,
            })
        stock_moves = self.env['stock.move'].search([
            '|',
            ('raw_material_production_id', '=', mrp_order.id),
            ('production_id', '=', mrp_order.id)
        ])
        for move in stock_moves:
            move.write({'move_remark': self.remarks,
                        'date': self.mrp_date,
                        })
        stock_move_line = stock_moves.move_line_ids
        for line in stock_move_line:
            line.write({
                'date': self.mrp_date
            })
        journal_entries = self.env['account.move'].search([
            ('ref', 'ilike', f"{mrp_order.name}%")
        ])
        if journal_entries:
            journal_entries.button_draft()

            journal_entries.write({
                'name': '/',
                'date': self.mrp_date,
                'remarks': self.remarks
            })
            journal_entries.action_post()
