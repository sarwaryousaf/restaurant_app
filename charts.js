// charts.js

let statusChart = null;
let dailyChart = null;

// Fetch data from API when the document is ready
document.addEventListener('DOMContentLoaded', () => {
    fetchDashboardData();
    // Auto-refresh every 5 seconds
    setInterval(fetchDashboardData, 5000);
});

async function fetchDashboardData() {
    try {
        const response = await fetch('/api/dashboard-stats');
        const data = await response.json();

        if (statusChart && dailyChart) {
            updateCharts(data);
        } else {
            renderCharts(data);
        }
    } catch (error) {
        console.error('Error fetching dashboard data:', error);
    }
}

function renderCharts(data) {
    // 1. Order Status Pie Chart
    const ctxStatus = document.getElementById('orderStatusChart').getContext('2d');
    statusChart = new Chart(ctxStatus, {
        type: 'pie',
        data: {
            labels: Object.keys(data.orderStatus),
            datasets: [{
                data: Object.values(data.orderStatus),
                backgroundColor: [
                    '#FF6384',
                    '#36A2EB',
                    '#FFCE56',
                    '#4BC0C0'
                ]
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Order Status Distribution'
                },
                legend: {
                    position: 'bottom'
                }
            }
        }
    });

    // 2. Daily Orders Bar Chart
    const ctxDaily = document.getElementById('dailyOrdersChart').getContext('2d');
    dailyChart = new Chart(ctxDaily, {
        type: 'bar',
        data: {
            labels: data.dailyOrders.labels,
            datasets: [{
                label: 'Number of Orders',
                data: data.dailyOrders.data,
                backgroundColor: '#36A2EB',
                borderColor: '#36A2EB',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Orders'
                    }
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Daily Orders (Last 7 Days)'
                },
                legend: {
                    display: false
                }
            }
        }
    });
}

function updateCharts(data) {
    // Update pie chart
    statusChart.data.labels = Object.keys(data.orderStatus);
    statusChart.data.datasets[0].data = Object.values(data.orderStatus);
    statusChart.update();

    // Update bar chart
    dailyChart.data.labels = data.dailyOrders.labels;
    dailyChart.data.datasets[0].data = data.dailyOrders.data;
    dailyChart.update();
}
