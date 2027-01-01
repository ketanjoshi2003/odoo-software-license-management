from odoo import models, fields, api
from dateutil.relativedelta import relativedelta

class Renewal(models.Model):
    _name = 'dev.software.renewal'
    _description = 'Software Renewal'
    _rec_name='license_id'

    license_id = fields.Many2one('dev.software.licence', string="License", required=True, ondelete="cascade")
    partner_id = fields.Many2one('res.partner', string="Customer", related='license_id.partner_id', store=True, readonly=True)
    renewal_date = fields.Date(string="Renewal Date", required=True, default=fields.Date.today)
    months = fields.Integer(string="Duration (in months)", required=True)
    old_expiry_date = fields.Date(string="Old Expiry Date", store=True, readonly=True)
    new_expiry_date = fields.Date(string="New Expiry Date", compute="_compute_new_expiry_date", store=True, readonly=True)

    # Compute the new expiry date based on the renewal date and the number of months
    @api.depends('renewal_date', 'months')
    def _compute_new_expiry_date(self):
        for rec in self:
            if rec.renewal_date and rec.months:
                rec.new_expiry_date = (rec.renewal_date + relativedelta(months=rec.months) - relativedelta(days=1))
            else:
                rec.new_expiry_date = False

    # Override create method to set old_expiry_date based on the current license's expiry date
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('old_expiry_date') and vals.get('license_id'):
                lic = self.env['dev.software.licence'].browse(vals['license_id'])
                vals['old_expiry_date'] = lic.expiry_date
        return super().create(vals_list)