from odoo import models,fields,api

class Sale(models.Model):
    _inherit = 'sale.order'
    _description = 'Sale'

    license_ids = fields.One2many('dev.software.licence','sale_order_id',string='Licenses')
    license_count = fields.Integer(string='License Count',compute='_count_license')

    @api.depends('license_ids')
    def _count_license(self):
        for rec in self:
            rec.license_count = len(rec.license_ids)
    
    # return action for smart button
    def action_view_licenses_sale(self):
        self.ensure_one()
        return{
            'type': 'ir.actions.act_window',
            'name': 'License',
            'res_model': 'dev.software.licence',
            'view_mode': 'list,form',
            'domain': [('sale_order_id','=',self.id )],
            'context': {'default_sale_order_id': self.id},

        }
    # override action_confirm from sale,order for adding new licence
    def action_confirm(self):
        res = super().action_confirm()
        licence = self.env['dev.software.licence']
        for order in self:
            for line in order.order_line:
                tmpl = line.product_id.product_tmpl_id
                if not tmpl.is_software:
                    continue
                    
                exist = licence.search([
                    ('sale_line_id','=',line.id),
                    ('state','!=','revoked'),
                ],limit=1)
                if exist:
                    continue

                licence.create({
                    'partner_id': order.partner_id.id,
                    'product_id': tmpl.id,
                    'version_id': tmpl.version_ids[:1].id,
                    'sale_line_id': line.id,
                    'start_date': fields.Date.today(),
                    'state': 'draft',
                    'seats': int(line.product_uom_qty),
                    'duration_months': tmpl.duration_months,

                })
        return res
    
    # override action_cancel method from sale.order for updating licence state to revoke when sale is cancelled
    def action_cancel(self):
        res = super().action_cancel()
        licence = self.env['dev.software.licence'].search([
            ('sale_order_id', 'in', self.ids),
            ('state','!=','revoked'),

        ])
        licence.write({
            'state': 'revoked',
            'revoke_reason': 'Sales order cancelled'
        })
        return res