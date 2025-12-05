# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields , models , api , _
from ast import literal_eval
from odoo.exceptions import ValidationError
from odoo.tools import float_is_zero, float_compare, DEFAULT_SERVER_DATETIME_FORMAT

class ResConfigSettings(models.TransientModel):
	_inherit = "res.config.settings"
	_description="Res config Settings"

	enable_backdate_mrp=fields.Boolean(string='Enable Backdate For MRP Order',default=False)
	enable_remark_mrp=fields.Boolean(string='Enable Remark For MRP Order ',default=False)
	# enable_remark_mrps=fields.Boolean(string='Enable Remark For MRP Order ',default=False)
	inv_remark_mrp=fields.Boolean(string='Remark Mandatory For MRP Order',default=False)
	

	@api.model
	def get_values(self):
		res = super(ResConfigSettings, self).get_values()
		enable_backdate_mrp = self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_backdate_mrp")
		enable_remark_mrp = self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.enable_remark_mrp")
		inv_remark_mrp = self.env["ir.config_parameter"].sudo().get_param("bi_all_in_one_stock_backdate.inv_remark_mrp")
		
		res.update(
			enable_backdate_mrp=enable_backdate_mrp,
			enable_remark_mrp=enable_remark_mrp,
			inv_remark_mrp =inv_remark_mrp,
			
		)
		return res

	def set_values(self):
		res = super(ResConfigSettings, self).set_values()
		config_env=self.env['ir.config_parameter'].sudo()
		config_env.set_param("bi_all_in_one_stock_backdate.enable_backdate_mrp", self.enable_backdate_mrp)
		config_env.set_param("bi_all_in_one_stock_backdate.enable_remark_mrp", self.enable_remark_mrp)
		config_env.set_param("bi_all_in_one_stock_backdate.inv_remark_mrp", self.inv_remark_mrp)
