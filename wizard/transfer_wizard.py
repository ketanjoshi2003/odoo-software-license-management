from odoo import models,fields,api
from odoo.exceptions import UserError

class Transfer(models.TransientModel):
    _name = 'dev.licence.transfer.wizard'
    _description = 'Transfer Wizard'


    licence_id = fields.Many2one('dev.software.licence',string='License',required=True) 
    partner_id = fields.Many2one('res.partner',string='New Customer',required=True)
    reason = fields.Text(string='Reason',required=True)

    @api.constrains('partner_id','licence_id')
    def _unique_customer(self):
        for rec in self:
            if rec.partner_id == rec.licence_id.partner_id:
                raise UserError("New Customer cant be same as previos one")
            
    
    def action_trasnfer(self):
        self.ensure_one()
        old_customer = self.licence_id.partner_id.name
        self.licence_id.with_context(transfer=True).write({
            'partner_id': self.partner_id

        })

        self.licence_id.message_post(body=(
        "Licence transferred: %s → %s. Reason: %s"
        % (old_customer, self.partner_id.name, self.reason)
        ))

        self.licence_id.installation_ids.write({'status': 'removed'})
        self.licence_id.write({
            'license_key':self.licence_id._generate_key() 
            })

        return {'type': 'ir.actions.act_window_close'}