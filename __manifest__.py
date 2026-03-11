{
    "name": "Custom Sales Dashboard",
    "version": "1.0",
    "depends": ["sale_management", "crm", "web", "product"],
    "data": [
        "views/dashboard_menu.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "dashboard_sales/static/src/css/dashboard_sales.css",
            "dashboard_sales/static/src/js/chart.js",
            "dashboard_sales/static/src/js/dashboard_sales.js",
            "dashboard_sales/static/src/xml/dashboard_sales.xml",
        ],
    },
    "installable": True,
    "application": True,
}