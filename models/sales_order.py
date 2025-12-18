from odoo import models, fields, api, _
from odoo.exceptions import UserError

class SaleOrder(models.Model):
    _inherit = "sale.order"

    is_booking_order = fields.Boolean(string="Is Booking Order", default=True, readonly=True)
    service_team_id = fields.Many2one("service.team", string="Service Team", required=True)
    team_leader = fields.Many2one("res.users", string="Team Leader", required=True)
    team_members = fields.Many2many(
        'res.users',
        'sale_order_user_rel',
        'order_id',
        'user_id',
        string="Team Members",
        required=True
    )
    booking_start = fields.Datetime(string="Booking Start", required=True)
    booking_end = fields.Datetime(string="Booking End", required=True)
    work_order_id = fields.Many2one("work.order", string="Work Order", readonly=True)

    def action_work_order(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Work Order',
            'res_model': 'work.order',
            'view_mode': 'form',
            'res_id': self.work_order_id.id,
        }

    @api.onchange('service_team_id')
    def _onchange_service_team_id(self):
        if self.service_team_id:
            self.team_leader = self.service_team_id.team_leader.id
            self.team_members = [(6, 0, self.service_team_id.team_members.ids)]

    def _check_team_availability(self):
        for order in self:
            if not order.service_team_id or not order.booking_start or not order.booking_end:
                raise UserError("Please fill Team, Booking Start and Booking End before checking availability.")

            domain = [
                ('service_team_id', '=', order.service_team_id.id),
                ('state', '!=', 'cancelled'),
                ('planned_start', '<=', order.booking_end),
                ('planned_end', '>=', order.booking_start),
            ]
            conflict = self.env['work.order'].search(domain, limit=1)
            if conflict:
                raise UserError(f"Team already has work order during that period on {conflict.booking_order_id.name}")
        return True

    def action_check_team(self):
        try:
            self._check_team_availability()
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Availability Check',
                    'message': 'Team is available for booking',
                    'type': 'success',
                    'sticky': False,
                }
            }
        except UserError as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Availability Check',
                    'message': str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def action_confirm(self):
        for order in self:
            if order.is_booking_order:
                try:
                    order._check_team_availability()
                except UserError as e:
                    raise UserError(f"Team is not available during this period, {str(e)}. Please book on another date.")

                # Buat Work Order otomatis
                work_order = self.env['work.order'].create({
                    'booking_order_id': order.id,
                    'service_team_id': order.service_team_id.id,
                    'team_leader': order.team_leader.id,
                    'team_members': [(6, 0, order.team_members.ids)],
                    'planned_start': order.booking_start,
                    'planned_end': order.booking_end,
                    'state': 'pending',
                })
                order.work_order_id = work_order.id

        return super(SaleOrder, self).action_confirm()