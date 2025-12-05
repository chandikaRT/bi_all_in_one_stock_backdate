# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.tools import float_is_zero, float_compare, DEFAULT_SERVER_DATETIME_FORMAT


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"
    _description = "Res config Settings"

    enable_backdate_inv = fields.Boolean(string='Enable Backdate For Stock Order', default=False)
    enable_remark_inv = fields.Boolean(string='Enable Remark For Stock Order ', default=False)
    inv_remark_inv = fields.Boolean(string='Remark Mandatory For Stock Order', default=False)

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        enable_backdate_inv = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.enable_backdate_inv")
        enable_remark_inv = self.env["ir.config_parameter"].sudo().get_param(
            "bi_all_in_one_stock_backdate.enable_remark_inv")
        inv_remark_inv = self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.inv_remark_inv")

        res.update(
            enable_backdate_inv=enable_backdate_inv,
            enable_remark_inv=enable_remark_inv,
            inv_remark_inv=inv_remark_inv,

        )
        return res

    def set_values(self):
        res = super(ResConfigSettings, self).set_values()
        config_env = self.env['ir.config_parameter'].sudo()
        config_env.set_param("bi_all_in_one_stock_backdate.enable_backdate_inv", self.enable_backdate_inv)
        config_env.set_param("bi_all_in_one_stock_backdate.enable_remark_inv", self.enable_remark_inv)
        config_env.set_param("bi_all_in_one_stock_backdate.inv_remark_inv", self.inv_remark_inv)
