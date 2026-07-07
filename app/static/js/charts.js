document.addEventListener('DOMContentLoaded', function() {
    let inventoryChartInstance;
    let topProductsChartInstance;
    const saleDetailModalElement = document.getElementById('saleDetailModal');
    const saleDetailModal = saleDetailModalElement ? new bootstrap.Modal(saleDetailModalElement) : null;

    function updateSummary() {
        fetch('/dashboard/api/summary')
            .then(response => response.json())
            .then(data => {
                document.getElementById('total-products').textContent = data.total_products;
                document.getElementById('total-staff').textContent = data.total_staff;
                document.getElementById('total-admins').textContent = data.total_admins;
            });
    }

    function buildSaleDetailTable(items, total) {
        if (!items.length) {
            return '<div class="empty-state">This sale has no item details.</div>';
        }

        const rows = items.map(item => `
            <tr>
                <td class="fw-semibold">${item.name}</td>
                <td>${item.quantity}</td>
                <td>$${item.price}</td>
                <td class="text-end">$${item.subtotal}</td>
            </tr>
        `).join('');

        return `
            <table class="table align-middle mb-0">
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Qty</th>
                        <th>Price</th>
                        <th class="text-end">Subtotal</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
                <tfoot>
                    <tr>
                        <th colspan="3" class="text-end">Total</th>
                        <th class="text-end">$${total}</th>
                    </tr>
                </tfoot>
            </table>
        `;
    }

    function showSaleDetail(saleId) {
        const detailMeta = document.getElementById('sale-detail-meta');
        const detailBody = document.getElementById('sale-detail-body');

        detailMeta.textContent = `Loading sale #${saleId}...`;
        detailBody.innerHTML = '<div class="empty-state">Loading sale details...</div>';
        saleDetailModal.show();

        fetch(`/dashboard/api/sales/${saleId}`)
            .then(response => response.json().then(data => ({ ok: response.ok, data })))
            .then(({ ok, data }) => {
                if (!ok) {
                    throw new Error(data.error || 'Unable to load sale details.');
                }

                detailMeta.textContent = `Sale #${data.id} • ${data.timestamp} • Cashier: ${data.username}`;
                detailBody.innerHTML = buildSaleDetailTable(data.items, data.total);
            })
            .catch(error => {
                detailMeta.textContent = `Sale #${saleId}`;
                detailBody.innerHTML = `<div class="empty-state text-danger">${error.message}</div>`;
            });
    }

    function updateRecentSales() {
        fetch('/dashboard/api/recent-sales')
            .then(response => response.json())
            .then(data => {
                const container = document.getElementById('recent-sales-container');
                if (data.length > 0) {
                    const list = data.map(sale => `
                        <button type="button" class="list-group-item list-group-item-action border-0 border-bottom py-3 recent-sale-item" data-sale-id="${sale.id}">
                            <div class="d-flex justify-content-between align-items-center gap-3">
                                <div>
                                    <div class="fw-bold">Sale #${sale.id}</div>
                                    <small class="text-muted">By: ${sale.username} on ${sale.timestamp}</small>
                                </div>
                                <div class="text-end">
                                    <div class="badge bg-success rounded-pill fs-6 mb-1">$${sale.total}</div>
                                    <div class="small text-primary">View detail</div>
                                </div>
                            </div>
                        </button>
                    `).join('');
                    container.innerHTML = `<div class="list-group list-group-flush">${list}</div>`;

                    container.querySelectorAll('.recent-sale-item').forEach(item => {
                        item.addEventListener('click', () => showSaleDetail(item.dataset.saleId));
                    });
                } else {
                    container.innerHTML = `<div class="text-center text-muted p-4">No sales recorded yet.</div>`;
                }
            });
    }

    function updateInventoryChart() {
        fetch('/dashboard/api/inventory-data')
            .then(response => response.json())
            .then(data => {
                const container = document.getElementById('inventory-chart-container');
                if (data && data.labels && data.labels.length > 0) {
                    if (inventoryChartInstance) {
                        inventoryChartInstance.data = data;
                        inventoryChartInstance.update();
                    } else {
                        container.innerHTML = '<canvas id="inventoryChart"></canvas>';
                        const ctx = document.getElementById('inventoryChart').getContext('2d');
                        inventoryChartInstance = new Chart(ctx, { type: 'pie', data: data });
                    }
                } else {
                    if (inventoryChartInstance) {
                        inventoryChartInstance.destroy();
                        inventoryChartInstance = null;
                    }
                    container.innerHTML = `<div class="text-center text-muted p-5">No products in inventory.</div>`;
                }
            });
    }

    function updateTopProductsChart() {
        fetch('/dashboard/api/top-products')
            .then(response => response.json())
            .then(data => {
                const container = document.getElementById('top-products-chart-container');
                if (data && data.labels && data.labels.length > 0) {
                    if (topProductsChartInstance) {
                        topProductsChartInstance.data = data;
                        topProductsChartInstance.update();
                    } else {
                        container.innerHTML = '<canvas id="topProductsChart"></canvas>';
                        const ctx = document.getElementById('topProductsChart').getContext('2d');
                        topProductsChartInstance = new Chart(ctx, {
                            type: 'bar',
                            data: data,
                            options: { indexAxis: 'y', scales: { x: { beginAtZero: true } } }
                        });
                    }
                } else {
                    if (topProductsChartInstance) {
                        topProductsChartInstance.destroy();
                        topProductsChartInstance = null;
                    }
                    container.innerHTML = `<div class="text-center text-muted p-4">No sales data available to determine top products.</div>`;
                }
            });
    }

    function updateAllDashboardData() {
        updateSummary();
        updateRecentSales();
        updateInventoryChart();
        updateTopProductsChart();
    }

    updateAllDashboardData();
    setInterval(updateAllDashboardData, 5000);
});
