from odoo import models,fields,api
from dateutil.relativedelta import relativedelta
import secrets
from odoo.exceptions import UserError

class Licence(models.Model):
    _name = 'dev.software.licence'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Software Licence'
    _rec_name = 'reference'

    reference = fields.Char(string="Reference", readonly=True, copy=False, tracking=True)
    license_key = fields.Char(string="License Key", readonly=True, copy=False)
    partner_id = fields.Many2one('res.partner', string="Customer", required=True)
    product_id = fields.Many2one('product.template', string="Product", required=True,domain="[('is_software', '=', True)]")
    product_tmpl_id = fields.Many2one(related='product_id', string="Product Template", store=True, readonly=True)
    version_id = fields.Many2one('dev.software.version', string="Version", required=True,domain="[('product_tmpl_id', '=', product_id)]")
    license_type = fields.Selection(related='product_id.license_type', string="License Type", store=True, readonly=True)
    seats = fields.Integer(string="Seats", required=True, default=1,tracking=True)
    duration_months = fields.Integer(string="Duration (in months)", store=True)
    start_date = fields.Date(string="Start Date", required=True, default=fields.Date.today)
    expiry_date = fields.Date(string="Expiry Date", compute="_compute_expiry_date", store=True, readonly=True,copy=False,tracking=True)
    days_left = fields.Integer(string="Days Left", compute="_compute_days_left", store=True, readonly=True)
    user_id = fields.Many2one('res.users', string="Assigned User", default=lambda self: self.env.user)
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)
    installation_ids = fields.One2many('dev.software.installation','license_id',string="Installations")
    used_seats = fields.Integer(string="Used Seats",compute="_compute_used_seats",store=True)
    available_seats = fields.Integer(string="Available Seats", compute="_compute_available_seats", store=True)
    used_status = fields.Selection([
        ('ok', 'Ok'),
        ('over', 'Over Used'),
    ], string="Used Status", compute="_compute_used_status", store=True)
    renewal_ids = fields.One2many('dev.software.renewal','license_id',string="Renewals")
    revoke_reason = fields.Text(string="Revocation Reason",readonly=True, copy=False)
    notes = fields.Text(string="Notes")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('revoked', 'Revoked'),
    ], string="Status", default='draft', tracking=True, copy=False)

    #PHASE-2 Fields
    sale_line_id = fields.Many2one('sale.order.line',string='Sales Order Line',readonly=True,copy=False)
    sale_order_id = fields.Many2one(related='sale_line_id.order_id',string='Sales Order',store=True)


    # Calculate days left based on expiry_date
    @api.depends('expiry_date')
    def _compute_days_left(self):
        for rec in self:
            if rec.expiry_date:
                rec.days_left = (rec.expiry_date - fields.Date.today()).days
            else:
                rec.days_left = 0

    # Compute expiry_date based on start_date and duration_months
    @api.depends('start_date', 'duration_months')
    def _compute_expiry_date(self):
        for rec in self:
            if rec.start_date and rec.duration_months:
                rec.expiry_date = (rec.start_date + relativedelta(months=rec.duration_months) - relativedelta(days=1))
            else:
                rec.expiry_date = False

    # Auto fill duration_months and license_type based on selected product_id
    @api.onchange('product_id')
    def _onchange_product_id(self):
        for rec in self:
            rec.duration_months = rec.product_id.duration_months
            rec.license_type = rec.product_id.license_type
            rec.seats = rec.product_id.seats_per_unit
    

    # Compute used seats based on related installations
    @api.depends('installation_ids.seats_used', 'installation_ids.status')
    def _compute_used_seats(self):
        for rec in self:
            rec.used_seats = sum(
                i.seats_used for i in rec.installation_ids if i.status == 'active'
            )

    # Compute available seats
    @api.depends('seats', 'used_seats')
    def _compute_available_seats(self):
        for rec in self:
            rec.available_seats = rec.seats - rec.used_seats

    # Compute used status based on used seats and total seats
    @api.depends('seats', 'used_seats')
    def _compute_used_status(   self):
        for rec in self:
            if rec.used_seats > rec.seats:
                rec.used_status = 'over'
            else:
                rec.used_status = 'ok'

    # Actions to change license state and generate license key if activating
    def action_activate_license(self):
        self.activation_check()
        for rec in self:
            if not rec.license_key:
                rec.license_key = rec._generate_key()
            rec.state = 'active'

    # def action_expire_license(self):
    #     for rec in self:
    #         rec.state = 'expired'
                
    def action_revoke_license(self):
        return {
            'name': 'Revoke License',
            'type': 'ir.actions.act_window',
            'res_model': 'dev.software.revoke.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_licence_id': self.id,
                'default_partner_id': self.partner_id.id,
            },
        }

    def unlink(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError("You can only delete licenses in draft state.")
        return super(Licence, self).unlink()
    
    # Open the renewal wizard for the license
    def renewal(self):
        return {
            'name': 'Renew License',
            'type': 'ir.actions.act_window',
            'res_model': 'dev.software.renew.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_licence_id': self.id,
                'default_partner_id': self.partner_id.id,
                'default_renewal_date': fields.Date.today(),
                'default_months': self.duration_months,
            },
        }

    #transfer wizard action return
    def transfer(self):
        return {
            'name': 'Transfer License',
            'type': 'ir.actions.act_window',
            'res_model': 'dev.licence.transfer.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_licence_id': self.id,
                'default_partner_id': self.partner_id.id,
            },
        }
        

    # Generate a unique license key
    def _generate_key(self):
        chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'        # no I, O, 0, 1
        prefix = (self.product_id.software_code or 'LIC').upper()
        while True:
            groups = [''.join(secrets.choice(chars) for _ in range(4)) for _ in range(3)]
            key = '-'.join([prefix] + groups)
            if not self.search_count([('license_key', '=', key)]):
                return key

    # Override create method to generate reference if not provided
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('reference'):
                vals['reference'] = self.env['ir.sequence'].next_by_code('dev.software.licence') or '/'
        return super().create(vals_list)

    # Override write method to restrict changes to certain fields if not in draft state
    def write(self, vals):
        locked = {'partner_id', 'product_id', 'start_date', 'duration_months'} & set(vals)
        if locked and not (self.env.context.get('renewal') or self.env.context.get('transfer')):
            for rec in self:
                if rec.state != 'draft':
                    raise UserError("Only draft licences can change customer, software, start date or duration.")

        return super().write(vals)

    # Delete licence only in Draft
    def unlink(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError('Only Draft Licence can be Deleted')
        return super().unlink()

    #pyament check function for activation
    def activation_check(self):
        for rec in self:
            order = rec.sale_order_id
        if order and order.amount_total:
            invoices = order.invoice_ids.filtered(lambda i: i.state == 'posted')
            if not invoices:
                raise UserError("Confirm an invoice for this order before activating the licence.")
            if invoices.filtered(lambda i: i.payment_state not in ('paid', 'in_payment')):
                raise UserError("All confirmed invoices of this order must be paid or in payment.")
        

    # models/licence.py
    @api.model
    def _cron_expire_licences(self):
        licences = self.search([
            ('state', '=', 'active'),
            ('expiry_date', '!=', False),
            ('expiry_date', '<', fields.Date.today()),
        ])
        licences.write({'state': 'expired'})

