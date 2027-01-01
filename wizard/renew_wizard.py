from datetime import timedelta

from odoo import api, fields, models
from dateutil.relativedelta import relativedelta


class Renew(models.TransientModel):
    _name = 'dev.software.renew.wizard'
    _description = 'Renew Wizard'

    licence_id = fields.Many2one('dev.software.licence', string='Licence', required=True)
    months = fields.Integer(string='Months', required=True, default=12)
    new_expiry_date = fields.Date(string='New Expiry Date', compute='_compute_new_expiry_date')
    ammount = fields.Integer(string='Ammount',required=True)


    # Compute the new expiry date based on the current license's expiry date and the number of months to renew
    def _new_period_start(self, lic):
        today = fields.Date.today()
        if lic.expiry_date and lic.expiry_date >= today:
            return lic.expiry_date + timedelta(days=1)
        return today

    @api.depends('licence_id', 'months')
    def _compute_new_expiry_date(self):
        for rec in self:
            if rec.licence_id and rec.months:
                start = self._new_period_start(rec.licence_id)
                rec.new_expiry_date = start + relativedelta(months=rec.months) - relativedelta(days=1)
            else:
                rec.new_expiry_date = False
                
    # Action to confirm the renewal, create a new renewal record, and update the license's start date, duration, and state
    def action_confirm(self):
        self.ensure_one()
        lic = self.licence_id
        start = self._new_period_start(lic)

        #create invoice when 
        self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.licence_id.partner_id.id,
            'invoice_date': fields.Date.today(),
            'license_id': lic.id,
            'invoice_line_ids': [(0, 0, {
            'name': 'Licence renewal: %s (%s months)' % (self.licence_id.reference, self.months),
            'quantity': 1,
            'price_unit': self.ammount, 
            })],
        })

        self.env['dev.software.renewal'].create({
            'license_id': lic.id,
            'renewal_date': start,
            'months': self.months,
        })
        lic.with_context(renewal=True).write({
            'start_date': start,
            'duration_months': self.months,
            'state': 'active',
        })
        return {'type': 'ir.actions.act_window_close'}
