from odoo import fields, models, api

class Product(models.Model):
    _inherit = 'product.template'

    is_software = fields.Boolean(string="Software")
    software_code = fields.Char(string="Software Code")
    license_type = fields.Selection([
        ('user', 'User'),
        ('device', 'Device'),
        ('core', 'Core'),
    ], string="License Type",default='user')
    seats_per_unit = fields.Integer(string="Seats", default=1)
    duration_months = fields.Integer(string="Duration (in months)", default=12)
    licence_terms = fields.Html(string="License Terms")
    version_ids = fields.One2many('dev.software.version', 'product_tmpl_id', string="Version")
    license_count = fields.Integer(string="License Count", compute="_compute_license_count")

    # Compute the number of licenses related to this product
    @api.depends('version_ids')
    def _compute_license_count(self):
        for product in self:
            product.license_count = self.env['dev.software.licence'].search_count(
                [('version_id', 'in', product.version_ids.ids)]
            )

    # Open the licenses related to this product
    def action_open_licenses(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Licenses',
            'res_model': 'dev.software.licence',
            'view_mode': 'list,form',
            'domain': [('product_tmpl_id', '=', self.id)],
            'context': {'default_product_tmpl_id': self.id},
        }