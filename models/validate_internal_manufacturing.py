# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from lxml import etree



class StockMoveUpdate(models.Model):
    _inherit = 'stock.move'

    move_date = fields.Date(string="Date")
    move_remark = fields.Char(string="Remarks")


class StockMoveLineInherit(models.Model):
    _inherit = 'stock.move.line'

    line_remark = fields.Char(string="Remark")


class ManufacturingInherit(models.Model):
    _inherit = 'mrp.production'

    line_remark = fields.Char(string="Remark")

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        res = super().get_view(view_id=view_id, view_type=view_type, **options)
        if view_type == 'form':
            doc = etree.XML(res['arch'])
            for button in doc.xpath("//button[@name='button_mark_done']"):
                button.set('name', 'action_confirm_inherit')
            res['arch'] = etree.tostring(doc, encoding='unicode')
        return res

    def action_confirm_inherit(self):
        if self.env.user.has_group('bi_all_in_one_stock_backdate.group_backdate_administrator'):
            for order in self:
                return {
                        'name':'Process Backdate and Remarks',
                        'view_type': 'form',
                        'view_mode': 'form',
                        'res_model': 'wizard.validate.manufacturing.transfer',
                        'type': 'ir.actions.act_window',
                        'target': 'new',
                        'res_id': False,
                        'context': {
                        'mrp_id': self.id,
                        }
                    }
        else:
            return super().button_mark_done()

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
