from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api

class SalesDashboard(models.AbstractModel):
    _name = "sales.dashboard"
    _description = "Sales Dashboard"

    @api.model
    def get_dashboard_data(self, period="month"):
        Sale = self.env["sale.order"]
        SaleOrderLine = self.env["sale.order.line"]

        today = fields.Date.today()

        # ========== DATE RANGE ==========
        if period == "month":
            date_from = today.replace(day=1)
            date_to = today
        elif period == "last_month":
            first_day_this_month = today.replace(day=1)
            last_month_end = first_day_this_month - timedelta(days=1)
            date_from = last_month_end.replace(day=1)
            date_to = last_month_end
        elif period == "year":
            date_from = today.replace(month=1, day=1)
            date_to = today
        elif period == "last_7_days":
            date_from = today - timedelta(days=7)
            date_to = today
        elif period == "last_30_days":
            date_from = today - timedelta(days=30)
            date_to = today
        elif period == "week":
            start_of_week = today - timedelta(days=today.weekday())
            date_from = start_of_week
            date_to = today
        elif period == "last_week":
            start_of_week = today - timedelta(days=today.weekday())
            last_week_start = start_of_week - timedelta(days=7)
            last_week_end = start_of_week - timedelta(days=1)
            date_from = last_week_start
            date_to = last_week_end
        elif period == "all":
            date_from = False
            date_to = False
        else:
            date_from = False
            date_to = False

        domain = [("state", "in", ["sale", "done"])]
        if date_from:
            domain.append(("date_order", ">=", date_from))
        if date_to:
            domain.append(("date_order", "<=", date_to))

        orders = Sale.search(domain)

        quotation_domain = [("state", "in", ["draft", "sent"])]
        if date_from:
            quotation_domain.append(("date_order", ">=", date_from))
        if date_to:
            quotation_domain.append(("date_order", "<=", date_to))
        quotations = Sale.search_count(quotation_domain)

        confirmed_orders = len(orders)
        total_revenue = sum(orders.mapped("amount_total"))
        avg_order = total_revenue / confirmed_orders if confirmed_orders else 0

        # ========== TREND ==========
        trend = []
        for i in range(2):
            month_date = today - relativedelta(months=i)
            month_start = month_date.replace(day=1)
            month_end = (month_start + relativedelta(months=1)) - timedelta(days=1)
            month_orders = Sale.search([
                ("state", "in", ["sale", "done"]),
                ("date_order", ">=", month_start),
                ("date_order", "<=", month_end),
            ])
            trend.append({
                "month": month_start.strftime("%B %Y"),
                "value": sum(month_orders.mapped("amount_total")),
            })
        trend.reverse()

        # ========== MY PIPELINE (FILTERED BY CURRENT USER) ==========
        user = self.env.user
        stages = self.env['crm.stage'].search([], order='sequence')
        pipeline_data = []
        for stage in stages:
            domain = [
                ('stage_id', '=', stage.id),
                ('type', '=', 'opportunity'),
                ('active', '=', True),
                ('user_id', '=', user.id),
            ]
            if date_from:
                domain.append(('create_date', '>=', date_from))
            if date_to:
                domain.append(('create_date', '<=', date_to))
            leads = self.env['crm.lead'].search(domain)
            total = sum(leads.mapped('expected_revenue'))
            count = len(leads)
            pipeline_data.append({
                'stage': stage.name,
                'value': total,
                'count': count,
            })

        # ========== PIPELINE STACKED (PER SALESPERSON - ALL) ==========
        base_domain = [('type', '=', 'opportunity'), ('active', '=', True)]
        if date_from:
            base_domain.append(('create_date', '>=', date_from))
        if date_to:
            base_domain.append(('create_date', '<=', date_to))

        all_leads = self.env['crm.lead'].search(base_domain)
        user_totals = {}
        for lead in all_leads:
            if lead.user_id:
                user_totals.setdefault(lead.user_id.id, 0)
                user_totals[lead.user_id.id] += lead.expected_revenue or 0
        sorted_users = sorted(user_totals.items(), key=lambda x: x[1], reverse=True)
        users = [self.env['res.users'].browse(uid) for uid, _ in sorted_users if uid]

        stage_names = [stage.name for stage in stages]
        user_stage_values = {user.id: {stage.name: 0.0 for stage in stages} for user in users}

        for lead in all_leads:
            if lead.user_id and lead.stage_id:
                uid = lead.user_id.id
                stage_name = lead.stage_id.name
                if uid in user_stage_values and stage_name in user_stage_values[uid]:
                    user_stage_values[uid][stage_name] += lead.expected_revenue or 0

        colors = ['#60a5fa', '#34d399', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#f97316', '#14b8a6', '#a855f7', '#06b6d4']
        datasets = []
        for idx, user in enumerate(users):
            data_values = [user_stage_values[user.id].get(stage, 0) for stage in stage_names]
            datasets.append({
                'label': user.name,
                'data': data_values,
                'backgroundColor': colors[idx % len(colors)],
                'borderWidth': 0,
            })

        pipeline_stacked_data = {
            'labels': stage_names,
            'datasets': datasets,
        }

        pipeline_by_salesperson = [
            {'user_id': uid, 'user_name': user.name, 'value': total}
            for uid, total in user_totals.items()
            if (user := self.env['res.users'].browse(uid))
        ]
        pipeline_by_salesperson.sort(key=lambda x: x['value'], reverse=True)

        # ========== TOP SALES WITH PRODUCTS ==========
        sales_data = {}
        for order in orders:
            user_id = order.user_id.id
            user_name = order.user_id.name or "Unknown"
            if user_id not in sales_data:
                sales_data[user_id] = {'name': user_name, 'total': 0, 'products': []}
            sales_data[user_id]['total'] += order.amount_total
            for line in order.order_line:
                if line.product_id:
                    existing = next(
                        (p for p in sales_data[user_id]['products'] if p['id'] == line.product_id.id),
                        None
                    )
                    if existing:
                        existing['quantity'] += line.product_uom_qty
                        existing['price'] += line.price_subtotal
                    else:
                        sales_data[user_id]['products'].append({
                            'id': line.product_id.id,
                            'name': line.product_id.name,
                            'quantity': line.product_uom_qty,
                            'price': line.price_subtotal,
                        })
        top_sales_list = sorted(sales_data.values(), key=lambda x: x['total'], reverse=True)[:5]
        top_sales_with_products = {}
        for sales in top_sales_list:
            top_sales_with_products[sales['name']] = {
                'total': sales['total'],
                'products': sales['products'][:5]
            }
        top_sales_chart = {sales['name']: sales['total'] for sales in top_sales_list}

        # ========== OVERDUE ==========
        Activity = self.env["mail.activity"]
        overdue = Activity.search_read(
            [("date_deadline", "<", fields.Date.today())],
            ["res_name", "res_id", "date_deadline", "user_id"],
            limit=5,
        )

        # ========== OPPORTUNITIES WON ==========
        won_domain = [('stage_id.is_won', '=', True)]
        if date_from:
            won_domain.append(('date_closed', '>=', date_from))
        if date_to:
            won_domain.append(('date_closed', '<=', date_to))
        won_leads = self.env['crm.lead'].search_read(
            won_domain,
            ['name', 'partner_id', 'user_id', 'date_closed', 'expected_revenue'],
            order='date_closed desc',
            limit=20
        )
        opportunities_won = []
        for lead in won_leads:
            opportunities_won.append({
                'name': lead['name'],
                'partner': lead['partner_id'][1] if lead['partner_id'] else '',
                'user': lead['user_id'][1] if lead['user_id'] else '',
                'close_date': lead['date_closed'],
                'amount_display': f"Rp {lead['expected_revenue']:,.0f}" if lead['expected_revenue'] else 'Rp 0',
            })

        # ========== TOP PRODUCTS (PIE CHART) ==========
        line_domain = [('order_id.state', 'in', ['sale', 'done'])]
        if date_from:
            line_domain.append(('order_id.date_order', '>=', date_from))
        if date_to:
            line_domain.append(('order_id.date_order', '<=', date_to))

        lines = SaleOrderLine.search(line_domain)
        product_totals = {}
        for line in lines:
            if line.product_id:
                prod_id = line.product_id.id
                prod_name = line.product_id.name
                qty = line.product_uom_qty
                product_totals[prod_id] = {
                    'name': prod_name,
                    'qty': product_totals.get(prod_id, {}).get('qty', 0) + qty
                }
        top_products = sorted(product_totals.values(), key=lambda x: x['qty'], reverse=True)[:10]
        top_products_chart = {
            'labels': [p['name'] for p in top_products],
            'values': [p['qty'] for p in top_products]
        }

        # ========== TOTAL ORDERS BY SALESPERSON ==========
        orders_by_user = {}
        for order in orders:
            user = order.user_id
            if user:
                user_id = user.id
                user_name = user.name
                orders_by_user[user_id] = orders_by_user.get(user_id, 0) + 1

        sorted_orders = sorted(orders_by_user.items(), key=lambda x: x[1], reverse=True)
        orders_count_chart = {
            'labels': [self.env['res.users'].browse(uid).name for uid, _ in sorted_orders],
            'values': [count for _, count in sorted_orders]
        }

        # ========== PROJECT DATA ==========
        ProjectDashboard = self.env['project.dashboard']
        project_data = ProjectDashboard.get_project_data()

        return {
            "quotations": quotations,
            "orders": confirmed_orders,
            "revenue": round(total_revenue, 2),
            "average": round(avg_order, 2),
            "trend": trend,
            "pipeline": pipeline_data,
            "pipeline_stacked": pipeline_stacked_data,
            "pipeline_by_salesperson": pipeline_by_salesperson,
            "top_sales": top_sales_chart,
            "top_sales_with_products": top_sales_with_products,
            "overdue": overdue,
            "opportunities_won": opportunities_won,
            "top_products": top_products_chart,
            "services_by_salesperson": orders_count_chart,   # 🔹 sekarang jumlah order
            "project_data": project_data,
        }