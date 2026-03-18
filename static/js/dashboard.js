/**
 * DevOps Server Log Anomaly Detector - Dashboard JavaScript
 * Chart.js visualizations and API interactions.
 */

// ── Chart Globals ────────────────────────────────────────────
let timelineChart = null;
let modelsChart = null;
let featuresChart = null;
let timelineData = null;

const CHART_COLORS = {
    blue: 'rgba(59, 130, 246, 1)',
    blueAlpha: 'rgba(59, 130, 246, 0.15)',
    purple: 'rgba(139, 92, 246, 1)',
    purpleAlpha: 'rgba(139, 92, 246, 0.15)',
    pink: 'rgba(236, 72, 153, 1)',
    pinkAlpha: 'rgba(236, 72, 153, 0.15)',
    green: 'rgba(16, 185, 129, 1)',
    greenAlpha: 'rgba(16, 185, 129, 0.15)',
    red: 'rgba(239, 68, 68, 1)',
    redAlpha: 'rgba(239, 68, 68, 0.15)',
    orange: 'rgba(245, 158, 11, 1)',
    cyan: 'rgba(6, 182, 212, 1)',
    grid: 'rgba(255, 255, 255, 0.04)',
    text: 'rgba(148, 163, 184, 1)',
};

const chartDefaults = {
    responsive: true,
    maintainAspectRatio: true,
    plugins: {
        legend: {
            labels: { color: CHART_COLORS.text, font: { family: 'Inter', size: 12 } }
        }
    },
    scales: {
        x: {
            ticks: { color: CHART_COLORS.text, font: { size: 10 }, maxRotation: 45 },
            grid: { color: CHART_COLORS.grid },
        },
        y: {
            ticks: { color: CHART_COLORS.text, font: { size: 10 } },
            grid: { color: CHART_COLORS.grid },
        }
    }
};


// ── Init ─────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadDashboardData();
    setupUploadForm();
    setupDragDrop();
    setupNavScroll();
});


// ── Data Loading ─────────────────────────────────────────────
async function loadDashboardData() {
    try {
        const [stats, anomalies, timeline, models, features] = await Promise.all([
            fetch('/api/stats').then(r => r.json()),
            fetch('/api/anomalies').then(r => r.json()),
            fetch('/api/timeline').then(r => r.json()),
            fetch('/api/model_comparison').then(r => r.json()),
            fetch('/api/feature_distribution').then(r => r.json()),
        ]);

        updateStatsCards(stats);
        updateAnomalyTable(anomalies);
        renderTimelineChart(timeline);
        renderModelsChart(models);
        renderFeaturesChart(features);
    } catch (err) {
        console.warn('Could not load dashboard data:', err);
    }
}


// ── Stats Cards ──────────────────────────────────────────────
function updateStatsCards(stats) {
    if (!stats || stats.total_windows === 0) return;

    animateNumber('stat-requests', stats.total_requests);
    animateNumber('stat-windows', stats.total_windows);
    animateNumber('stat-anomalies', stats.anomaly_count);
    document.getElementById('stat-rate').textContent = stats.anomaly_rate + '%';
    document.getElementById('stat-response').textContent = stats.avg_response_time + ' ms';
    document.getElementById('stat-error').textContent = stats.avg_error_rate + '%';
}

function animateNumber(elementId, target) {
    const el = document.getElementById(elementId);
    const duration = 1200;
    const start = performance.now();
    const startVal = 0;

    function update(now) {
        const elapsed = now - start;
        const progress = Math.min(elapsed / duration, 1);
        const ease = 1 - Math.pow(1 - progress, 3); // ease-out cubic
        el.textContent = Math.round(startVal + (target - startVal) * ease).toLocaleString();
        if (progress < 1) requestAnimationFrame(update);
    }
    requestAnimationFrame(update);
}


// ── Timeline Chart ───────────────────────────────────────────
function renderTimelineChart(data) {
    if (!data || !data.labels || data.labels.length === 0) return;
    timelineData = data;

    const ctx = document.getElementById('chart-timeline').getContext('2d');

    // Mark anomalies with red dots
    const pointColors = data.is_anomaly.map(v => v === 1 ? CHART_COLORS.red : 'transparent');
    const pointRadii = data.is_anomaly.map(v => v === 1 ? 5 : 0);

    // Downsample labels for readability
    const step = Math.max(1, Math.floor(data.labels.length / 30));
    const labels = data.labels.map((l, i) => i % step === 0 ? l : '');

    timelineChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Anomaly Score',
                data: data.anomaly_score,
                borderColor: CHART_COLORS.blue,
                backgroundColor: CHART_COLORS.blueAlpha,
                fill: true,
                tension: 0.3,
                pointBackgroundColor: pointColors,
                pointRadius: pointRadii,
                pointHoverRadius: 6,
                borderWidth: 2,
            }]
        },
        options: {
            ...chartDefaults,
            plugins: {
                ...chartDefaults.plugins,
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#f1f5f9',
                    bodyColor: '#94a3b8',
                    borderColor: 'rgba(255,255,255,0.1)',
                    borderWidth: 1,
                    cornerRadius: 8,
                    callbacks: {
                        afterBody: function(tooltipItems) {
                            const idx = tooltipItems[0].dataIndex;
                            const isAnom = data.is_anomaly[idx];
                            return isAnom ? '⚠ ANOMALY DETECTED' : '';
                        }
                    }
                }
            },
            interaction: { intersect: false, mode: 'index' },
        }
    });
}

function switchTimelineMetric(btn, metric) {
    if (!timelineData) return;

    // Update chip active state
    document.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
    btn.classList.add('active');

    const metricLabels = {
        anomaly_score: 'Anomaly Score',
        request_count: 'Request Count',
        error_rate: 'Error Rate (%)',
        avg_response_time: 'Avg Response Time (ms)',
    };

    const colors = {
        anomaly_score: CHART_COLORS.blue,
        request_count: CHART_COLORS.purple,
        error_rate: CHART_COLORS.red,
        avg_response_time: CHART_COLORS.orange,
    };

    const alphaColors = {
        anomaly_score: CHART_COLORS.blueAlpha,
        request_count: CHART_COLORS.purpleAlpha,
        error_rate: CHART_COLORS.redAlpha,
        avg_response_time: 'rgba(245, 158, 11, 0.15)',
    };

    const pointColors = timelineData.is_anomaly.map(v => v === 1 ? CHART_COLORS.red : 'transparent');
    const pointRadii = timelineData.is_anomaly.map(v => v === 1 ? 5 : 0);

    timelineChart.data.datasets[0].label = metricLabels[metric];
    timelineChart.data.datasets[0].data = timelineData[metric];
    timelineChart.data.datasets[0].borderColor = colors[metric];
    timelineChart.data.datasets[0].backgroundColor = alphaColors[metric];
    timelineChart.data.datasets[0].pointBackgroundColor = pointColors;
    timelineChart.data.datasets[0].pointRadius = pointRadii;
    timelineChart.update();
}


// ── Models Chart (Bar) ───────────────────────────────────────
function renderModelsChart(data) {
    if (!data || Object.keys(data).length === 0) return;

    const ctx = document.getElementById('chart-models').getContext('2d');
    const labels = Object.keys(data);
    const values = Object.values(data);

    modelsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Anomalies Detected',
                data: values,
                backgroundColor: [
                    CHART_COLORS.blue,
                    CHART_COLORS.purple,
                    CHART_COLORS.pink,
                    CHART_COLORS.green,
                ],
                borderRadius: 8,
                borderSkipped: false,
                barThickness: 40,
            }]
        },
        options: {
            ...chartDefaults,
            indexAxis: 'y',
            plugins: {
                ...chartDefaults.plugins,
                legend: { display: false },
            }
        }
    });
}


// ── Features Comparison (Radar) ──────────────────────────────
function renderFeaturesChart(data) {
    if (!data || Object.keys(data).length === 0) return;

    const ctx = document.getElementById('chart-features').getContext('2d');
    const featureNames = Object.keys(data);

    // Normalize values for radar chart readability
    const normalMeans = featureNames.map(f => data[f].normal_mean);
    const anomalyMeans = featureNames.map(f => data[f].anomaly_mean);

    // Normalize to 0-1 scale per feature
    const maxVals = featureNames.map((_, i) => Math.max(normalMeans[i], anomalyMeans[i], 1));
    const normNormal = normalMeans.map((v, i) => +(v / maxVals[i]).toFixed(3));
    const normAnomaly = anomalyMeans.map((v, i) => +(v / maxVals[i]).toFixed(3));

    // Shorten labels
    const shortLabels = featureNames.map(f =>
        f.replace('_', ' ').replace('request count', 'Req Count')
         .replace('error rate', 'Error Rate')
         .replace('avg response time', 'Avg RT')
         .replace('max response time', 'Max RT')
         .replace('unique ips', 'Unique IPs')
         .replace('bytes transferred', 'Bytes')
         .replace('get ratio', 'GET %')
         .replace('post ratio', 'POST %')
         .replace('status 4xx rate', '4xx Rate')
         .replace('status 5xx rate', '5xx Rate')
         .replace('unique endpoints', 'Endpoints')
         .replace('requests per ip', 'Req/IP')
    );

    featuresChart = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: shortLabels,
            datasets: [
                {
                    label: 'Normal',
                    data: normNormal,
                    borderColor: CHART_COLORS.green,
                    backgroundColor: CHART_COLORS.greenAlpha,
                    pointBackgroundColor: CHART_COLORS.green,
                    borderWidth: 2,
                },
                {
                    label: 'Anomalous',
                    data: normAnomaly,
                    borderColor: CHART_COLORS.red,
                    backgroundColor: CHART_COLORS.redAlpha,
                    pointBackgroundColor: CHART_COLORS.red,
                    borderWidth: 2,
                }
            ]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    labels: { color: CHART_COLORS.text, font: { family: 'Inter', size: 11 } }
                }
            },
            scales: {
                r: {
                    ticks: { display: false },
                    grid: { color: CHART_COLORS.grid },
                    pointLabels: { color: CHART_COLORS.text, font: { size: 9 } },
                    angleLines: { color: CHART_COLORS.grid },
                }
            }
        }
    });
}


// ── Anomaly Table ────────────────────────────────────────────
function updateAnomalyTable(anomalies) {
    const tbody = document.getElementById('anomaly-tbody');
    if (!anomalies || anomalies.length === 0) {
        tbody.innerHTML = '<tr><td colspan="9" class="empty-msg">No anomalies detected.</td></tr>';
        return;
    }

    tbody.innerHTML = anomalies.map(a => `
        <tr>
            <td>${a.window_start || '—'}</td>
            <td>${a.request_count || 0}</td>
            <td>${(a.error_rate * 100).toFixed(1)}%</td>
            <td>${a.avg_response_time ? a.avg_response_time.toFixed(0) : '—'}</td>
            <td>${a.unique_ips || '—'}</td>
            <td><strong>${a.anomaly_score ? a.anomaly_score.toFixed(4) : '—'}</strong></td>
            <td>${badge(a.if_anomaly)}</td>
            <td>${badge(a.lof_anomaly)}</td>
            <td>${badge(a.ae_anomaly)}</td>
        </tr>
    `).join('');
}

function badge(val) {
    return val === 1
        ? '<span class="badge badge-danger">⚠</span>'
        : '<span class="badge badge-success">✓</span>';
}


// ── Generate & Analyze ───────────────────────────────────────
async function generateAndAnalyze() {
    const btn = document.getElementById('btn-generate');
    if (btn) btn.disabled = true;

    showLoading('Generating & Analyzing...', 'Creating 50,000 synthetic logs, extracting features, and training ML models. This may take 1–2 minutes.');

    try {
        // Animate progress bar
        let progress = 0;
        const interval = setInterval(() => {
            progress = Math.min(progress + Math.random() * 5, 90);
            document.getElementById('progress-fill').style.width = progress + '%';
        }, 500);

        const resp = await fetch('/api/generate', { method: 'POST' });
        const result = await resp.json();

        clearInterval(interval);
        document.getElementById('progress-fill').style.width = '100%';

        if (result.success) {
            setTimeout(() => {
                hideLoading();
                location.reload();
            }, 800);
        } else {
            hideLoading();
            alert('Error: ' + result.message);
            if (btn) btn.disabled = false;
        }
    } catch (err) {
        hideLoading();
        alert('Error: ' + err.message);
        if (btn) btn.disabled = false;
    }
}


// ── File Upload ──────────────────────────────────────────────
function setupUploadForm() {
    const form = document.getElementById('upload-form');
    const fileInput = document.getElementById('file-input');
    const fileName = document.getElementById('file-name');
    const btnUpload = document.getElementById('btn-upload');

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            fileName.textContent = '📄 ' + fileInput.files[0].name;
            btnUpload.disabled = false;
        }
    });

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!fileInput.files.length) return;

        showLoading('Analyzing Logs...', 'Parsing uploaded log file and running anomaly detection models.');
        btnUpload.disabled = true;

        try {
            let progress = 0;
            const interval = setInterval(() => {
                progress = Math.min(progress + Math.random() * 8, 90);
                document.getElementById('progress-fill').style.width = progress + '%';
            }, 400);

            const formData = new FormData(form);
            const resp = await fetch('/api/detect', { method: 'POST', body: formData });
            const result = await resp.json();

            clearInterval(interval);
            document.getElementById('progress-fill').style.width = '100%';

            setTimeout(() => {
                hideLoading();
                if (result.success) {
                    document.getElementById('upload-result').style.display = 'block';
                    document.getElementById('result-message').textContent = result.message;
                    loadDashboardData(); // Refresh charts
                } else {
                    alert('Error: ' + result.message);
                }
                btnUpload.disabled = false;
            }, 500);
        } catch (err) {
            hideLoading();
            alert('Error: ' + err.message);
            btnUpload.disabled = false;
        }
    });
}


// ── Drag & Drop ──────────────────────────────────────────────
function setupDragDrop() {
    const area = document.getElementById('upload-area');
    if (!area) return;

    ['dragenter', 'dragover'].forEach(evt => {
        area.addEventListener(evt, e => { e.preventDefault(); area.classList.add('drag-over'); });
    });
    ['dragleave', 'drop'].forEach(evt => {
        area.addEventListener(evt, e => { e.preventDefault(); area.classList.remove('drag-over'); });
    });
    area.addEventListener('drop', e => {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            document.getElementById('file-input').files = files;
            document.getElementById('file-name').textContent = '📄 ' + files[0].name;
            document.getElementById('btn-upload').disabled = false;
        }
    });
}


// ── Nav Scroll Highlight ─────────────────────────────────────
function setupNavScroll() {
    const sections = document.querySelectorAll('.section, .hero');
    const navLinks = document.querySelectorAll('.nav-links a');

    const observer = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const id = entry.target.id;
                navLinks.forEach(link => {
                    link.classList.toggle('active', link.getAttribute('href') === '#' + id);
                });
            }
        });
    }, { rootMargin: '-40% 0px -60% 0px' });

    sections.forEach(s => observer.observe(s));
}


// ── Loading Overlay ──────────────────────────────────────────
function showLoading(title, message) {
    document.getElementById('loading-title').textContent = title;
    document.getElementById('loading-message').textContent = message;
    document.getElementById('progress-fill').style.width = '0%';
    document.getElementById('loading-overlay').classList.add('active');
}

function hideLoading() {
    document.getElementById('loading-overlay').classList.remove('active');
}
