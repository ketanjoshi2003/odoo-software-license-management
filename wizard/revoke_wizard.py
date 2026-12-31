from odoo import models, fields, api

class RevokeWizard(models.TransientModel):
    _name = 'dev.software.revoke.wizard'
    _description = 'Revoke Wizard'

    licence_id = fields.Many2one('dev.software.licence', string='Licence', required=True)
    reason = fields.Text(string='Revoke Reason', required=True)

    # Action to confirm the revocation and update the license's state to 'revoked'
    def action_confirm(self):
        self.ensure_one()
        lic = self.licence_id
        lic.write({
            'state': 'revoked',
            'revoke_reason': self.reason,
        })
        lic.installation_ids.write({
            'license_id': False
        })

        return {'type': 'ir.actions.act_window_close'}