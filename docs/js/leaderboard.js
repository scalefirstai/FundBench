/* ============================================
   FundBench — Leaderboard & Charts
   ============================================ */

(function () {
  'use strict';

  /* ---------- Mock leaderboard data ---------- */
  const MODELS = [
    {
      name: 'Claude 3.5 Sonnet',
      overall: 72.3,
      t1Pass: 92, t2Pass: 64, t3Pass: 22,
      timeHorizon: '3.2 min',
      rmse: 0.042,
      costPerTask: 0.42,
      domains: { fund_accounting: 78, reconciliation: 74, corporate_actions: 70, investment_operations: 71, performance: 68, regulatory: 73 }
    },
    {
      name: 'GPT-4o',
      overall: 68.1,
      t1Pass: 83, t2Pass: 60, t3Pass: 11,
      timeHorizon: '4.1 min',
      rmse: 0.058,
      costPerTask: 0.38,
      domains: { fund_accounting: 72, reconciliation: 68, corporate_actions: 66, investment_operations: 67, performance: 65, regulatory: 70 }
    },
    {
      name: 'Gemini 1.5 Pro',
      overall: 61.4,
      t1Pass: 75, t2Pass: 52, t3Pass: 11,
      timeHorizon: '3.8 min',
      rmse: 0.071,
      costPerTask: 0.31,
      domains: { fund_accounting: 65, reconciliation: 60, corporate_actions: 58, investment_operations: 62, performance: 59, regulatory: 64 }
    },
    {
      name: 'Mistral Large',
      overall: 52.0,
      t1Pass: 67, t2Pass: 40, t3Pass: 0,
      timeHorizon: '2.9 min',
      rmse: 0.095,
      costPerTask: 0.18,
      domains: { fund_accounting: 56, reconciliation: 50, corporate_actions: 48, investment_operations: 53, performance: 51, regulatory: 54 }
    },
    {
      name: 'Llama 3.1 70B',
      overall: 45.2,
      t1Pass: 58, t2Pass: 32, t3Pass: 0,
      timeHorizon: '1.8 min',
      rmse: 0.112,
      costPerTask: 0.05,
      domains: { fund_accounting: 48, reconciliation: 44, corporate_actions: 42, investment_operations: 46, performance: 43, regulatory: 48 }
    }
  ];

  const DOMAIN_LABELS = ['FA', 'REC', 'CA', 'OPS', 'PERF', 'REG'];
  const DOMAIN_KEYS = ['fund_accounting', 'reconciliation', 'corporate_actions', 'investment_operations', 'performance', 'regulatory'];
  const MODEL_COLORS = ['#00b4d8', '#f59e0b', '#10b981', '#7c3aed', '#ef4444'];

  /* ---------- Table ---------- */
  const tableBody = document.getElementById('leaderboard-body');
  let sortKey = 'overall';
  let sortAsc = false;

  function renderTable() {
    const sorted = [...MODELS].sort((a, b) => {
      const av = typeof a[sortKey] === 'string' ? parseFloat(a[sortKey]) : a[sortKey];
      const bv = typeof b[sortKey] === 'string' ? parseFloat(b[sortKey]) : b[sortKey];
      return sortAsc ? av - bv : bv - av;
    });

    tableBody.innerHTML = sorted.map((m, i) => {
      const rankClass = i === 0 ? 'gold' : i === 1 ? 'silver' : i === 2 ? 'bronze' : '';
      return `<tr>
        <td><span class="rank ${rankClass}">${i + 1}</span></td>
        <td class="model-name">${m.name}</td>
        <td class="overall">${m.overall}</td>
        <td>${m.t1Pass}%</td>
        <td>${m.t2Pass}%</td>
        <td>${m.t3Pass}%</td>
        <td>${m.timeHorizon}</td>
        <td>${m.rmse.toFixed(3)}</td>
        <td>$${m.costPerTask.toFixed(2)}</td>
      </tr>`;
    }).join('');
  }

  // Sortable headers
  document.querySelectorAll('.leaderboard-table th[data-sort]').forEach(th => {
    th.addEventListener('click', () => {
      const key = th.dataset.sort;
      if (sortKey === key) {
        sortAsc = !sortAsc;
      } else {
        sortKey = key;
        sortAsc = false;
      }
      // Update UI arrows
      document.querySelectorAll('.leaderboard-table th').forEach(h => h.classList.remove('sorted'));
      th.classList.add('sorted');
      th.querySelector('.sort-arrow').textContent = sortAsc ? '\u25B2' : '\u25BC';
      renderTable();
    });
  });

  renderTable();

  /* ---------- Chart.js charts ---------- */
  function loadChartJS(cb) {
    if (window.Chart) { cb(); return; }
    const s = document.createElement('script');
    s.src = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js';
    s.onload = cb;
    document.head.appendChild(s);
  }

  function initCharts() {
    Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
    Chart.defaults.color = '#868e96';

    /* -- Radar: Domain comparison -- */
    new Chart(document.getElementById('chart-radar'), {
      type: 'radar',
      data: {
        labels: DOMAIN_LABELS,
        datasets: MODELS.map((m, i) => ({
          label: m.name,
          data: DOMAIN_KEYS.map(k => m.domains[k]),
          borderColor: MODEL_COLORS[i],
          backgroundColor: MODEL_COLORS[i] + '18',
          borderWidth: 2,
          pointRadius: 3,
          pointBackgroundColor: MODEL_COLORS[i],
        }))
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        scales: {
          r: {
            beginAtZero: true,
            max: 100,
            ticks: { stepSize: 20, display: false },
            grid: { color: '#e9ecef' },
            pointLabels: { font: { size: 12, weight: 600 } }
          }
        },
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 12, padding: 12 } }
        }
      }
    });

    /* -- Bar: Tier progression -- */
    new Chart(document.getElementById('chart-tiers'), {
      type: 'bar',
      data: {
        labels: MODELS.map(m => m.name.split(' ').slice(0, 2).join(' ')),
        datasets: [
          { label: 'Tier 1', data: MODELS.map(m => m.t1Pass), backgroundColor: '#10b981' },
          { label: 'Tier 2', data: MODELS.map(m => m.t2Pass), backgroundColor: '#f59e0b' },
          { label: 'Tier 3', data: MODELS.map(m => m.t3Pass), backgroundColor: '#ef4444' },
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        scales: {
          y: { beginAtZero: true, max: 100, ticks: { callback: v => v + '%' }, grid: { color: '#f1f3f5' } },
          x: { grid: { display: false } }
        },
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 12, padding: 12 } }
        }
      }
    });

    /* -- Scatter: Cost vs Accuracy -- */
    new Chart(document.getElementById('chart-scatter'), {
      type: 'scatter',
      data: {
        datasets: MODELS.map((m, i) => ({
          label: m.name,
          data: [{ x: m.costPerTask, y: m.overall }],
          backgroundColor: MODEL_COLORS[i],
          borderColor: MODEL_COLORS[i],
          pointRadius: 8,
          pointHoverRadius: 10,
        }))
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        scales: {
          x: { title: { display: true, text: 'Cost per Task ($)' }, grid: { color: '#f1f3f5' } },
          y: { title: { display: true, text: 'Overall Score' }, beginAtZero: false, min: 30, max: 85, grid: { color: '#f1f3f5' } }
        },
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 12, padding: 12 } },
          tooltip: {
            callbacks: {
              label: ctx => `${ctx.dataset.label}: ${ctx.parsed.y} score, $${ctx.parsed.x.toFixed(2)}/task`
            }
          }
        }
      }
    });
  }

  // Load Chart.js when leaderboard section is visible
  const lbSection = document.getElementById('leaderboard');
  const chartObserver = new IntersectionObserver((entries) => {
    if (entries[0].isIntersecting) {
      loadChartJS(initCharts);
      chartObserver.disconnect();
    }
  }, { threshold: 0.1 });
  chartObserver.observe(lbSection);

})();
