from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime

class WorkOrder(models.Model):
    _name = "work.order"
    _description = "Work Order"
    _inherit = ['mail.thread', 'mail.activity.mixin']


    name = fields.Char(
        string="WO Number",
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: self.env['ir.sequence'].next_by_code('work.order'),
        index=True
    )

    booking_order_id = fields.Many2one(
        "sale.order",
        string="Booking Order Ref",
        readonly=True,
        ondelete="set null"
    )

    service_team_id = fields.Many2one(
        "service.team",
        string="Team",
        required=True,
        ondelete="cascade"
    )

    team_leader = fields.Many2one(
        "res.users",
        string="Team Leader",
        required=True
    )

    team_members = fields.Many2many(
        "res.users",
        relation="work_order_res_user_rel",
        column1="work_order_id",
        column2="user_id",
        string="Team Members"
    )

    planned_start = fields.Datetime(string="Planned Start", required=True)
    planned_end = fields.Datetime(string="Planned End", required=True)
    date_start = fields.Datetime(string="Date Start", readonly=True)
    date_end = fields.Datetime(string="Date End", readonly=True)

    state = fields.Selection(
        [
            ('pending', 'Pending'),
            ('in_progress', 'In Progress'),
            ('done', 'Done'),
            ('cancelled', 'Cancelled')
        ],
        string="Status",
        default="pending",
        tracking=True
    )

    notes = fields.Text(string="Notes")

    def action_wizard(self):
        return {
            'name': 'Cancel Work Order',
            'type': 'ir.actions.act_window',
            'res_model': 'work.order.cancel.wizard',
            'view_mode': 'form',
            'target': 'new'
        }

    # ---- Buttons Logic ----
    def action_start_work(self):
        for rec in self:
            if rec.state != 'pending':
                raise UserError("Only Pending Work Orders can be started.")
            rec.state = 'in_progress'
            rec.date_start = fields.Datetime.now()

    def action_end_work(self):
        for rec in self:
            if rec.state != 'in_progress':
                raise UserError("Only In Progress Work Orders can be ended.")
            rec.state = 'done'
            rec.date_end = fields.Datetime.now()

    def action_reset(self):
        for rec in self:
            if rec.state != 'in_progress':
                raise UserError("Only In Progress Work Orders can be reset.")
            rec.state = 'pending'
            rec.date_start = False

    def action_cancel(self, reason=False):
        for rec in self:
            rec.state = 'cancelled'
            if reason:
                rec.notes = (rec.notes or '') + f"\nCancelled: {reason}"


class WorkOrderCancelWizard(models.TransientModel):
    _name = 'work.order.cancel.wizard'
    _description = 'Cancel Work Order Wizard'

    reason = fields.Text(string="Reason for cancellation", required=True)

    def action_confirm_cancel(self):
        active_id = self.env.context.get('active_id')
        work_order = self.env['work.order'].browse(active_id)
        work_order.action_cancel(reason=self.reason)
        return {'type': 'ir.actions.act_window_close'}