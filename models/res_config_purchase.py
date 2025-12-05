# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.tools import float_is_zero, float_compare, DEFAULT_SERVER_DATETIME_FORMAT


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"
    _description = "Res config Settings"

    enable_backdate_purchase = fields.Boolean(string='Enable Backdate For Purchase Order', default=False)
    enable_remark_purchase = fields.Boolean(string='Enable Remark For Purchase Order ', default=False)
    inv_remark_purchase = fields.Boolean(string='Remark Mandatory For Purchase Order', default=False)
    enable_payment_purchase = fields.Boolean(string='Bill has same Purchase Order', default=False)
    pay_remark_purchase = fields.Boolean(string='Receipt  Has Same Purchase Order', default=False)

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        enable_backdate_purchase = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.enable_backdate_purchase")
        enable_remark_purchase = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.enable_remark_purchase")
        inv_remark_purchase = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.inv_remark_purchase")
        enable_payment_purchase = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.enable_payment_purchase")
        pay_remark_purchase = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.pay_remark_purchase")
        res.update(
            enable_backdate_purchase=enable_backdate_purchase,
            enable_remark_purchase=enable_remark_purchase,
            inv_remark_purchase=inv_remark_purchase,
            enable_payment_purchase=enable_payment_purchase,
            pay_remark_purchase=pay_remark_purchase,
        )
        return res

    def set_values(self):
        res = super(ResConfigSettings, self).set_values()
        config_env = self.env['ir.config_parameter'].sudo()
        config_env.set_param("bi_all_in_one_stock_backdate.enable_backdate_purchase", self.enable_backdate_purchase)
        config_env.set_param("bi_all_in_one_stock_backdate.enable_remark_purchase", self.enable_remark_purchase)
        config_env.set_param("bi_all_in_one_stock_backdate.inv_remark_purchase", self.inv_remark_purchase)
        config_env.set_param("bi_all_in_one_stock_backdate.enable_payment_purchase", self.enable_payment_purchase)
        config_env.set_param("bi_all_in_one_stock_backdate.pay_remark_purchase", self.pay_remark_purchase)
