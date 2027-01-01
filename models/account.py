from odoo import models,fields,api

class Account(models.Model):
    _inherit='account.move'
    _description='Account'

    license_id = fields.Many2one('dev.software.licence',string='License',readonly=True)
    