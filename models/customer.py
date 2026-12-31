from odoo import api, fields, models


class Customer(models.Model):
    _inherit = 'res.partner'

    license_ids = fields.One2many('dev.software.licence', 'partner_id', string="Licenses")
    license_count = fields.Integer(string="License Count", compute="_compute_license_count")
    
    # Compute the number of licenses related to this customer
    @api.depends('license_ids')
    def _compute_license_count(self):
        for partner in self:
            partner.license_count = len(partner.license_ids)
    
    # Open the licenses related to this customer
    def action_view_licenses(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Licenses',
            'res_model': 'dev.software.licence',
            'view_mode': 'list,form',
            'domain': [('partner_id', '=', self.id)],
            'context': {'default_partner_id': self.id},
        }