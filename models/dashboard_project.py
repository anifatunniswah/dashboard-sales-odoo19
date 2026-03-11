# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import datetime, timedelta

class ProjectDashboard(models.AbstractModel):
    _name = "project.dashboard"
    _description = "Project Dashboard Extension for Sales Dashboard"

    @api.model
    def get_project_data(self):
        """
        Mengambil data project beserta progress dan status
        """
        Project = self.env['project.project']
        Task = self.env['project.task']
        TaskType = self.env['project.task.type']

        # Cek field yang ada
        has_is_closed = 'is_closed' in TaskType._fields

        # Domain untuk task selesai
        if has_is_closed:
            completed_domain = [('stage_id.is_closed', '=', True)]
        else:
            completed_domain = [('stage_id.fold', '=', True)]

        projects = Project.search([('active', '=', True)])

        project_data = []

        for project in projects:
            total_tasks = Task.search_count([('project_id', '=', project.id)])
            completed_tasks = Task.search_count([
                ('project_id', '=', project.id)
            ] + completed_domain)

            progress = 0
            if total_tasks > 0:
                progress = round((completed_tasks / total_tasks) * 100, 1)

            # Tentukan status project
            project_status = self._get_project_status(project, progress, has_is_closed)
            progress_color = 'bg-success' if progress >= 75 else \
                            'bg-warning' if progress >= 40 else 'bg-danger'

            project_data.append({
                'id': project.id,
                'name': project.name,
                'manager_id': project.user_id.id,
                'manager_name': project.user_id.name or 'Not Assigned',
                'progress': progress,
                'progress_color': progress_color,
                'status': project_status['label'],
                'status_color': project_status['color'],
                'total_tasks': total_tasks,
                'completed_tasks': completed_tasks,
                'date_start': project.date_start and project.date_start.strftime('%Y-%m-%d') or '',
                'date_end': project.date and project.date.strftime('%Y-%m-%d') or '',
            })

        project_data.sort(key=lambda x: x['progress'])
        return project_data

    def _get_project_status(self, project, progress, has_is_closed):
        today = fields.Date.today()
        Task = self.env['project.task']

        if has_is_closed:
            overdue_domain = [('stage_id.is_closed', '=', False)]
        else:
            overdue_domain = [('stage_id.fold', '=', False)]

        overdue_tasks = Task.search_count([
            ('project_id', '=', project.id),
            ('date_deadline', '<', today)
        ] + overdue_domain)

        if overdue_tasks > 0:
            return {'label': 'At Risk', 'color': 'danger'}
        if progress >= 75:
            return {'label': 'On Track', 'color': 'success'}
        elif progress >= 40:
            return {'label': 'On Progress', 'color': 'warning'}
        elif progress > 0:
            return {'label': 'Just Started', 'color': 'info'}
        else:
            return {'label': 'Not Started', 'color': 'secondary'}