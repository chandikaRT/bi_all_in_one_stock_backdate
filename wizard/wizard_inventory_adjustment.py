# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime,date, timedelta
from odoo.tools.float_utils import float_compare, float_is_zero
from odoo.http import request

class WizardInventoryAdjustment(models.TransientModel):
    _name = 'wizard.inventory.order.backdate'
    _description="Wizard inventory Order Backdate"

    inventory_adjustment_backdate = fields.Datetime('Backdate ')
    inventory_adjustment_remarks = fields.Char('Remarks ')


    def inventory_order_confirm(self):
        if not self.env.user.has_group('bi_all_in_one_stock_backdate.group_backdate_administrator'):
            raise UserError(
                _('You do not have permission to backdate stock transfers. Please contact your administrator.'))

        if self.inventory_adjustment_backdate.date() > datetime.now().date():
            raise UserError(_('Please Enter Correct Back Date'))
        custom_stock_quant_ids = self.env['stock.quant'].browse(self._context.get('quant_ids'))
        for order in custom_stock_quant_ids:
            if order.inventory_quantity_set:
                order.with_context(backdate=True).action_apply_inventory()
                move_id = self.env['stock.move'].search([('quant_id','=',order.id)], order='id desc', limit=1)
                if move_id:
                    move_id.write({'date': self.inventory_adjustment_backdate, 'move_remark': self.inventory_adjustment_remarks, 'move_date': self.inventory_adjustment_backdate})
                    for line in move_id.mapped('move_line_ids'):
                        line.write({'date': self.inventory_adjustment_backdate or fields.Datetime.now(),'line_remark':self.inventory_adjustment_remarks})
                    for account_move in move_id.account_move_ids:
                        if account_move.date != self.inventory_adjustment_backdate:
                            account_move.write({
                                'date': self.inventory_adjustment_backdate,
                                'remarks': self.inventory_adjustment_remarks,
                                'state': 'draft',
                                'name': False,

                            })

                        # self.env.cr.execute("""
                        #     UPDATE account_move
                        #     SET date = %s, remarks = %s
                        #     WHERE id = %s
                        # """, [self.inventory_adjustment_backdate, self.inventory_adjustment_remarks, account_move.id])
                        #
                        # self.env.cr.execute("""
                        #     UPDATE account_move_line
                        #     SET date = %s
                        #     WHERE move_id = %s
                        # """, [self.inventory_adjustment_backdate, account_move.id])

                    for value in move_id.stock_valuation_layer_ids:
                        self.env.cr.execute("""UPDATE stock_valuation_layer SET create_date=%s,product_id=%s,stock_move_id=%s,company_id=%s WHERE id=%s""" ,(move_id.move_date or fields.Datetime.now(),value.product_id.id,value.stock_move_id.id,value.company_id.id,value.id))

        return True

    def inv_skip_backdate(self):
        custom_stock_quant_ids = self.env['stock.quant'].browse(self._context.get('quant_ids'))
        for order in custom_stock_quant_ids:
            order.with_context(Skip=True).action_apply_inventory()

        return True