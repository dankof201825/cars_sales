/* AutoDealer — frontend JS */
'use strict';

const API = (path, opts = {}) =>
  fetch(path, { headers: { 'Content-Type': 'application/json' }, ...opts })
    .then(r => r.json());

// ── Toast ──────────────────────────────────────────
function toast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2800);
}

// ── Format ─────────────────────────────────────────
const fmt = n => '₽' + Number(n).toLocaleString('ru-RU');

const MONTHS = ['Янв','Фев','Мар','Апр','Май','Июн','Июл','Авг','Сен','Окт','Ноя','Дек'];

function statusBadge(status) {
  const map = {
    done:       ['s-done',   'Завершена'],
    processing: ['s-proc',   'В процессе'],
    waiting:    ['s-wait',   'Ожидание'],
    cancelled:  ['s-cancel', 'Отменена'],
  };
  const [cls, lbl] = map[status] || ['s-new', status];
  return `<span class="status-badge ${cls}">${lbl}</span>`;
}

function carAvailBadge(status) {
  const map = {
    available: ['avail-available', 'В наличии'],
    order:     ['avail-order',     'Под заказ'],
    sold:      ['avail-sold',      'Продано'],
  };
  const [cls, lbl] = map[status] || ['avail-order', status];
  return `<span class="stock-avail ${cls}">${lbl}</span>`;
}

function clientStatusBadge(status) {
  const map = {
    vip:    ['s-vip',    'VIP'],
    active: ['s-active', 'Активный'],
    new:    ['s-new',    'Новый'],
  };
  const [cls, lbl] = map[status] || ['s-new', status];
  return `<span class="status-badge ${cls}">${lbl}</span>`;
}

function tlDot(status, cat) {
  const colors = {
    done:      ['#eaf3de','#3b6d11','ti-check'],
    cancelled: ['#fcebeb','#a32d2d','ti-x'],
    waiting:   ['#faeeda','#854f0b','ti-clock'],
    processing:['#e6f1fb','#185fa5','ti-receipt'],
    new:       ['#e6f1fb','#185fa5','ti-user-plus'],
    available: ['#eaf3de','#3b6d11','ti-car'],
  };
  const [bg, color, icon] = colors[status] || ['#f1efe8','#888780','ti-point'];
  return `<div class="tl-dot" style="background:${bg}"><i class="ti ${icon}" style="color:${color};font-size:14px"></i></div>`;
}

// ── Navigation ─────────────────────────────────────
const pageTitles = {
  dashboard: 'Дашборд',
  deals:     'Сделки',
  stock:     'Автомобили',
  clients:   'Клиенты',
  analytics: 'Отчёты и аналитика',
  activity:  'Лента активности',
};

let currentPage = 'dashboard';

function switchPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.getElementById('page-' + id)?.classList.add('active');
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.querySelector(`.nav-item[data-page="${id}"]`)?.classList.add('active');
  document.getElementById('page-title').textContent = pageTitles[id] || '';
  currentPage = id;
  loadPage(id);
}

document.querySelectorAll('.nav-item').forEach(el => {
  el.addEventListener('click', () => switchPage(el.dataset.page));
});

document.getElementById('all-deals-link')?.addEventListener('click', () => switchPage('deals'));

// ── Dashboard ──────────────────────────────────────
async function loadDashboard() {
  const d = await API('/api/dashboard');

  // Бейдж открытых сделок
  document.getElementById('open-deals-badge').textContent = d.open_deals;

  // Метрики
  document.getElementById('dashboard-metrics').innerHTML = `
    <div class="metric-card">
      <div class="metric-label"><i class="ti ti-currency-rubel"></i> Выручка за месяц</div>
      <div class="metric-value">${fmt(d.revenue)}</div>
      <div class="metric-delta delta-up"><i class="ti ti-trending-up" style="font-size:13px"></i> Текущий месяц</div>
    </div>
    <div class="metric-card">
      <div class="metric-label"><i class="ti ti-car"></i> Продано авто</div>
      <div class="metric-value">${d.sales}</div>
      <div class="metric-delta delta-up"><i class="ti ti-trending-up" style="font-size:13px"></i> Завершённые сделки</div>
    </div>
    <div class="metric-card">
      <div class="metric-label"><i class="ti ti-users"></i> Новых клиентов</div>
      <div class="metric-value">${d.new_clients}</div>
      <div class="metric-delta" style="color:var(--muted)"><i class="ti ti-minus" style="font-size:13px"></i> За текущий месяц</div>
    </div>
    <div class="metric-card">
      <div class="metric-label"><i class="ti ti-receipt"></i> Открытых сделок</div>
      <div class="metric-value">${d.open_deals}</div>
      <div class="metric-delta" style="color:var(--muted)"><i class="ti ti-minus" style="font-size:13px"></i> В работе</div>
    </div>
  `;

  // Столбчатый график
  const maxCnt = Math.max(...d.monthly_sales.map(m => m.count), 1);
  const barChart = document.getElementById('bar-chart');
  barChart.innerHTML = d.monthly_sales.map((m, i) => {
    const h = Math.max(8, Math.round((m.count / maxCnt) * 96));
    const isLast = i === d.monthly_sales.length - 1;
    return `<div class="bar-col">
      <div class="bar ${isLast ? 'highlight' : ''}" style="height:${h}px" title="${m.count} продаж"></div>
      <div class="bar-lbl">${MONTHS[m.month - 1]}</div>
    </div>`;
  }).join('');

  // Кольцевая диаграмма брендов
  const COLORS = ['#1a1a2e','#378add','#5dcaa5','#e6f1fb','#fac775'];
  const total = d.top_brands.reduce((s, b) => s + b.count, 0) || 1;
  let offset = 0;
  const r = 28, circ = 2 * Math.PI * r;

  const donut = document.getElementById('donut-svg');
  donut.innerHTML = `<circle cx="40" cy="40" r="${r}" fill="none" stroke="#f1efe8" stroke-width="14"/>`;
  d.top_brands.forEach((b, i) => {
    const pct = b.count / total;
    const dash = pct * circ;
    const gap  = circ - dash;
    donut.innerHTML += `<circle cx="40" cy="40" r="${r}" fill="none"
      stroke="${COLORS[i % COLORS.length]}" stroke-width="14"
      stroke-dasharray="${dash.toFixed(2)} ${gap.toFixed(2)}"
      stroke-dashoffset="${(-offset * circ).toFixed(2)}"
      transform="rotate(-90 40 40)"/>`;
    offset += pct;
  });

  document.getElementById('donut-legend').innerHTML = d.top_brands.map((b, i) => `
    <div class="legend-item">
      <div class="legend-dot" style="background:${COLORS[i % COLORS.length]}"></div>
      <span>${b.brand}</span>
      <span class="legend-pct">${Math.round(b.count / total * 100)}%</span>
    </div>
  `).join('');

  // Последние сделки
  document.getElementById('recent-deals').innerHTML = `
  <div style="display:grid;grid-template-columns:48px 2fr 1.2fr 1fr 90px;font-size:11px;color:var(--muted);font-weight:600;padding:0 0 6px;border-bottom:0.5px solid var(--border)">
    <span></span>
    <span>Автомобиль</span><span>Сумма</span><span>Клиент</span><span>Статус</span>
  </div>
  ${d.recent_deals.map(deal => `
    <div style="display:grid;grid-template-columns:48px 2fr 1.2fr 1fr 90px;padding:10px 0;border-bottom:0.5px solid var(--border);align-items:center">
      <div style="width:40px; height:28px; border-radius:6px; overflow:hidden; background:var(--bg);">
        <img src="${deal.car_image}" style="width:100%; height:100%; object-fit:cover;">
      </div>
      <div>
        <div style="font-weight:500;font-size:13px">${deal.car}</div>
        <div style="font-size:11px;color:var(--muted)">${deal.car_year} · ${deal.car_engine} ${deal.car_trans}</div>
      </div>
      <div style="font-weight:500">${fmt(deal.price)}</div>
      <div style="font-size:12px;color:var(--muted)">${deal.client.split(' ').slice(0,2).join(' ')}</div>
      <div>${statusBadge(deal.status)}</div>
    </div>
  `).join('')}
`;
}

// ── Deals ──────────────────────────────────────────
async function loadDeals(status = 'all') {
  const deals = await API(`/api/deals?status=${status}`);
  document.getElementById('deals-tbody').innerHTML = deals.map(d => `
    <tr>
      <td style="color:var(--muted);font-size:12px">#${d.id}</td>
      <td>
        <div class="car-cell">
          <div class="car-thumb">
            ${d.car_image ?
              `<img src="${d.car_image}" style="width:42px; height:28px; object-fit:cover; border-radius:6px;">` :
              `<i class="ti ti-car"></i>`
            }
          </div>
          <div>
            <div class="car-name-bold">${d.car}</div>
            <div class="car-year">${d.car_year} · ${d.car_engine} ${d.car_trans}</div>
          </div>
        </div>
      </td>
      <td style="font-size:11px;color:var(--muted)">${d.vin || '—'}</td>
      <td>${d.client}</td>
      <td>${d.manager}</td>
      <td style="font-weight:500">${fmt(d.price)}</td>
      <td style="font-size:12px;color:var(--muted)">${d.created_at}</td>
      <td>${statusBadge(d.status)}</td>
      <td>
        ${d.status !== 'done' && d.status !== 'cancelled' ? `
          <button onclick="closeDeal(${d.id})" style="font-size:11px;color:var(--green);background:none;border:none;cursor:pointer;padding:2px 6px">✔ Завершить</button>
        ` : ''}
      </td>
    </tr>
  `).join('') || '<tr><td colspan="9" style="text-align:center;color:var(--muted);padding:24px">Сделок нет</td></tr>';
}

async function closeDeal(id) {
  await API(`/api/deals/${id}`, { method: 'PATCH', body: JSON.stringify({ status: 'done' }) });
  toast('Сделка завершена');
  loadDeals(currentDealsFilter);
  loadDashboard();
}

let currentDealsFilter = 'all';
document.getElementById('deals-filters')?.addEventListener('click', e => {
  const btn = e.target.closest('.filter-btn');
  if (!btn) return;
  document.querySelectorAll('#deals-filters .filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  currentDealsFilter = btn.dataset.status;
  loadDeals(currentDealsFilter);
});

// ── Stock ───────────────────────────────────────────
async function loadStock(status = 'all') {
  const cars = await API(`/api/cars?status=${status}`);
  document.getElementById('stock-grid').innerHTML = cars.map(c => `
    <div class="stock-card">
      <div class="stock-img">
        <img src="${c.image_url}" alt="${c.brand} ${c.model}" style="width:100%; height:100%; object-fit:cover;">
        ${carAvailBadge(c.status)}
      </div>
      <div class="stock-info">
        <div class="stock-model">${c.brand} ${c.model}</div>
        <div class="stock-spec">${c.year} · ${c.color} · ${c.transmission} · ${c.fuel}</div>
        <div class="stock-price">${fmt(c.price)}</div>
        <div class="stock-footer">
            <span class="stock-km">${c.mileage ? c.mileage.toLocaleString('ru-RU') + ' км' : '0 км'}</span>
            <div style="display:flex; gap:6px;">
                <span style="font-size:11px;color:var(--blue);">${c.engine}</span>
                <button class="upload-image-btn" data-car-id="${c.id}" style="background:none; border:none; cursor:pointer; font-size:13px; color:var(--green);" title="Загрузить фото">
                    <i class="ti ti-camera"></i>
                </button>
            </div>
        </div>
        <input type="file" class="car-image-input" data-car-id="${c.id}" accept="image/jpeg,image/png,image/webp" style="display:none;">
        <div class="upload-status" data-car-id="${c.id}" style="font-size:10px; color:var(--muted); margin-top:4px;"></div>
      </div>
    </div>
  `).join('') || '<div style="color:var(--muted);padding:24px">Автомобилей нет</div>';

  // Вешаем обработчики после рендера карточек
  document.querySelectorAll('.upload-image-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const fileInput = document.querySelector(`.car-image-input[data-car-id="${btn.dataset.carId}"]`);
      fileInput?.click();
    });
  });

  document.querySelectorAll('.car-image-input').forEach(input => {
    input.addEventListener('change', async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const carId = input.dataset.carId;
      const statusDiv = document.querySelector(`.upload-status[data-car-id="${carId}"]`);
      statusDiv.textContent = 'Загрузка...';
      statusDiv.style.color = 'var(--blue)';

      const formData = new FormData();
      formData.append('image', file);

      try {
        const response = await fetch(`/api/cars/${carId}/image`, {
          method: 'POST',
          body: formData
        });
        const data = await response.json();
        if (response.ok) {
          statusDiv.textContent = '✔ Фото загружено';
          statusDiv.style.color = 'var(--green)';
          const stockImgDiv = input.closest('.stock-card').querySelector('.stock-img img');
          if (stockImgDiv) stockImgDiv.src = data.image_url + '?t=' + Date.now();
          setTimeout(() => statusDiv.textContent = '', 2000);
        } else {
          statusDiv.textContent = 'Ошибка: ' + (data.error || 'неизвестная');
          statusDiv.style.color = 'var(--red)';
        }
      } catch (err) {
        statusDiv.textContent = 'Ошибка сети';
        statusDiv.style.color = 'var(--red)';
      } finally {
        e.target.value = '';
      }
    });
  });
}

document.getElementById('stock-filters')?.addEventListener('click', e => {
  const btn = e.target.closest('.filter-btn');
  if (!btn) return;
  document.querySelectorAll('#stock-filters .filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  loadStock(btn.dataset.status);
});

// ── Clients ─────────────────────────────────────────
async function loadClients() {
  const clients = await API('/api/clients');
  const PALETTE = [
    ['#e6f1fb','#185fa5'],['#eaf3de','#3b6d11'],
    ['#faeeda','#854f0b'],['#fcebeb','#a32d2d'],
    ['#f1efe8','#5f5e5a'],
  ];
  document.getElementById('clients-tbody').innerHTML = clients.map((c, i) => {
    const [bg, col] = PALETTE[i % PALETTE.length];
    return `<tr>
      <td>
        <div class="car-cell">
          <div class="avatar" style="background:${bg};color:${col};width:30px;height:30px;font-size:11px">${c.initials}</div>
          <div>
            <div style="font-size:13px;font-weight:500">${c.name}</div>
            <div style="font-size:11px;color:var(--muted)">${c.email || '—'}</div>
          </div>
        </div>
      </td>
      <td style="font-size:13px">${c.phone || '—'}</td>
      <td style="font-weight:500">${c.deals_count}</td>
      <td style="font-weight:500">${fmt(c.total_spent)}</td>
      <td style="font-size:12px;color:var(--muted)">${c.last_deal}</td>
      <td>${clientStatusBadge(c.status)}</td>
    </tr>`;
  }).join('') || '<tr><td colspan="6" style="text-align:center;color:var(--muted);padding:24px">Клиентов нет</td></tr>';
}

// ── Analytics ───────────────────────────────────────
async function loadAnalytics() {
  const a = await API('/api/analytics');

  document.getElementById('analytics-metrics').innerHTML = `
    <div class="metric-card">
      <div class="metric-label"><i class="ti ti-chart-line"></i> Средний чек</div>
      <div class="metric-value">${fmt(a.avg_price)}</div>
      <div class="metric-delta delta-up"><i class="ti ti-trending-up" style="font-size:13px"></i> По завершённым</div>
    </div>
    <div class="metric-card">
      <div class="metric-label"><i class="ti ti-percentage"></i> Конверсия</div>
      <div class="metric-value">${a.conversion}%</div>
      <div class="metric-delta" style="color:var(--muted)">Завершены / все сделки</div>
    </div>
    <div class="metric-card">
      <div class="metric-label"><i class="ti ti-trophy"></i> Топ менеджер</div>
      <div class="metric-value" style="font-size:16px">${a.manager_kpi[0]?.name.split(' ')[0] || '—'}</div>
      <div class="metric-delta delta-up">${a.manager_kpi[0]?.deals || 0} сделок завершено</div>
    </div>
    <div class="metric-card">
      <div class="metric-label"><i class="ti ti-car"></i> Топ модель</div>
      <div class="metric-value" style="font-size:16px">${a.top_models[0]?.model || '—'}</div>
      <div class="metric-delta delta-up">${a.top_models[0]?.count || 0} продаж</div>
    </div>
  `;

  const maxM = Math.max(...a.top_models.map(m => m.count), 1);
  const maxK = Math.max(...a.manager_kpi.map(k => k.deals), 1);

  document.getElementById('analytics-grid').innerHTML = `
    <div class="card">
      <div class="card-header"><div class="card-title">Топ моделей по продажам</div></div>
      <div class="top-models">
        ${a.top_models.map((m, i) => `
          <div class="model-row">
            <div class="model-rank">${i + 1}</div>
            <div class="model-name">${m.brand} ${m.model}</div>
            <div class="model-bar-bg"><div class="model-bar-fill" style="width:${Math.round(m.count/maxM*100)}%"></div></div>
            <div class="model-count">${m.count}</div>
          </div>
        `).join('')}
      </div>
    </div>
    <div class="card">
      <div class="card-header"><div class="card-title">KPI менеджеров</div></div>
      <div class="top-models">
        ${a.manager_kpi.map((k, i) => `
          <div class="model-row">
            <div class="model-rank">${i + 1}</div>
            <div class="model-name">${k.name.split(' ').slice(0, 2).join(' ')}</div>
            <div class="model-bar-bg"><div class="model-bar-fill" style="width:${Math.round(k.deals/maxK*100)}%"></div></div>
            <div class="model-count">${k.deals}</div>
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

// ── Activity ────────────────────────────────────────
async function loadActivity() {
  const events = await API('/api/activity');
  document.getElementById('timeline').innerHTML = events.map(e => `
    <div class="tl-item">
      ${tlDot(e.status, e.category)}
      <div class="tl-content">
        <div class="tl-title">${e.text}</div>
        <div class="tl-meta">${e.created_at}</div>
      </div>
    </div>
  `).join('') || '<div style="color:var(--muted);padding:12px">Событий нет</div>';
}

// ── Page router ─────────────────────────────────────
function loadPage(id) {
  if (id === 'dashboard') loadDashboard();
  else if (id === 'deals') loadDeals(currentDealsFilter);
  else if (id === 'stock') loadStock();
  else if (id === 'clients') loadClients();
  else if (id === 'analytics') loadAnalytics();
  else if (id === 'activity') loadActivity();
}

// ── New Deal Modal ──────────────────────────────────
async function openNewDealModal() {
  const [cars, clients, managers] = await Promise.all([
    API('/api/cars?status=available'),
    API('/api/clients'),
    API('/api/managers'),
  ]);

  document.getElementById('deal-car-id').innerHTML =
    cars.map(c => `<option value="${c.id}">${c.brand} ${c.model} ${c.year} · ${c.engine}</option>`).join('');
  document.getElementById('deal-client-id').innerHTML =
    clients.map(c => `<option value="${c.id}">${c.name}</option>`).join('');
  document.getElementById('deal-manager-id').innerHTML =
    managers.map(m => `<option value="${m.id}">${m.name}</option>`).join('');

  // Подставить цену выбранного авто
  const updatePrice = () => {
    const sel = cars.find(c => c.id == document.getElementById('deal-car-id').value);
    if (sel) document.getElementById('deal-price').value = sel.price;
  };
  document.getElementById('deal-car-id').addEventListener('change', updatePrice);
  updatePrice();

  document.getElementById('modal-new-deal').classList.add('open');
}

document.getElementById('btn-new-deal')?.addEventListener('click', openNewDealModal);
document.getElementById('modal-close')?.addEventListener('click', () =>
  document.getElementById('modal-new-deal').classList.remove('open'));
document.getElementById('modal-cancel')?.addEventListener('click', () =>
  document.getElementById('modal-new-deal').classList.remove('open'));
document.getElementById('modal-new-deal')?.addEventListener('click', e => {
  if (e.target === e.currentTarget) e.currentTarget.classList.remove('open');
});

document.getElementById('modal-submit')?.addEventListener('click', async () => {
  const car_id    = +document.getElementById('deal-car-id').value;
  const client_id = +document.getElementById('deal-client-id').value;
  const manager_id= +document.getElementById('deal-manager-id').value;
  const price     = +document.getElementById('deal-price').value;
  const comment   = document.getElementById('deal-comment').value;
  const err = document.getElementById('deal-error');

  if (!car_id || !client_id || !manager_id || !price) {
    err.textContent = 'Заполните все обязательные поля.';
    err.style.display = 'block';
    return;
  }
  err.style.display = 'none';

  await API('/api/deals', {
    method: 'POST',
    body: JSON.stringify({ car_id, client_id, manager_id, price, comment })
  });

  document.getElementById('modal-new-deal').classList.remove('open');
  toast('Сделка успешно создана!');
  if (currentPage === 'deals') loadDeals();
  else if (currentPage === 'dashboard') loadDashboard();
});

// ── Init ────────────────────────────────────────────
loadDashboard();
