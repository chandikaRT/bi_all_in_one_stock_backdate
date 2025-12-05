# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import datetime
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero


class InheritStockQuant(models.Model):
    _inherit = 'stock.quant'

    def action_apply_inventory(self):
        for order in self:
            if self.env.user.has_group('bi_all_in_one_stock_backdate.group_stock_inv_backdate'):
                if self.env.user.has_group('bi_all_in_one_stock_backdate.group_backdate_administrator'):
                    if order._context.get('Skip') != True and order._context.get('backdate') != True:
                        return {
                            'name': 'Inventoy Adjustments Process Backdate and Remarks',
                            'view_type': 'form',
                            'view_mode': 'form',
                            'res_model': 'wizard.inventory.order.backdate',
                            'type': 'ir.actions.act_window',
                            'target': 'new',
                            'res_id': False,
                            'context': {
                                'quant_ids': self.ids,
                            }
                        }
                    else:
                        return super().action_apply_inventory()
                else:
                    raise UserError(
                        _('You do not have permission to backdate stock transfers. Please contact your administrator.'))
            else:
                return super().action_apply_inventory()

    def _apply_inventory(self):
        move_vals = []
        if not self.user_has_groups('stock.group_stock_manager'):
            raise UserError(_('Only a stock manager can validate an inventory adjustment.'))
        for quant in self:
            # Create and validate a move so that the quant matches its `inventory_quantity`.
            if float_compare(quant.inventory_diff_quantity, 0, precision_rounding=quant.product_uom_id.rounding) > 0:
                move_vals.append(
                    quant._get_inventory_move_values(quant.inventory_diff_quantity,
                                                     quant.product_id.with_company(
                                                         quant.company_id).property_stock_inventory,
                                                     quant.location_id, package_dest_id=quant.package_id))
            else:
                move_vals.append(
                    quant._get_inventory_move_values(-quant.inventory_diff_quantity,
                                                     quant.location_id,
                                                     quant.product_id.with_company(
                                                         quant.company_id).property_stock_inventory,
                                                     package_id=quant.package_id))
        moves = self.env['stock.move'].with_context(inventory_mode=False).create(move_vals)
        moves.update({'quant_id': quant.id})
        moves._action_done()
        self.location_id.write({'last_inventory_date': fields.Date.today()})
        date_by_location = {loc: loc._get_next_inventory_date() for loc in self.mapped('location_id')}
        for quant in self:
            quant.inventory_date = date_by_location[quant.location_id]
        self.action_clear_inventory_quantity()

    def stock_backdate_order_wizard(self):
        return {
            'name': 'Inventory Adjustments Process Backdate and Remarks',
            'view_mode': 'form',
            'res_model': 'wizard.inventory.order.backdate',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'quant_ids': self.ids,
            }
        }
