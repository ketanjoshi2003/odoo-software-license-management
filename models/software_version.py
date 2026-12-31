from odoo import fields, models, api

class version(models.Model):
    _name = 'dev.software.version'
    _description = 'Software Version'
    _rec_name = 'name'
    
    name = fields.Char(string="Version Name", required=True)
    product_tmpl_id = fields.Many2one('product.template', string="Product", required=True,ondelete="cascade",domain="[('is_software', '=', True)]")
    release_date = fields.Date(string="Release Date")
    support_end_date = fields.Date(string="Support End Date")
    active = fields.Boolean(string="Active", default=True)  