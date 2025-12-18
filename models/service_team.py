from odoo import models, fields

class ServiceTeam(models.Model):
    _name = "service.team"
    _description = "Service Team"

    name = fields.Char(string="Team Name", required=True)
    team_leader = fields.Many2one(
        comodel_name="res.users",
        string="Team Leader",
        required=True
    )
    team_members = fields.Many2many(
        'res.users',
        'service_team_user_rel',
        'team_id',
        'user_id',
        string="Team Members"
    )
