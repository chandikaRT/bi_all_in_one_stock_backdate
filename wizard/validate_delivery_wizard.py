# -*- coding : utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
import odoo.addons.decimal_precision as dp
from odoo.tools.float_utils import float_compare, float_is_zero, float_round
from odoo.exceptions import UserError
from datetime import datetime, timedelta
from odoo.tools.misc import clean_context, OrderedSet, groupby

class RemarkSoldItem(models.TransientModel):
    _name = "change.module"
    _description = "Change Info"

    transfer_date = fields.Datetime(string="Transfer Date")
    remark = fields.Char(string="Remarks")

    def action_apply(self):
        if not self.env.user.has_group('bi_all_in_one_stock_backdate.group_backdate_administrator'):
            raise UserError(
                _('You do not have permission to backdate stock transfers. Please contact your administrator.'))

        # Fetch the pickings from active model
        # ====== VALIDATION FOR MULTI-STEP OPERATIONS ======
        # Check if this is a subsequent picking in a multi-step operation that should use same backdate
        picking_ids = False
        active_model = self._context.get('active_model')
        if active_model == 'sale.order':
            order_ids = self.env['sale.order'].browse(self._context.get('active_ids'))
            picking_list = [sale_id.picking_ids.ids for sale_id in order_ids][0]
            picking_ids = self.env['stock.picking'].browse(picking_list)
            picking_ids = picking_ids.sorted(lambda p: p.id)
            for order in order_ids:
                if order.warehouse_id:
                    delivery_steps = order.warehouse_id.delivery_steps
                    if delivery_steps in ['pick_pack_ship', 'pick_ship']:
                        all_pickings = order.picking_ids.sorted(lambda p: p.id)
                        backdated_picking = all_pickings.filtered(lambda p: p.is_backdated and p.state == 'done')
                        if backdated_picking:
                            existing_backdate = backdated_picking[0].date_done
                            if existing_backdate and existing_backdate.date() != self.transfer_date.date():
                                raise UserError(_(
                                    'Backdate cannot be different for 2-step and 3-step pickings. '
                                    'Previous picking was backdated to %s. Please use the same date.'
                                ) % existing_backdate.strftime('%Y-%m-%d'))

        elif active_model == 'purchase.order':
            order_ids = self.env['purchase.order'].browse(self._context.get('active_ids'))
            picking_list = [purchase_id.picking_ids.ids for purchase_id in order_ids][0]
            picking_ids = self.env['stock.picking'].browse(picking_list)
            picking_ids = picking_ids.sorted(lambda p: p.id)
            for order in order_ids:
                if order.picking_type_id.warehouse_id:
                    reception_steps = order.picking_type_id.warehouse_id.reception_steps
                    if reception_steps in ['two_steps', 'three_steps']:
                        all_pickings = order.picking_ids.sorted(lambda p: p.id)
                        backdated_picking = all_pickings.filtered(lambda p: p.is_backdated and p.state == 'done')
                        if backdated_picking:
                            existing_backdate = backdated_picking[0].date_done
                            if existing_backdate and existing_backdate.date() != self.transfer_date.date():
                                raise UserError(_(
                                    'Backdate cannot be different for 2-step and 3-step pickings. '
                                    'Previous picking was backdated to %s. Please use the same date.'
                                ) % existing_backdate.strftime('%Y-%m-%d'))

        elif active_model == 'mrp.production':
            order_ids = self.env['mrp.production'].browse(self._context.get('active_ids'))
            picking_list = [mrp_id.picking_ids.ids for mrp_id in order_ids][0]
            picking_ids = self.env['stock.picking'].browse(picking_list)
            picking_ids = picking_ids.sorted(lambda p: p.id)
            for order in order_ids:
                if order.warehouse_id:
                    production_steps = order.warehouse_id.manufacture_steps
                    if production_steps == 'pbm_sam':
                        all_pickings = order.picking_ids.sorted(lambda p: p.id)
                        backdated_picking = all_pickings.filtered(lambda p: p.is_backdated and p.state == 'done')
                        if backdated_picking:
                            existing_backdate = backdated_picking[0].date_done
                            if existing_backdate and existing_backdate.date() != self.transfer_date.date():
                                raise UserError(_(
                                    'Backdate cannot be different for 3-step pickings. '
                                    'Previous picking was backdated to %s. Please use the same date.'
                                ) % existing_backdate.strftime('%Y-%m-%d'))

        elif active_model == 'stock.picking':
            picking_ids = self.env['stock.picking'].browse(self._context.get('active_ids'))
            if self.env.context.get('is_return'):
                picking_ids = self.env['stock.picking'].browse(self._context.get('current_active_id'))

        elif active_model == 'stock.picking.type':
            picking_type_id = self.env['stock.picking.type'].browse(self._context.get('active_id'))
            picking_ids = self.env['stock.picking'].search([('picking_type_id','=', picking_type_id.id),
                                                            ('state','!=','cancel')], order='id desc', limit=1)

        if picking_ids:
            picking_ids._check_company()
            ctx = dict(self.env.context)
            ctx.pop('default_immediate_transfer', None)
            self = self.with_context(ctx)

            pickings_without_moves = self.env['stock.picking'].browse()
            pickings_without_quantities = OrderedSet()
            pickings_without_lots = self.env['stock.picking'].browse()
            products_without_lots = self.env['product.product']

            # Check if we're dealing with 2-step or 3-step operations
            is_multi_step_operation = False
            current_picking = None

            # Determine if this is a multi-step operation and find current picking
            if active_model == 'sale.order':
                # Check delivery steps for sales orders
                for picking in picking_ids:
                    if picking.sale_id and picking.sale_id.warehouse_id:
                        delivery_steps = picking.sale_id.warehouse_id.delivery_steps
                        if delivery_steps in ['pick_pack_ship', 'pick_ship']:
                            is_multi_step_operation = True
                            # Find the first picking that's ready to be processed
                            if picking.state in ['confirmed', 'assigned']:
                                current_picking = picking
                                break
                        break

            elif active_model == 'purchase.order':
                # Check reception steps for purchase orders
                for picking in picking_ids:
                    if picking.purchase_id and picking.purchase_id.picking_type_id.warehouse_id:
                        reception_steps = picking.purchase_id.picking_type_id.warehouse_id.reception_steps
                        if reception_steps in ['two_steps', 'three_steps']:
                            is_multi_step_operation = True
                            # Find the first picking that's ready to be processed
                            if picking.state in ['confirmed', 'assigned']:
                                current_picking = picking
                                break
                        break

            elif active_model == 'mrp.production':
                # Check production steps for mrp production
                order_ids = self.env['mrp.production'].browse(self._context.get('active_ids'))
                for order in order_ids:
                    if order.warehouse_id:
                        production_steps = order.warehouse_id.manufacture_steps
                        if production_steps == 'pbm_sam':
                            for picking in picking_ids:
                                is_multi_step_operation = True
                                # Find the first picking that's ready to be processed
                                if picking.state in ['confirmed', 'assigned']:
                                    current_picking = picking
                                    break

            # If it's a multi-step operation, process only the current picking
            if is_multi_step_operation and current_picking:
                picking_ids_to_process = current_picking
            else:
                # For single-step operations, process all pickings as before
                picking_ids_to_process = picking_ids

            for picking in picking_ids_to_process.filtered(lambda x: x.state not in ('cancel')):
                if picking.sale_id : 
                    if picking.sale_id.date_order >= self.transfer_date:
                        raise UserError(_('You cannot force change the shipment date to a date backdated to the sale order. Please select a date after the Scheduled Sales order date.')) 

                if picking.purchase_id :
                    if picking.purchase_id.date_approve >= self.transfer_date:
                        raise UserError(_('You cannot force change the shipment date to a date backdated to the Purchase Order. Please select a date after the Scheduled Purchase Order date.'))

                if active_model == 'mrp.production':
                    mrp_production = self.env['mrp.production'].search([
                        ('id', '=', self._context.get('active_id', False)),
                    ], limit=1)
                    if mrp_production and picking.id in mrp_production.picking_ids.ids:
                        manufacturing_step = mrp_production.warehouse_id.manufacture_steps
                        if mrp_production and mrp_production.date_start >= self.transfer_date:
                            raise UserError(_('You cannot force change the shipment date to a date backdated to the Manufacturing Order. Please select a date after the Scheduled Manufacturing Order date.'))


                # Update stock moves and move lines
                for data in picking.move_ids_without_package:
                    data.write({'date': self.transfer_date, 'move_remark': self.remark, 'move_date': self.transfer_date})
                    
                    # Update valuation layers
                    for value in data.stock_valuation_layer_ids:
                        self.env.cr.execute("""UPDATE stock_valuation_layer SET create_date=%s,product_id=%s,stock_move_id=%s,company_id=%s WHERE id=%s""" ,(self.transfer_date,value.product_id.id,value.stock_move_id.id,value.company_id.id,value.id))
                    
                    # Update move lines
                    for line in data.mapped('move_line_ids'):
                        line.write({'date': self.transfer_date or fields.Datetime.now(),'line_remark':self.remark})
                    
                    # Handle accounting moves for non-real-time valuation
                    for category in data.product_id.categ_id:
                        if category.property_valuation != 'real_time':
                            custom_accountmove = self.env['account.move'].create({'date':self.transfer_date,
                                                                                'remarks':self.remark,
                                                                                'journal_id':data.product_id.categ_id.property_stock_journal.id,
                                                                                'ref':data.location_id.name,
                                                                                'stock_move_id':data.id})

                picking.is_backdated = True

            for transfer in picking_ids_to_process.filtered(lambda x: x.state not in ('done', 'cancel')):
                if not transfer.move_ids_without_package and not transfer.move_line_ids:
                    pickings_without_moves |= transfer

                for stock_move in transfer.move_ids_without_package:
                    for account_move in stock_move.account_move_ids:
                        self.env.cr.execute(
                            "UPDATE account_move SET date = %s, remarks= %s WHERE id = %s",
                            [self.transfer_date, self.remark, account_move.id]
                        )

                for stock_move_line in transfer.move_line_ids:
                    self.env.cr.execute(
                        "UPDATE stock_move_line SET date = %s, line_remark = %s WHERE id = %s",
                        [self.transfer_date, self.remark, stock_move_line.id]
                    )

                transfer.message_subscribe([self.env.user.partner_id.id])
                picking_type = transfer.picking_type_id
                precision_digits = self.env['decimal.precision'].precision_get('Product Unit of Measure')
                no_quantities_done = all(float_is_zero(move_line.quantity, precision_digits=precision_digits) for move_line in transfer.move_line_ids)
                no_reserved_quantities = all(float_is_zero(move_line.product_packaging_qty, precision_rounding=move_line.product_uom_id.rounding) for move_line in transfer.move_line_ids)
                if no_reserved_quantities and no_quantities_done:
                    pickings_without_quantities |= picking.ids
                if picking_type.use_create_lots or picking_type.use_existing_lots:
                    lines_to_check = transfer.move_line_ids
                    if not no_quantities_done:
                        lines_to_check = lines_to_check.filtered(lambda line: float_compare(line.quantity, 0, precision_rounding=line.product_uom_id.rounding))
                        for line in lines_to_check:
                            product = line.product_id
                            if product and product.tracking != 'none':
                                if not line.lot_name and not line.lot_id:
                                    products_without_lots |= product

                transfer.is_backdated = True
                if not transfer._should_show_transfers():
                    if pickings_without_moves:
                        raise UserError(_('Please add some items to move.'))
                    if pickings_without_quantities:
                        raise UserError(transfer._get_without_quantities_error_message())
                    if pickings_without_lots:
                        raise UserError(_('You need to supply a Lot/Serial number for products %s.') % ', '.join(products_without_lots.mapped('display_name')))         

                else:
                    message = ""
                    if pickings_without_moves:
                        message += _('Transfers %s: Please add some items to move.') % ', '.join(pickings_without_moves.mapped('name'))
                    if pickings_without_quantities:
                        message += _('\n\nTransfers %s: You cannot validate these transfers if no quantities are reserved nor done. To force these transfers, switch in edit more and encode the done quantities.') % ', '.join(pickings_without_quantities.mapped('name'))
                    if pickings_without_lots:
                        message += _('\n\nTransfers %s: You need to supply a Lot/Serial number for products %s.') % (', '.join(pickings_without_lots.mapped('name')), ', '.join(products_without_lots.mapped('display_name')))
                    if message:
                        raise UserError(message.lstrip())     

                if not self.env.context.get('button_validate_picking_ids'):
                    transfer = transfer.with_context(button_validate_picking_ids=transfer.ids)
                res = transfer._pre_action_done_hook()
                if res is not True:
                    context = res.get('context', {})
                    if context:
                        new_context = dict(context)
                        new_context.update({
                            'back_date': self.transfer_date,
                        })
                        res = dict(res)
                        res['context'] = new_context
                    return res   

                if self.env.context.get('picking_ids_not_to_backorder'):
                    pickings_not_to_backorder = transfer.browse(self.env.context['picking_ids_not_to_backorder'])
                    pickings_to_backorder = transfer - pickings_not_to_backorder
                else:
                    pickings_not_to_backorder = transfer
                    pickings_to_backorder = transfer
                    pickings_not_to_backorder.with_context(Skip=False,cancel_backorder=True,back_date=self.transfer_date)._action_done()
                    pickings_to_backorder.with_context(Skip=False,cancel_backorder=False,back_date=self.transfer_date)._action_done()
                    if pickings_not_to_backorder.date_done != self.transfer_date:
                        pickings_not_to_backorder.date_done = self.transfer_date
                    if pickings_to_backorder.date_done != self.transfer_date:
                        pickings_to_backorder.date_done = self.transfer_date
        return True

    def skip_backdate(self):
        active_model = self._context.get('active_model')
        picking_ids = False
        if active_model == 'sale.order':
            sale_order_ids = self.env['sale.order'].browse(self._context.get('active_ids'))
            picking_list = [sale_id.picking_ids.ids for sale_id in sale_order_ids][0]
            picking_ids = self.env['stock.picking'].browse(picking_list)
            picking_ids = picking_ids.sorted(lambda p: p.id)

        elif active_model == 'purchase.order':
            purchase_order_ids = self.env['purchase.order'].browse(self._context.get('active_ids'))
            picking_list = [purchase_id.picking_ids.ids for purchase_id in purchase_order_ids][0]
            picking_ids = self.env['stock.picking'].browse(picking_list)
            picking_ids = picking_ids.sorted(lambda p: p.id)

        elif active_model == 'mrp.production':
            mrp_ids = self.env['mrp.production'].browse(self._context.get('active_ids'))
            picking_list = [mrp_id.picking_ids.ids for mrp_id in mrp_ids][0]
            picking_ids = self.env['stock.picking'].browse(picking_list)
            picking_ids = picking_ids.sorted(lambda p: p.id)

        elif active_model == 'stock.picking':
            picking_ids = self.env['stock.picking'].browse(self._context.get('active_ids'))

        elif active_model == 'stock.picking.type':
            picking_type_id = self.env['stock.picking.type'].browse(self._context.get('active_id'))
            picking_ids = self.env['stock.picking'].search([('picking_type_id','=', picking_type_id.id),
                                        ('state','!=','cancel')], order='id desc', limit=1)
        if picking_ids:
            picking_ids._check_company()
            # Check if we're dealing with 2-step or 3-step operations
            is_multi_step_operation = False
            current_picking = None

            # Determine if this is a multi-step operation and find current picking
            if active_model == 'sale.order':
                # Check delivery steps for sales orders
                for picking in picking_ids:
                    if picking.sale_id and picking.sale_id.warehouse_id:
                        delivery_steps = picking.sale_id.warehouse_id.delivery_steps
                        if delivery_steps in ['pick_pack_ship', 'pick_ship']:
                            is_multi_step_operation = True
                            # Find the first picking that's ready to be processed
                            if picking.state in ['confirmed', 'assigned']:
                                current_picking = picking
                                break
                        break

            elif active_model == 'purchase.order':
                # Check reception steps for purchase orders
                for picking in picking_ids:
                    if picking.purchase_id and picking.purchase_id.picking_type_id.warehouse_id:
                        reception_steps = picking.purchase_id.picking_type_id.warehouse_id.reception_steps
                        if reception_steps in ['two_steps', 'three_steps']:
                            is_multi_step_operation = True
                            # Find the first picking that's ready to be processed
                            if picking.state in ['confirmed', 'assigned']:
                                current_picking = picking
                                break
                        break

            elif active_model == 'mrp.production':
                # Check production steps for mrp production
                order_ids = self.env['mrp.production'].browse(self._context.get('active_ids'))
                for order in order_ids:
                    if order.warehouse_id:
                        production_steps = order.warehouse_id.manufacture_steps
                        if production_steps == 'pbm_sam':
                            for picking in picking_ids:
                                is_multi_step_operation = True
                                # Find the first picking that's ready to be processed
                                if picking.state in ['confirmed', 'assigned']:
                                    current_picking = picking
                                    break

            # If it's a multi-step operation, process only the current picking
            if is_multi_step_operation and current_picking:
                picking_ids_to_process = current_picking
            else:
                # For single-step operations, process all pickings as before
                picking_ids_to_process = picking_ids

            if not self.env.context.get('button_validate_picking_ids'):
                transfer = picking_ids_to_process.with_context(button_validate_picking_ids=picking_ids_to_process.ids)
            res = picking_ids_to_process._pre_action_done_hook()
            if res is not True:
                return res
            for picking in picking_ids_to_process:
                picking.with_context(cancel_backorder=True)._action_done()
                picking.filtered(lambda p: p.state != 'done').write({'state': 'done'})
