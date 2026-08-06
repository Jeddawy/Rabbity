// API URL
const API_BASE = "http://localhost:8000/api";

// Initialize Chart
let financeChartInstance = null;

async function refreshData() {
    console.log("Fetching fresh data...");

    // 1. Fetch Stats
    try {
        const res = await fetch(`${API_BASE}/stats`);
        const data = await res.json();

        // Update top cards with animation
        animateValue("stat-rabbits", data.total_rabbits);
        animateValue("stat-pregnancies", data.pregnancies);
        animateValue("stat-nursing", data.nursing_litters);

        document.getElementById("stat-net").innerText = `${data.finances.net.toLocaleString()} EGP`;
        document.getElementById("stat-income").innerText = `In: ${data.finances.income.toLocaleString()}`;
        document.getElementById("stat-expense").innerText = `Out: ${data.finances.expense.toLocaleString()}`;
    } catch (e) {
        console.error("Failed to load stats", e);
    }

    // 2. Fetch Maternity & Nursery
    try {
        const res = await fetch(`${API_BASE}/maternity`);
        const data = await res.json();

        // Render Pregnancies
        const pregList = document.getElementById("pregnancies-list");
        pregList.innerHTML = "";

        if (data.pregnancies.length === 0) {
            pregList.innerHTML = `<tr><td colspan="4" class="p-4 text-center text-slate-500">No active pregnancies.</td></tr>`;
        } else {
            data.pregnancies.forEach(p => {
                const isUrgent = p.days_left <= 7;
                const row = document.createElement("tr");
                row.className = "border-b border-slate-700/30 hover:bg-slate-800/50 transition-colors";
                row.innerHTML = `
                    <td class="p-4 font-bold text-white">${p.tag_id}</td>
                    <td class="p-4 text-slate-300">${p.cage || 'N/A'}</td>
                    <td class="p-4">${p.expected_delivery}</td>
                    <td class="p-4 text-right">
                        <span class="${isUrgent ? 'bg-rose-500/20 text-rose-400 font-bold px-3 py-1 rounded-full text-xs box-shadow-glow' : 'text-slate-400'}">
                            ${Math.floor(p.days_left)} days
                        </span>
                    </td>
                `;
                pregList.appendChild(row);
            });
        }

        // Render Nursery
        const nursList = document.getElementById("nursing-list");
        nursList.innerHTML = "";

        if (data.nursing.length === 0) {
            nursList.innerHTML = `<tr><td colspan="4" class="p-4 text-center text-slate-500">No nursing litters.</td></tr>`;
        } else {
            data.nursing.forEach(n => {
                const isUrgent = n.days_left <= 3;
                const row = document.createElement("tr");
                row.className = "border-b border-slate-700/30 hover:bg-slate-800/50 transition-colors";
                row.innerHTML = `
                    <td class="p-4 font-bold text-white">${n.tag_id}</td>
                    <td class="p-4 text-slate-300 px-3 py-1 rounded-full bg-slate-800 w-max inline-block mt-3">${n.born_alive} kits</td>
                    <td class="p-4">${n.expected_weaning}</td>
                    <td class="p-4 text-right">
                         <span class="${isUrgent ? 'bg-blue-500/20 text-blue-400 font-bold px-3 py-1 rounded-full text-xs' : 'text-slate-400'}">
                            ${Math.floor(n.days_left)} days
                        </span>
                    </td>
                `;
                nursList.appendChild(row);
            });
        }
    } catch (e) {
        console.error("Failed to load maternity", e);
    }

    // 3. Fetch Financial Ledger for Chart
    try {
        const res = await fetch(`${API_BASE}/ledger`);
        const data = await res.json();

        // Process data for chart: group by day
        const days = {};
        data.transactions.forEach(t => {
            const date = t.created_at.split(' ')[0]; // just the date part
            if (!days[date]) days[date] = { income: 0, expense: 0 };

            if (t.type === 'income') days[date].income += t.fl_total_price;
            else days[date].expense += t.fl_total_price;
        });

        // Sort dates
        const sortedDates = Object.keys(days).sort();
        const labels = sortedDates.map(d => d.slice(5)); // just MM-DD
        const incomes = sortedDates.map(d => days[d].income);
        const expenses = sortedDates.map(d => days[d].expense);

        updateChart(labels, incomes, expenses);
    } catch (e) {
        console.error("Failed to load ledger", e);
    }

    // 4. Fetch Notifications (Split normal vs urgent)
    try {
        const res = await fetch(`${API_BASE}/notifications`);
        const data = await res.json();

        const normalList = document.getElementById("notification-list");
        const urgentList = document.getElementById("urgent-alerts");

        normalList.innerHTML = "";
        urgentList.innerHTML = "";

        let urgentCount = 0;

        data.notifications.forEach(n => {
            // Check if it's urgent (overdue remating)
            if (n.type === 'remating_overdue' || n.message.includes("⚠️")) {
                urgentCount++;
                const div = document.createElement("div");
                div.className = "flex items-start gap-3 p-3 bg-slate-800/80 rounded-xl border border-rose-500/30 shadow-lg";
                div.innerHTML = `
                    <div class="mt-1 flex-shrink-0 w-8 h-8 rounded-full bg-rose-500/20 text-rose-500 flex items-center justify-center">
                        <i class="fas fa-exclamation"></i>
                    </div>
                    <div>
                        <p class="text-white text-sm font-medium leading-snug">${n.message.replace('🚨', '').replace('⚠️', '')}</p>
                        <span class="text-xs text-slate-500 mt-1 block">${n.scheduled_at.split('.')[0]}</span>
                    </div>
                `;
                urgentList.appendChild(div);
            } else {
                // Normal notification
                let icon = 'fa-info-circle';
                let iconColor = 'text-blue-500';
                let bgColor = 'bg-blue-500/20';

                if (n.type === 'weaning_alert') { icon = 'fa-baby-carriage'; iconColor = 'text-blue-400'; }
                if (n.type === 'kindling_alert') { icon = 'fa-heart'; iconColor = 'text-rose-400'; bgColor = 'bg-rose-500/20'; }
                if (n.type === 'remating_reminder') { icon = 'fa-sync-alt'; iconColor = 'text-green-400'; bgColor = 'bg-green-500/20'; }

                const div = document.createElement("div");
                div.className = "flex items-start gap-4 p-3 hover:bg-slate-800/40 rounded-xl transition-colors";
                div.innerHTML = `
                    <div class="mt-1 flex-shrink-0 w-8 h-8 rounded-full ${bgColor} ${iconColor} flex items-center justify-center">
                        <i class="fas ${icon}"></i>
                    </div>
                    <div>
                        <p class="text-slate-300 text-sm leading-snug">${n.message}</p>
                        <span class="text-xs text-slate-500 mt-1 block">${n.scheduled_at.split('.')[0]}</span>
                    </div>
                `;
                normalList.appendChild(div);
            }
        });

        if (urgentCount === 0) {
            urgentList.innerHTML = `<div class="p-4 text-center text-slate-500 text-sm"><i class="fas fa-check-circle text-emerald-500 mr-2"></i> All clear! No urgent tasks.</div>`;
        }

        if (normalList.innerHTML === "") {
            normalList.innerHTML = `<div class="p-4 text-center text-slate-500 text-sm">No new notifications.</div>`;
        }

    } catch (e) {
        console.error("Failed to load notifications", e);
    }
}

// Chart utility
function updateChart(labels, incomes, expenses) {
    const ctx = document.getElementById('financeChart').getContext('2d');

    if (financeChartInstance) {
        financeChartInstance.destroy();
    }

    Chart.defaults.color = '#94a3b8';
    Chart.defaults.font.family = 'Outfit, sans-serif';

    financeChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Income (EGP)',
                    data: incomes,
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: '#10b981',
                },
                {
                    label: 'Expense (EGP)',
                    data: expenses,
                    borderColor: '#f43f5e',
                    backgroundColor: 'rgba(244, 63, 94, 0.05)',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: '#f43f5e',
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'top', labels: { usePointStyle: true, boxWidth: 8 } }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    border: { display: false }
                },
                x: {
                    grid: { display: false },
                    border: { display: false }
                }
            },
            interaction: {
                mode: 'index',
                intersect: false,
            }
        }
    });
}

// Simple number animation
function animateValue(id, end, duration = 1000) {
    const obj = document.getElementById(id);
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        obj.innerHTML = Math.floor(progress * end);
        if (progress < 1) {
            window.requestAnimationFrame(step);
        } else {
            obj.innerHTML = end; // Ensure exact final value
        }
    };
    window.requestAnimationFrame(step);
}

// Initial load
document.addEventListener('DOMContentLoaded', () => {
    refreshData();
    // Auto refresh every 30 seconds
    setInterval(refreshData, 30000);
});
