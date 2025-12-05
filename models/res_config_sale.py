# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.tools import float_is_zero, float_compare, DEFAULT_SERVER_DATETIME_FORMAT


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"
    _description = "Res config Settings"

    enable_backdate_sale = fields.Boolean(string='Enable Backdate For Sale Order', default=False)
    enable_remark_sale = fields.Boolean(string='Enable Remark For Sale Order ', default=False)
    inv_remark_sale = fields.Boolean(string='Remark Mandatory For Sale Order', default=False)
    enable_payment_sale = fields.Boolean(string='Invoice has same Sale Order Backdate', default=False)
    # payment_remark_sale=fields.Boolean(string='Enable Remark For Sale Order ',default=False)
    pay_remark_sale = fields.Boolean(string='Delivery Order Has Same Sale Order Backdate', default=False)

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        enable_backdate_sale = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.enable_backdate_sale")
        enable_remark_sale = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.enable_remark_sale")
        inv_remark_sale = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.inv_remark_sale")
        enable_payment_sale = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.enable_payment_sale")
        # payment_remark_sale = self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.payment_remark_sale")
        pay_remark_sale = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.pay_remark_sale")
        res.update(
            enable_backdate_sale=enable_backdate_sale,
            enable_remark_sale=enable_remark_sale,
            inv_remark_sale=inv_remark_sale,
            enable_payment_sale=enable_payment_sale,
            # payment_remark_sale = payment_remark_sale,
            pay_remark_sale=pay_remark_sale,
        )
        return res

    def set_values(self):
        res = super(ResConfigSettings, self).set_values()
        config_env = self.env['ir.config_parameter'].sudo()
        config_env.set_param("bi_all_in_one_stock_backdate.enable_backdate_sale", self.enable_backdate_sale)
        config_env.set_param("bi_all_in_one_stock_backdate.enable_remark_sale", self.enable_remark_sale)
        config_env.set_param("bi_all_in_one_stock_backdate.inv_remark_sale", self.inv_remark_sale)
        config_env.set_param("bi_all_in_one_stock_backdate.enable_payment_sale", self.enable_payment_sale)
        #   config_env.set_param("bi_all_in_one_stock_backdate.payment_remark_sale",self.payment_remark_sale)
        config_env.set_param("bi_all_in_one_stock_backdate.pay_remark_sale", self.pay_remark_sale)
