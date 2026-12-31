from odoo import fields, models, api

class Installation(models.Model):
    _name = 'dev.software.installation'
    _description = 'Software Installation'
    _rec_name = 'name'

    license_id = fields.Many2one('dev.software.licence', string="License", ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string="Customer", related='license_id.partner_id', store=True, readonly=True)
    name = fields.Char(string="Installation Name", required=True)
    version_id = fields.Many2one('dev.software.version',related='license_id.version_id', string="Version")
    seats_used = fields.Integer(string="Seats Used", required=True, default=1)
    install_date = fields.Date(string="Installation Date", required=True, default=fields.Date.today)
    status = fields.Selection([
        ('active', 'Active'),
        ('removed', 'Removed'),
    ], string="Status", default='active')