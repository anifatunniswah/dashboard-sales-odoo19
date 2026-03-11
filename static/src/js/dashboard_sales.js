/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, onWillStart, useState, onMounted } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class SalesDashboard extends Component {
    setup() {
        this.orm = useService("orm");

        this.state = useState({
            data: null,
            period: "month",
        });

        this.monthlyChart = null;
        this.pipelineChart = null;
        this.pipelineStackedChart = null;
        this.topSalesChart = null;
        this.topProductsChart = null;
        this.servicesChart = null;

        onWillStart(async () => {
            await this.loadData();
        });

        onMounted(() => {
            setTimeout(() => this.renderCharts(), 0);
        });
    }

    async loadData() {
        this.state.data = await this.orm.call(
            "sales.dashboard",
            "get_dashboard_data",
            [this.state.period]
        );
        setTimeout(() => this.renderCharts(), 0);
    }

    async onChangePeriod(ev) {
        this.state.period = ev.target.value;
        await this.loadData();
    }

    destroyChart(chartRefName) {
        if (this[chartRefName]) {
            this[chartRefName].destroy();
            this[chartRefName] = null;
        }
    }

    renderCharts() {
        if (!this.state.data) return;

        if (typeof Chart === "undefined") {
            console.warn("Chart.js not loaded");
            return;
        }

        this.destroyChart("monthlyChart");
        this.destroyChart("pipelineChart");
        this.destroyChart("pipelineStackedChart");
        this.destroyChart("topSalesChart");
        this.destroyChart("topProductsChart");
        this.destroyChart("servicesChart");

        // Monthly Revenue
        const trend = this.state.data.trend || [];
        const trendCtx = document.getElementById("monthlyTrendChart");
        if (trendCtx && trend.length) {
            this.monthlyChart = new Chart(trendCtx, {
                type: "line",
                data: {
                    labels: trend.map(x => x.month),
                    datasets: [{
                        label: "Revenue",
                        data: trend.map(x => x.value),
                        tension: 0.4,
                        fill: true,
                        borderWidth: 3,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        backgroundColor: "rgba(99,102,241,0.12)",
                        borderColor: "#6366f1",
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        tooltip: {
                            callbacks: {
                                label: function(ctx) {
                                    const v = ctx.parsed.y || 0;
                                    return "Revenue: Rp " + v.toLocaleString();
                                }
                            }
                        }
                    },
                    scales: {
                        y: {
                            ticks: {
                                callback: function(value) {
                                    return "Rp " + value.toLocaleString();
                                }
                            }
                        }
                    }
                }
            });
        }

        // My Pipeline (filtered) - bar biasa
        const pipeline = this.state.data.pipeline || [];
        const pipeCtx = document.getElementById("pipelineChart");
        if (pipeCtx && pipeline.length) {
            this.pipelineChart = new Chart(pipeCtx, {
                type: "bar",
                data: {
                    labels: pipeline.map(x => x.stage),
                    datasets: [{
                        label: "Pipeline Value",
                        data: pipeline.map(x => x.value),
                        backgroundColor: ["#60a5fa", "#34d399", "#f59e0b", "#ef4444"],
                        borderRadius: 6,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        tooltip: {
                            callbacks: {
                                label: function(ctx) {
                                    const v = ctx.parsed.y || 0;
                                    return "Pipeline: Rp " + v.toLocaleString();
                                }
                            }
                        }
                    },
                    scales: {
                        y: {
                            ticks: {
                                callback: function(value) {
                                    return "Rp " + value.toLocaleString();
                                }
                            }
                        }
                    }
                }
            });
        }

        // Pipeline Stacked Bar (All Salespersons)
        const stacked = this.state.data.pipeline_stacked;
        const stackedCtx = document.getElementById("pipelineStackedChart");
        if (stackedCtx && stacked && stacked.labels.length) {
            this.pipelineStackedChart = new Chart(stackedCtx, {
                type: "bar",
                data: stacked,
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            callbacks: {
                                label: function(context) {
                                    let label = context.dataset.label || '';
                                    let value = context.parsed.y || 0;
                                    return label + ': Rp ' + value.toLocaleString();
                                }
                            }
                        },
                        legend: {
                            position: 'bottom',
                            labels: { boxWidth: 12, font: { size: 11 } }
                        }
                    },
                    scales: {
                        x: { stacked: true },
                        y: {
                            stacked: true,
                            beginAtZero: true,
                            ticks: {
                                callback: function(value) {
                                    return "Rp " + value.toLocaleString();
                                }
                            }
                        }
                    }
                }
            });
        }

        // Top Salesperson (horizontal bar) - hidden
        const topSales = this.state.data.top_sales || {};
        const topCtx = document.getElementById("topSalesChart");
        const names = Object.keys(topSales);
        const values = Object.values(topSales);
        if (topCtx && names.length) {
            this.topSalesChart = new Chart(topCtx, {
                type: "bar",
                data: {
                    labels: names,
                    datasets: [{
                        label: "Revenue",
                        data: values,
                        backgroundColor: "#6366f1",
                        borderRadius: 8,
                    }],
                },
                options: {
                    indexAxis: "y",
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                label: function(ctx) {
                                    const v = ctx.parsed.x || 0;
                                    return "Revenue: Rp " + v.toLocaleString();
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            ticks: {
                                callback: function(value) {
                                    return "Rp " + value.toLocaleString();
                                }
                            }
                        }
                    }
                }
            });
        }

        // Top Products Pie Chart
        const topProducts = this.state.data.top_products;
        const topProductsCtx = document.getElementById("topProductsChart");
        if (topProductsCtx && topProducts && topProducts.labels.length) {
            this.topProductsChart = new Chart(topProductsCtx, {
                type: 'pie',
                data: {
                    labels: topProducts.labels,
                    datasets: [{
                        data: topProducts.values,
                        backgroundColor: [
                            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF',
                            '#FF9F40', '#C9CBCF', '#7B1FA2', '#00796B', '#F57C00'
                        ],
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    let label = context.label || '';
                                    let value = context.parsed || 0;
                                    return label + ': ' + value.toLocaleString() + ' units';
                                }
                            }
                        }
                    }
                }
            });
        }

        // Total Orders by Salesperson Pie Chart
        const services = this.state.data.services_by_salesperson;
        const servicesCtx = document.getElementById("servicesChart");
        if (servicesCtx && services && services.labels.length) {
            this.servicesChart = new Chart(servicesCtx, {
                type: 'pie',
                data: {
                    labels: services.labels,
                    datasets: [{
                        data: services.values,
                        backgroundColor: [
                            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF',
                            '#FF9F40', '#C9CBCF', '#7B1FA2', '#00796B', '#F57C00'
                        ],
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    let label = context.label || '';
                                    let value = context.parsed || 0;
                                    return label + ': ' + value.toLocaleString() + ' orders';
                                }
                            }
                        }
                    }
                }
            });
        }
    }
}

SalesDashboard.template = "sales_dashboard_template";
registry.category("actions").add("sales_dashboard_tag", SalesDashboard);